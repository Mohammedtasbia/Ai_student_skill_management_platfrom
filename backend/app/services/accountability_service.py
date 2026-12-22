"""Weekly learning schedule monitoring, verified completions, rescheduling, and AI recovery workflow."""

import sys
import uuid
from datetime import date, datetime, time, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

from app.models import (
    ActivityCompletion,
    ActivityLog,
    LearningActivity,
    LearningGoal,
    LearningRoadmap,
    LearningSchedule,
    RecoveryPlan,
    RoadmapItem,
    StudentProfile,
    User,
)
from app.schemas.accountability import (
    AccountabilityDashboardResponse,
    ActivityCompleteRequest,
    ActivityCompletionResponse,
    ActivityCreateRequest,
    ActivityUpdateRequest,
    LearningActivityResponse,
    LearningScheduleResponse,
    NotificationPreferenceResponse,
    RecoveryGenerateRequest,
    RecoveryPlanResponse,
    RecoveryRespondRequest,
    ScheduleCreateRequest,
)
from app.services.reminder_service import (
    generate_weekly_progress_report,
    get_or_create_notification_preferences,
    list_student_notifications,
    list_weekly_reports,
    resolve_timezone,
)
from fastapi import HTTPException, status
from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

ROOT_DIR = Path(__file__).resolve().parents[3]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from ai_engine.graph.recovery_graph import run_recovery_planner_workflow  # noqa: E402
from ai_engine.schemas.recovery_schemas import (  # noqa: E402
    RecoveryActivityInput,
    RecoveryPlannerInput,
)


def _ensure_utc(dt: datetime) -> datetime:
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def _week_bounds_for_tz(tz: ZoneInfo, anchor_date: date | None = None) -> tuple[date, date]:
    local_today = anchor_date or datetime.now(tz).date()
    week_start = local_today - timedelta(days=local_today.weekday())
    week_end = week_start + timedelta(days=6)
    return week_start, week_end


def _compute_due_at(scheduled_date: date, start_time_str: str, tz: ZoneInfo) -> datetime:
    try:
        parts = [int(p) for p in start_time_str.split(":")]
        hh = max(0, min(23, parts[0]))
        mm = max(0, min(59, parts[1] if len(parts) > 1 else 0))
    except (ValueError, IndexError):
        hh, mm = 18, 0
    local_dt = datetime.combine(scheduled_date, time(hh, mm), tzinfo=tz)
    return local_dt.astimezone(timezone.utc)


def _append_schedule_history(schedule: LearningSchedule, action: str, summary: str) -> None:
    history = list(schedule.schedule_history or [])
    history.insert(
        0,
        {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "action": action,
            "summary": summary,
        },
    )
    schedule.schedule_history = history[:40]


def _serialize_activity(
    act: LearningActivity,
    now_utc: datetime,
    lead_hours: int = 24,
) -> LearningActivityResponse:
    due_utc = _ensure_utc(act.due_at)
    is_done = act.status == "completed"
    is_overdue = (not is_done) and (due_utc < now_utc)
    is_upcoming = (not is_done) and (now_utc <= due_utc <= now_utc + timedelta(hours=lead_hours))

    return LearningActivityResponse(
        id=act.id,
        schedule_id=act.schedule_id,
        title=act.title,
        description=act.description,
        skill_name=act.skill_name,
        activity_type=act.activity_type,
        priority=act.priority,
        estimated_minutes=act.estimated_minutes,
        scheduled_date=act.scheduled_date,
        scheduled_start_time=act.scheduled_start_time,
        due_at=due_utc,
        original_due_at=_ensure_utc(act.original_due_at) if act.original_due_at else None,
        rescheduled_count=act.rescheduled_count or 0,
        status=act.status,
        is_overdue=is_overdue,
        is_upcoming_deadline=is_upcoming,
        completion=ActivityCompletionResponse.model_validate(act.completion) if act.completion else None,
    )


async def get_or_create_active_schedule(
    db: AsyncSession,
    profile: StudentProfile,
) -> LearningSchedule:
    pref = await get_or_create_notification_preferences(db, profile)
    tz = resolve_timezone(pref.timezone)
    week_start, week_end = _week_bounds_for_tz(tz)

    res = await db.execute(
        select(LearningSchedule)
        .where(
            LearningSchedule.student_id == profile.id,
            LearningSchedule.week_start_date == week_start,
            LearningSchedule.status == "active",
        )
        .order_by(desc(LearningSchedule.created_at))
        .limit(1)
    )
    schedule = res.scalar_one_or_none()
    if schedule:
        return schedule

    schedule = LearningSchedule(
        student_id=profile.id,
        title=f"Weekly Learning Plan ({week_start.strftime('%b %d')} – {week_end.strftime('%b %d')})",
        week_start_date=week_start,
        week_end_date=week_end,
        timezone=pref.timezone,
        weekly_study_hours_target=10.0,
        available_days=["Mon", "Tue", "Wed", "Thu", "Fri", "Sat"],
        status="active",
        schedule_history=[
            {
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "action": "schedule_initialized",
                "summary": f"Initialized weekly schedule for {week_start} to {week_end} ({pref.timezone}).",
            }
        ],
    )
    db.add(schedule)
    await db.commit()
    await db.refresh(schedule)
    return schedule


async def create_or_update_weekly_schedule(
    db: AsyncSession,
    user: User,
    profile: StudentProfile,
    payload: ScheduleCreateRequest,
) -> LearningScheduleResponse:
    tz = resolve_timezone(payload.timezone)
    week_start, week_end = _week_bounds_for_tz(tz, payload.week_start_date)

    res = await db.execute(
        select(LearningSchedule).where(
            LearningSchedule.student_id == profile.id,
            LearningSchedule.week_start_date == week_start,
            LearningSchedule.status == "active",
        )
    )
    schedule = res.scalar_one_or_none()
    if schedule:
        if payload.title:
            schedule.title = payload.title.strip()
        schedule.timezone = payload.timezone
        schedule.weekly_study_hours_target = payload.weekly_study_hours_target
        schedule.available_days = payload.available_days
        _append_schedule_history(
            schedule,
            "schedule_updated",
            f"Updated weekly target to {payload.weekly_study_hours_target}h ({payload.timezone}).",
        )
    else:
        schedule = LearningSchedule(
            student_id=profile.id,
            title=payload.title or f"Weekly Learning Plan ({week_start.strftime('%b %d')} – {week_end.strftime('%b %d')})",
            week_start_date=week_start,
            week_end_date=week_end,
            timezone=payload.timezone,
            weekly_study_hours_target=payload.weekly_study_hours_target,
            available_days=payload.available_days,
            status="active",
            schedule_history=[
                {
                    "timestamp": datetime.now(timezone.utc).isoformat(),
                    "action": "schedule_created",
                    "summary": f"Created weekly schedule ({payload.weekly_study_hours_target}h target).",
                }
            ],
        )
        db.add(schedule)

    db.add(
        ActivityLog(
            user_id=user.id,
            action_type="weekly_schedule_saved",
            description=f"Saved weekly learning schedule '{schedule.title}'",
        )
    )
    await db.commit()
    await db.refresh(schedule)
    return LearningScheduleResponse.model_validate(schedule, from_attributes=True)


async def add_learning_activity(
    db: AsyncSession,
    user: User,
    profile: StudentProfile,
    payload: ActivityCreateRequest,
) -> LearningActivityResponse:
    if payload.schedule_id:
        s_res = await db.execute(
            select(LearningSchedule).where(
                LearningSchedule.id == payload.schedule_id,
                LearningSchedule.student_id == profile.id,
            )
        )
        schedule = s_res.scalar_one_or_none()
        if not schedule:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Schedule not found.")
    else:
        schedule = await get_or_create_active_schedule(db, profile)

    tz = resolve_timezone(schedule.timezone)
    due_at = (
        _ensure_utc(payload.due_at)
        if payload.due_at
        else _compute_due_at(payload.scheduled_date, payload.scheduled_start_time, tz)
    )

    act = LearningActivity(
        schedule_id=schedule.id,
        student_id=profile.id,
        title=payload.title.strip(),
        description=payload.description,
        skill_name=payload.skill_name,
        activity_type=payload.activity_type,
        priority=payload.priority,
        estimated_minutes=payload.estimated_minutes,
        scheduled_date=payload.scheduled_date,
        scheduled_start_time=payload.scheduled_start_time,
        due_at=due_at,
        original_due_at=due_at,
        status="planned",
    )
    db.add(act)
    _append_schedule_history(
        schedule,
        "activity_added",
        f"Planned '{act.title}' on {act.scheduled_date} at {act.scheduled_start_time}.",
    )
    db.add(
        ActivityLog(
            user_id=user.id,
            action_type="activity_scheduled",
            description=f"Scheduled '{act.title}' for {act.scheduled_date}",
        )
    )
    await db.commit()
    refreshed = await db.execute(
        select(LearningActivity)
        .options(selectinload(LearningActivity.completion))
        .where(LearningActivity.id == act.id)
    )
    return _serialize_activity(refreshed.scalar_one(), datetime.now(timezone.utc))


async def update_or_reschedule_activity(
    db: AsyncSession,
    user: User,
    profile: StudentProfile,
    activity_id: uuid.UUID,
    payload: ActivityUpdateRequest,
) -> LearningActivityResponse:
    res = await db.execute(
        select(LearningActivity)
        .options(selectinload(LearningActivity.completion), selectinload(LearningActivity.schedule))
        .where(
            LearningActivity.id == activity_id,
            LearningActivity.student_id == profile.id,
        )
    )
    act = res.scalar_one_or_none()
    if not act:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Learning activity not found.")

    schedule = act.schedule
    tz = resolve_timezone(schedule.timezone if schedule else "Asia/Kolkata")
    old_date, old_time = act.scheduled_date, act.scheduled_start_time

    if payload.title is not None:
        act.title = payload.title.strip()
    if payload.description is not None:
        act.description = payload.description
    if payload.skill_name is not None:
        act.skill_name = payload.skill_name
    if payload.priority is not None:
        act.priority = payload.priority
    if payload.estimated_minutes is not None:
        act.estimated_minutes = payload.estimated_minutes

    rescheduled = False
    if payload.scheduled_date is not None and payload.scheduled_date != act.scheduled_date:
        act.scheduled_date = payload.scheduled_date
        rescheduled = True
    if payload.scheduled_start_time is not None and payload.scheduled_start_time != act.scheduled_start_time:
        act.scheduled_start_time = payload.scheduled_start_time
        rescheduled = True

    if payload.due_at is not None:
        act.due_at = _ensure_utc(payload.due_at)
        rescheduled = True
    elif rescheduled:
        act.due_at = _compute_due_at(act.scheduled_date, act.scheduled_start_time, tz)

    if rescheduled:
        if act.original_due_at is None:
            act.original_due_at = act.due_at
        act.rescheduled_count = (act.rescheduled_count or 0) + 1
        if act.status != "completed":
            act.status = "rescheduled"
        if schedule:
            reason_note = f" ({payload.reason})" if payload.reason else ""
            _append_schedule_history(
                schedule,
                "activity_rescheduled",
                f"Rescheduled '{act.title}' from {old_date} {old_time} to {act.scheduled_date} {act.scheduled_start_time}{reason_note}.",
            )

    db.add(
        ActivityLog(
            user_id=user.id,
            action_type="activity_rescheduled" if rescheduled else "activity_updated",
            description=f"Updated scheduled activity '{act.title}'",
        )
    )
    await db.commit()
    refreshed = await db.execute(
        select(LearningActivity)
        .options(selectinload(LearningActivity.completion))
        .where(LearningActivity.id == act.id)
    )
    return _serialize_activity(refreshed.scalar_one(), datetime.now(timezone.utc))


async def complete_learning_activity(
    db: AsyncSession,
    user: User,
    profile: StudentProfile,
    activity_id: uuid.UUID,
    payload: ActivityCompleteRequest,
) -> LearningActivityResponse:
    res = await db.execute(
        select(LearningActivity)
        .options(selectinload(LearningActivity.completion), selectinload(LearningActivity.schedule))
        .where(
            LearningActivity.id == activity_id,
            LearningActivity.student_id == profile.id,
        )
    )
    act = res.scalar_one_or_none()
    if not act:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Learning activity not found.")

    now_utc = datetime.now(timezone.utc)
    act.status = "completed"
    actual_mins = payload.actual_minutes or act.estimated_minutes

    if act.completion:
        act.completion.actual_minutes = actual_mins
        act.completion.notes = payload.notes
    else:
        comp = ActivityCompletion(
            activity_id=act.id,
            student_id=profile.id,
            completed_at=now_utc,
            actual_minutes=actual_mins,
            verification_source="manual",
            notes=payload.notes,
        )
        act.completion = comp
        db.add(comp)

    if act.schedule:
        _append_schedule_history(
            act.schedule,
            "activity_completed",
            f"Completed '{act.title}' ({actual_mins} mins).",
        )
        await generate_weekly_progress_report(db, profile, act.schedule)

    db.add(
        ActivityLog(
            user_id=user.id,
            action_type="activity_completed",
            description=f"Completed learning activity '{act.title}' ({actual_mins}m)",
        )
    )
    await db.commit()
    res_refreshed = await db.execute(
        select(LearningActivity)
        .options(selectinload(LearningActivity.completion))
        .execution_options(populate_existing=True)
        .where(LearningActivity.id == act.id)
    )
    return _serialize_activity(res_refreshed.scalar_one(), datetime.now(timezone.utc))


async def delete_learning_activity(
    db: AsyncSession,
    user: User,
    profile: StudentProfile,
    activity_id: uuid.UUID,
) -> None:
    res = await db.execute(
        select(LearningActivity)
        .options(selectinload(LearningActivity.schedule))
        .where(
            LearningActivity.id == activity_id,
            LearningActivity.student_id == profile.id,
        )
    )
    act = res.scalar_one_or_none()
    if not act:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Learning activity not found.")
    title = act.title
    schedule = act.schedule
    await db.delete(act)
    if schedule:
        _append_schedule_history(schedule, "activity_deleted", f"Removed '{title}' from schedule.")
    db.add(
        ActivityLog(
            user_id=user.id,
            action_type="activity_deleted",
            description=f"Removed scheduled activity '{title}'",
        )
    )
    await db.commit()


async def sync_roadmap_and_goals_into_schedule(
    db: AsyncSession,
    user: User,
    profile: StudentProfile,
) -> int:
    """Import active unfinished LearningGoals and RoadmapItems into the current weekly schedule."""
    schedule = await get_or_create_active_schedule(db, profile)
    tz = resolve_timezone(schedule.timezone)

    existing_res = await db.execute(
        select(LearningActivity).where(LearningActivity.schedule_id == schedule.id)
    )
    existing = list(existing_res.scalars().all())
    existing_rm_ids = {a.roadmap_item_id for a in existing if a.roadmap_item_id}
    existing_goal_ids = {a.goal_id for a in existing if a.goal_id}

    added = 0
    local_today = datetime.now(tz).date()

    rm_res = await db.execute(
        select(LearningRoadmap)
        .options(selectinload(LearningRoadmap.items).selectinload(RoadmapItem.resource))
        .where(LearningRoadmap.student_id == profile.id)
        .order_by(desc(LearningRoadmap.created_at))
        .limit(1)
    )
    latest_rm = rm_res.scalar_one_or_none()
    if latest_rm:
        for item in latest_rm.items:
            if item.status == "completed" or item.id in existing_rm_ids:
                continue
            target_day = min(schedule.week_end_date, local_today + timedelta(days=added))
            due_at = _compute_due_at(target_day, "19:00", tz)
            title = item.resource.title if item.resource else item.phase_title
            db.add(
                LearningActivity(
                    schedule_id=schedule.id,
                    student_id=profile.id,
                    roadmap_item_id=item.id,
                    title=title[:210],
                    description=item.rationale,
                    activity_type=item.resource.resource_type if item.resource else "study",
                    priority="high" if added == 0 else "medium",
                    estimated_minutes=60,
                    scheduled_date=target_day,
                    scheduled_start_time="19:00",
                    due_at=due_at,
                    original_due_at=due_at,
                    status="planned",
                )
            )
            added += 1
            if added >= 4:
                break

    goals_res = await db.execute(
        select(LearningGoal).where(
            LearningGoal.student_id == profile.id,
            LearningGoal.status != "completed",
        )
    )
    for goal in goals_res.scalars().all():
        if goal.id in existing_goal_ids:
            continue
        target_day = min(schedule.week_end_date, local_today + timedelta(days=added % 6))
        due_at = _compute_due_at(target_day, "18:00", tz)
        db.add(
            LearningActivity(
                schedule_id=schedule.id,
                student_id=profile.id,
                goal_id=goal.id,
                title=f"Goal Milestone: {goal.title}"[:210],
                description="Synced from your Learning Goals",
                activity_type="practice",
                priority=goal.priority or "medium",
                estimated_minutes=45,
                scheduled_date=target_day,
                scheduled_start_time="18:00",
                due_at=due_at,
                original_due_at=due_at,
                status="planned",
            )
        )
        added += 1

    if added > 0:
        _append_schedule_history(
            schedule,
            "synced_from_roadmap_goals",
            f"Synced {added} unfinished roadmap/goal item(s) into this week's schedule.",
        )
        db.add(
            ActivityLog(
                user_id=user.id,
                action_type="schedule_synced",
                description=f"Imported {added} learning activities from roadmap and goals",
            )
        )
        await db.commit()

    return added


async def build_accountability_dashboard(
    db: AsyncSession,
    profile: StudentProfile,
) -> AccountabilityDashboardResponse:
    schedule = await get_or_create_active_schedule(db, profile)
    pref = await get_or_create_notification_preferences(db, profile)

    act_res = await db.execute(
        select(LearningActivity)
        .options(selectinload(LearningActivity.completion))
        .where(LearningActivity.schedule_id == schedule.id)
        .order_by(LearningActivity.due_at.asc())
    )
    activities = list(act_res.scalars().all())
    now_utc = datetime.now(timezone.utc)
    lead_hours = pref.deadline_reminder_hours or 24

    serialized = [_serialize_activity(a, now_utc, lead_hours=lead_hours) for a in activities]
    completed = [a for a in serialized if a.status == "completed"]
    incomplete = [a for a in serialized if a.status != "completed"]
    overdue = [a for a in incomplete if a.is_overdue]
    upcoming = [a for a in incomplete if a.is_upcoming_deadline]

    planned_count = len(serialized)
    completion_pct = round((len(completed) / planned_count) * 100.0, 1) if planned_count else 0.0
    total_mins = sum(a.estimated_minutes for a in serialized)
    completed_mins = sum(
        (a.completion.actual_minutes if a.completion else a.estimated_minutes)
        for a in completed
    )

    latest_report = await generate_weekly_progress_report(db, profile, schedule)
    await db.commit()

    reports_history = await list_weekly_reports(db, profile)
    notifications = await list_student_notifications(db, profile)
    unread_count = sum(1 for n in notifications if not n.is_read)

    plan_res = await db.execute(
        select(RecoveryPlan)
        .where(RecoveryPlan.schedule_id == schedule.id)
        .order_by(desc(RecoveryPlan.created_at))
        .limit(1)
    )
    active_plan = plan_res.scalar_one_or_none()

    return AccountabilityDashboardResponse(
        schedule=LearningScheduleResponse.model_validate(schedule, from_attributes=True),
        weekly_completion_percent=completion_pct,
        planned_count=planned_count,
        completed_count=len(completed),
        incomplete_count=len(incomplete),
        overdue_count=len(overdue),
        upcoming_deadline_count=len(upcoming),
        completed_minutes=completed_mins,
        total_planned_minutes=total_mins,
        completed_activities=completed,
        incomplete_activities=incomplete,
        overdue_activities=overdue,
        upcoming_deadlines=upcoming,
        all_activities=serialized,
        unread_notification_count=unread_count,
        notifications=notifications,
        preferences=NotificationPreferenceResponse.model_validate(pref),
        latest_weekly_report=latest_report,
        weekly_reports_history=reports_history,
        active_recovery_plan=(
            RecoveryPlanResponse.model_validate(active_plan) if active_plan else None
        ),
    )


async def generate_ai_recovery_plan(
    db: AsyncSession,
    user: User,
    profile: StudentProfile,
    payload: RecoveryGenerateRequest,
) -> RecoveryPlanResponse:
    """Invoke LangGraph Recovery Planner and save a pending proposal without modifying existing activities."""
    schedule = await get_or_create_active_schedule(db, profile)
    act_res = await db.execute(
        select(LearningActivity)
        .where(LearningActivity.schedule_id == schedule.id)
        .order_by(LearningActivity.due_at.asc())
    )
    activities = list(act_res.scalars().all())
    now_utc = datetime.now(timezone.utc)

    completed_count = sum(1 for a in activities if a.status == "completed")
    incomplete_inputs = [
        RecoveryActivityInput(
            activity_id=str(a.id),
            title=a.title,
            skill_name=a.skill_name,
            activity_type=a.activity_type,
            priority=a.priority,
            estimated_minutes=a.estimated_minutes,
            due_at_iso=_ensure_utc(a.due_at).isoformat(),
            is_overdue=_ensure_utc(a.due_at) < now_utc,
        )
        for a in activities
        if a.status != "completed"
    ]

    graph_input = RecoveryPlannerInput(
        student_name=profile.full_name,
        timezone=schedule.timezone,
        week_start_date=schedule.week_start_date.isoformat(),
        week_end_date=schedule.week_end_date.isoformat(),
        available_hours=payload.available_hours,
        preferred_days=payload.preferred_days,
        student_note=payload.student_note,
        completed_count=completed_count,
        total_count=len(activities),
        incomplete_activities=incomplete_inputs,
    )

    state = await run_recovery_planner_workflow(graph_input)
    plan_out = state["recovery_plan"]
    assert plan_out is not None

    plan_record = RecoveryPlan(
        student_id=profile.id,
        schedule_id=schedule.id,
        available_hours=payload.available_hours,
        preferred_days=payload.preferred_days,
        analysis_summary=plan_out.analysis_summary,
        coaching_note=plan_out.coaching_note,
        proposed_slots=[slot.model_dump(mode="json") for slot in plan_out.prioritized_slots],
        warnings=state.get("warnings", []),
        status="pending_approval",
    )
    db.add(plan_record)
    db.add(
        ActivityLog(
            user_id=user.id,
            action_type="recovery_plan_generated",
            description=f"Generated AI recovery schedule proposal ({len(plan_out.prioritized_slots)} slot(s))",
        )
    )
    await db.commit()
    await db.refresh(plan_record)
    return RecoveryPlanResponse.model_validate(plan_record)


async def respond_to_recovery_plan(
    db: AsyncSession,
    user: User,
    profile: StudentProfile,
    plan_id: uuid.UUID,
    payload: RecoveryRespondRequest,
) -> RecoveryPlanResponse:
    """Explicitly accept, edit & apply, or reject an AI recovery schedule proposal."""
    res = await db.execute(
        select(RecoveryPlan).where(
            RecoveryPlan.id == plan_id,
            RecoveryPlan.student_id == profile.id,
        )
    )
    plan = res.scalar_one_or_none()
    if not plan:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Recovery plan not found.")

    sched_res = await db.execute(
        select(LearningSchedule).where(LearningSchedule.id == plan.schedule_id)
    )
    schedule = sched_res.scalar_one_or_none()
    if not schedule:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Schedule not found.")

    now_utc = datetime.now(timezone.utc)
    if payload.action == "reject":
        plan.status = "rejected"
        plan.responded_at = now_utc
        _append_schedule_history(
            schedule,
            "recovery_rejected",
            "Student reviewed and rejected AI recovery schedule proposal (existing schedule kept unchanged).",
        )
        db.add(
            ActivityLog(
                user_id=user.id,
                action_type="recovery_plan_rejected",
                description="Rejected AI recovery schedule proposal",
            )
        )
        await db.commit()
        await db.refresh(plan)
        return RecoveryPlanResponse.model_validate(plan)

    tz = resolve_timezone(schedule.timezone)
    edit_map = {e.activity_id: e for e in payload.edited_slots}
    updated_slots = []
    applied_count = 0

    for slot in plan.proposed_slots:
        act_id_str = str(slot.get("activity_id", ""))
        override = edit_map.get(act_id_str)
        target_date_str = (
            override.scheduled_date.isoformat() if override else str(slot.get("scheduled_date"))
        )
        target_time = (
            override.scheduled_start_time if override else str(slot.get("scheduled_start_time", "18:00"))
        )
        try:
            act_uuid = uuid.UUID(act_id_str)
            target_date = date.fromisoformat(target_date_str)
        except ValueError:
            continue

        act_res = await db.execute(
            select(LearningActivity).where(
                LearningActivity.id == act_uuid,
                LearningActivity.student_id == profile.id,
            )
        )
        act = act_res.scalar_one_or_none()
        if not act or act.status == "completed":
            continue

        if act.original_due_at is None:
            act.original_due_at = act.due_at
        act.scheduled_date = target_date
        act.scheduled_start_time = target_time
        act.due_at = _compute_due_at(target_date, target_time, tz)
        act.rescheduled_count = (act.rescheduled_count or 0) + 1
        act.status = "rescheduled"
        applied_count += 1

        new_slot = dict(slot)
        new_slot["scheduled_date"] = target_date_str
        new_slot["scheduled_start_time"] = target_time
        updated_slots.append(new_slot)

    plan.proposed_slots = updated_slots or plan.proposed_slots
    plan.status = "edited_and_accepted" if payload.action == "edit" else "accepted"
    plan.responded_at = now_utc
    _append_schedule_history(
        schedule,
        f"recovery_{plan.status}",
        f"Applied AI recovery schedule ({applied_count} activity slot(s) rescheduled after student approval).",
    )
    db.add(
        ActivityLog(
            user_id=user.id,
            action_type="recovery_plan_accepted",
            description=f"Approved AI recovery schedule ({applied_count} activities rescheduled)",
        )
    )
    await db.commit()
    await db.refresh(plan)
    return RecoveryPlanResponse.model_validate(plan)
