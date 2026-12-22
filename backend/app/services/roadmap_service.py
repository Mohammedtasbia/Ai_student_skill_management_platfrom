"""Learning roadmap persistence, progress tracking, and learning goals service."""

import uuid
from datetime import datetime, timezone

from app.models import (
    ActivityLog,
    AIAnalysisRun,
    Assessment,
    AssessmentAttempt,
    Career,
    LearningGoal,
    LearningResource,
    LearningRoadmap,
    ResourceSkill,
    RoadmapItem,
    StudentProfile,
    StudentSkill,
    User,
)
from app.schemas.career import (
    LearningGoalCreate,
    LearningGoalResponse,
    LearningGoalUpdate,
    ProgressOverviewResponse,
    ProgressTrendPoint,
    RoadmapItemResponse,
    RoadmapItemUpdate,
    RoadmapResponse,
)
from app.services.gap_calculator_service import calculate_career_gap, rank_careers_for_student
from app.services.vector_search_service import find_relevant_resources_for_gaps
from fastapi import HTTPException, status
from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload


def _serialize_roadmap(roadmap: LearningRoadmap) -> RoadmapResponse:
    items_out: list[RoadmapItemResponse] = []
    for item in roadmap.items:
        res = item.resource
        items_out.append(
            RoadmapItemResponse(
                id=item.id,
                resource_id=item.resource_id,
                resource_title=res.title if res else None,
                resource_type=res.resource_type if res else None,
                resource_url=res.url if res else None,
                youtube_url=res.youtube_url if res else None,
                theory_notes=res.theory_notes if res else None,
                provider=res.provider if res else None,
                duration_hours=res.duration_hours if res else None,
                week_number=item.week_number,
                phase_title=item.phase_title,
                rationale=item.rationale,
                status=item.status,
                progress_percent=item.progress_percent,
                completed_at=item.completed_at,
            )
        )

    completion = (
        round(sum(i.progress_percent for i in items_out) / len(items_out), 1)
        if items_out
        else 0.0
    )

    return RoadmapResponse(
        id=roadmap.id,
        career_id=roadmap.career_id,
        career_title=roadmap.career.title if roadmap.career else None,
        title=roadmap.title,
        total_weeks=roadmap.total_weeks,
        status=roadmap.status,
        completion_percent=completion,
        created_at=roadmap.created_at,
        items=items_out,
    )


async def list_student_roadmaps(
    db: AsyncSession, profile: StudentProfile
) -> list[RoadmapResponse]:
    res = await db.execute(
        select(LearningRoadmap)
        .options(
            selectinload(LearningRoadmap.career),
            selectinload(LearningRoadmap.items).selectinload(RoadmapItem.resource),
        )
        .where(LearningRoadmap.student_id == profile.id)
        .order_by(desc(LearningRoadmap.created_at))
    )
    return [_serialize_roadmap(rm) for rm in res.scalars().all()]


async def create_roadmap_from_analysis_or_gaps(
    db: AsyncSession,
    user: User,
    profile: StudentProfile,
    career_id: uuid.UUID | None = None,
    analysis_run: AIAnalysisRun | None = None,
) -> RoadmapResponse:
    """Create a structured LearningRoadmap grounded strictly in DB LearningResource IDs."""
    target_career: Career | None = None
    if career_id:
        c_res = await db.execute(select(Career).where(Career.id == career_id))
        target_career = c_res.scalar_one_or_none()
    if not target_career:
        ranked = await rank_careers_for_student(db, profile, limit=1)
        if ranked:
            c_res = await db.execute(select(Career).where(Career.id == ranked[0].career_id))
            target_career = c_res.scalar_one_or_none()

    plan_items_data: list[dict] = []
    if analysis_run and analysis_run.learning_plan_output:
        plan_items_data = analysis_run.learning_plan_output.get("roadmap_steps", [])

    roadmap_title = (
        f"Personalized {target_career.title} Learning Roadmap"
        if target_career
        else "Personalized Skill Growth Roadmap"
    )
    total_weeks = 8

    roadmap = LearningRoadmap(
        student_id=profile.id,
        career_id=target_career.id if target_career else None,
        analysis_run_id=analysis_run.id if analysis_run else None,
        title=roadmap_title,
        total_weeks=total_weeks,
        status="active",
    )
    db.add(roadmap)
    await db.flush()

    added_items = 0
    if plan_items_data:
        for step in plan_items_data:
            res_id = None
            raw_rid = step.get("resource_id")
            if raw_rid:
                try:
                    rid = uuid.UUID(str(raw_rid))
                    r_check = await db.execute(
                        select(LearningResource.id).where(LearningResource.id == rid)
                    )
                    if r_check.scalar_one_or_none():
                        res_id = rid
                except ValueError:
                    res_id = None
            if res_id is None:
                continue
            db.add(
                RoadmapItem(
                    roadmap_id=roadmap.id,
                    resource_id=res_id,
                    week_number=int(step.get("week_number", added_items * 2 + 1)),
                    phase_title=str(step.get("phase_title", f"Phase {added_items + 1}")),
                    rationale=str(step.get("rationale", "Addresses priority skill gap.")),
                    status="pending",
                    progress_percent=0,
                )
            )
            added_items += 1

    # Fallback deterministic resource selection if AI plan had no valid DB IDs
    if added_items == 0:
        gap_skill_ids: list[uuid.UUID] = []
        if target_career:
            gap_resp = await calculate_career_gap(db, profile, target_career.id)
            gap_skill_ids = [g.skill_id for g in gap_resp.gaps if g.gap_points > 0]
        resources = await find_relevant_resources_for_gaps(db, gap_skill_ids, limit=6)
        for idx, res_obj in enumerate(resources):
            db.add(
                RoadmapItem(
                    roadmap_id=roadmap.id,
                    resource_id=res_obj.id,
                    week_number=min(total_weeks, idx * 2 + 1),
                    phase_title=f"Weeks {idx * 2 + 1}-{min(total_weeks, idx * 2 + 2)}: {res_obj.resource_type.title()}",
                    rationale=f"Recommended {res_obj.resource_type} from {res_obj.provider} to close priority skill gaps.",
                    status="pending",
                    progress_percent=0,
                )
            )

    db.add(
        ActivityLog(
            user_id=user.id,
            action_type="roadmap_generated",
            description=f"Generated {roadmap_title}",
            metadata_json={"roadmap_id": str(roadmap.id)},
        )
    )
    await db.commit()

    refreshed = await db.execute(
        select(LearningRoadmap)
        .options(
            selectinload(LearningRoadmap.career),
            selectinload(LearningRoadmap.items).selectinload(RoadmapItem.resource),
        )
        .where(LearningRoadmap.id == roadmap.id)
    )
    return _serialize_roadmap(refreshed.scalar_one())


async def update_roadmap_item_progress(
    db: AsyncSession,
    user: User,
    profile: StudentProfile,
    item_id: uuid.UUID,
    payload: RoadmapItemUpdate,
) -> RoadmapItemResponse:
    res = await db.execute(
        select(RoadmapItem)
        .options(
            selectinload(RoadmapItem.roadmap),
            selectinload(RoadmapItem.resource),
        )
        .where(RoadmapItem.id == item_id)
    )
    item = res.scalar_one_or_none()
    if not item or item.roadmap.student_id != profile.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Roadmap item not found.")

    item.status = payload.status
    item.progress_percent = 100 if payload.status == "completed" else payload.progress_percent
    if payload.status == "completed":
        item.completed_at = datetime.now(timezone.utc)
    else:
        item.completed_at = None

    db.add(
        ActivityLog(
            user_id=user.id,
            action_type="roadmap_progress",
            description=f"Updated '{item.phase_title}' to {item.status} ({item.progress_percent}%)",
            metadata_json={"item_id": str(item.id), "status": item.status},
        )
    )
    await db.commit()
    await recalculate_student_learning_goals(db, profile)
    await db.refresh(item)

    r = item.resource
    return RoadmapItemResponse(
        id=item.id,
        resource_id=item.resource_id,
        resource_title=r.title if r else None,
        resource_type=r.resource_type if r else None,
        resource_url=r.url if r else None,
        provider=r.provider if r else None,
        duration_hours=r.duration_hours if r else None,
        week_number=item.week_number,
        phase_title=item.phase_title,
        rationale=item.rationale,
        status=item.status,
        progress_percent=item.progress_percent,
        completed_at=item.completed_at,
    )


async def mark_roadmap_item_opened(
    db: AsyncSession,
    user: User,
    profile: StudentProfile,
    item_id: uuid.UUID,
) -> RoadmapItemResponse:
    """Automatically transition a roadmap item to in_progress when opened/read."""
    res = await db.execute(
        select(RoadmapItem)
        .options(
            selectinload(RoadmapItem.roadmap),
            selectinload(RoadmapItem.resource),
        )
        .where(RoadmapItem.id == item_id)
    )
    item = res.scalar_one_or_none()
    if not item or item.roadmap.student_id != profile.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Roadmap item not found.")

    if item.status == "pending":
        item.status = "in_progress"
        item.progress_percent = 50
        db.add(
            ActivityLog(
                user_id=user.id,
                action_type="roadmap_resource_opened",
                description=f"Started '{item.resource.title if item.resource else item.phase_title}'",
                metadata_json={"item_id": str(item.id)},
            )
        )
        await db.commit()
        await recalculate_student_learning_goals(db, profile)
        await db.refresh(item)

    r = item.resource
    return RoadmapItemResponse(
        id=item.id,
        resource_id=item.resource_id,
        resource_title=r.title if r else None,
        resource_type=r.resource_type if r else None,
        resource_url=r.url if r else None,
        provider=r.provider if r else None,
        duration_hours=r.duration_hours if r else None,
        week_number=item.week_number,
        phase_title=item.phase_title,
        rationale=item.rationale,
        status=item.status,
        progress_percent=item.progress_percent,
        completed_at=item.completed_at,
    )


async def auto_complete_roadmap_items_for_skill(
    db: AsyncSession,
    user: User,
    profile: StudentProfile,
    skill_id: uuid.UUID,
) -> int:
    """Automatically mark roadmap items completed when the student passes the skill assessment."""
    res = await db.execute(
        select(RoadmapItem)
        .join(LearningRoadmap, RoadmapItem.roadmap_id == LearningRoadmap.id)
        .join(ResourceSkill, RoadmapItem.resource_id == ResourceSkill.resource_id)
        .where(
            LearningRoadmap.student_id == profile.id,
            ResourceSkill.skill_id == skill_id,
            RoadmapItem.status != "completed",
        )
    )
    items = res.scalars().all()
    if not items:
        return 0
    now = datetime.now(timezone.utc)
    for item in items:
        item.status = "completed"
        item.progress_percent = 100
        item.completed_at = now
    db.add(
        ActivityLog(
            user_id=user.id,
            action_type="roadmap_auto_completed",
            description=f"Auto-completed {len(items)} roadmap module(s) by passing skill assessment",
            metadata_json={"skill_id": str(skill_id), "count": len(items)},
        )
    )
    await db.commit()
    return len(items)


SKILL_ALIASES = {
    "dsa": "data structures",
    "ml": "machine learning",
    "llm": "deep learning",
    "llms": "deep learning",
    "sql": "sql",
    "python": "python",
    "fastapi": "fastapi",
    "react": "react",
    "docker": "docker",
}


async def _compute_goal_metrics(db: AsyncSession, profile: StudentProfile) -> dict:
    skills_res = await db.execute(
        select(StudentSkill)
        .options(selectinload(StudentSkill.skill))
        .where(StudentSkill.student_id == profile.id)
    )
    student_skills = [ss for ss in skills_res.scalars().all() if ss.skill]

    attempts_res = await db.execute(
        select(AssessmentAttempt).where(AssessmentAttempt.student_id == profile.id)
    )
    attempts = attempts_res.scalars().all()
    avg_assessment = (
        sum(a.score_percent for a in attempts) / len(attempts) if attempts else 0.0
    )

    career_ranks = await rank_careers_for_student(db, profile, limit=25)

    rm_res = await db.execute(
        select(LearningRoadmap)
        .options(selectinload(LearningRoadmap.items))
        .where(LearningRoadmap.student_id == profile.id)
        .order_by(desc(LearningRoadmap.created_at))
        .limit(1)
    )
    latest_rm = rm_res.scalar_one_or_none()
    rm_pct = (
        sum(i.progress_percent for i in latest_rm.items) / len(latest_rm.items)
        if latest_rm and latest_rm.items
        else None
    )

    return {
        "student_skills": student_skills,
        "avg_assessment": avg_assessment,
        "has_attempts": len(attempts) > 0,
        "career_ranks": career_ranks,
        "rm_pct": rm_pct,
    }


def _score_single_goal(goal_title: str, metrics: dict) -> int:
    title_low = goal_title.lower().strip()

    # 1. Match against target Career readiness
    for car in metrics["career_ranks"]:
        car_low = car.career_title.lower()
        if car_low in title_low or title_low in car_low:
            return int(round(max(0.0, min(100.0, car.readiness_score))))

    # 2. Match against specific Skill (preferring verified assessed_score)
    for ss in metrics["student_skills"]:
        sk_low = ss.skill.name.lower()
        first_token = sk_low.split()[0]
        if sk_low in title_low or (len(first_token) >= 3 and first_token in title_low):
            score = ss.assessed_score if ss.assessed_score is not None else ss.combined_score
            return int(round(max(0.0, min(100.0, score))))

    for alias, target_prefix in SKILL_ALIASES.items():
        if alias in title_low.split():
            for ss in metrics["student_skills"]:
                if ss.skill.name.lower().startswith(target_prefix):
                    score = ss.assessed_score if ss.assessed_score is not None else ss.combined_score
                    return int(round(max(0.0, min(100.0, score))))

    # 3. General learning goal: verified assessment average (+ roadmap progress if active)
    avg_assess = metrics["avg_assessment"]
    rm_pct = metrics["rm_pct"]
    if rm_pct is not None and metrics["has_attempts"]:
        return int(round(0.6 * avg_assess + 0.4 * rm_pct))
    if metrics["has_attempts"]:
        return int(round(avg_assess))
    if rm_pct is not None:
        return int(round(rm_pct))
    return 0


async def recalculate_student_learning_goals(
    db: AsyncSession, profile: StudentProfile
) -> list[LearningGoal]:
    res = await db.execute(
        select(LearningGoal)
        .where(LearningGoal.student_id == profile.id)
        .order_by(desc(LearningGoal.created_at))
    )
    goals = list(res.scalars().all())
    if not goals:
        return []

    metrics = await _compute_goal_metrics(db, profile)
    changed = False
    for g in goals:
        new_pct = _score_single_goal(g.title, metrics)
        if g.status == "completed":
            new_status = "completed"
        else:
            new_status = "completed" if new_pct >= 100 else "active"
        if g.progress_percent != new_pct or g.status != new_status:
            g.progress_percent = new_pct
            g.status = new_status
            g.updated_at = datetime.now(timezone.utc)
            changed = True
    if changed:
        await db.commit()
        for g in goals:
            await db.refresh(g)
    return goals


async def list_learning_goals(
    db: AsyncSession, profile: StudentProfile
) -> list[LearningGoalResponse]:
    goals = await recalculate_student_learning_goals(db, profile)
    return [LearningGoalResponse.model_validate(g) for g in goals]


async def create_learning_goal(
    db: AsyncSession, user: User, profile: StudentProfile, payload: LearningGoalCreate
) -> LearningGoalResponse:
    metrics = await _compute_goal_metrics(db, profile)
    initial_pct = _score_single_goal(payload.title, metrics)
    now = datetime.now(timezone.utc)
    goal = LearningGoal(
        student_id=profile.id,
        title=payload.title.strip(),
        target_date=payload.target_date,
        priority=payload.priority,
        status="completed" if initial_pct >= 100 else "active",
        progress_percent=initial_pct,
        updated_at=now,
    )
    db.add(goal)
    db.add(
        ActivityLog(
            user_id=user.id,
            action_type="goal_created",
            description=f"Added learning goal '{goal.title}' ({goal.priority} priority)",
            metadata_json={"priority": goal.priority, "progress_percent": initial_pct},
        )
    )
    await db.commit()
    await db.refresh(goal)
    return LearningGoalResponse.model_validate(goal)


async def update_learning_goal(
    db: AsyncSession,
    user: User,
    profile: StudentProfile,
    goal_id: uuid.UUID,
    payload: LearningGoalUpdate,
) -> LearningGoalResponse:
    if payload.progress_percent is not None:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Goal progress is automatically calculated from your assessments and cannot be edited manually.",
        )
    res = await db.execute(
        select(LearningGoal).where(
            LearningGoal.id == goal_id, LearningGoal.student_id == profile.id
        )
    )
    goal = res.scalar_one_or_none()
    if not goal:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Learning goal not found.")

    if payload.title is not None:
        goal.title = payload.title.strip()
        metrics = await _compute_goal_metrics(db, profile)
        goal.progress_percent = _score_single_goal(goal.title, metrics)
    if "target_date" in payload.model_fields_set:
        goal.target_date = payload.target_date or None
    if payload.priority is not None:
        goal.priority = payload.priority
    if payload.status is not None:
        goal.status = payload.status
        if payload.status == "active" and goal.progress_percent >= 100:
            metrics = await _compute_goal_metrics(db, profile)
            goal.progress_percent = _score_single_goal(goal.title, metrics)

    goal.updated_at = datetime.now(timezone.utc)
    action_type = "goal_completed" if goal.status == "completed" else "goal_updated"
    action_desc = (
        f"Completed learning goal '{goal.title}'"
        if goal.status == "completed"
        else f"Updated learning goal '{goal.title}'"
    )
    db.add(
        ActivityLog(
            user_id=user.id,
            action_type=action_type,
            description=action_desc,
            metadata_json={"goal_id": str(goal.id), "status": goal.status, "priority": goal.priority},
        )
    )
    await db.commit()
    await db.refresh(goal)
    return LearningGoalResponse.model_validate(goal)


async def delete_learning_goal(
    db: AsyncSession, user: User, profile: StudentProfile, goal_id: uuid.UUID
) -> None:
    res = await db.execute(
        select(LearningGoal).where(
            LearningGoal.id == goal_id, LearningGoal.student_id == profile.id
        )
    )
    goal = res.scalar_one_or_none()
    if not goal:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Learning goal not found.")
    goal_title = goal.title
    await db.delete(goal)
    db.add(
        ActivityLog(
            user_id=user.id,
            action_type="goal_deleted",
            description=f"Removed learning goal '{goal_title}'",
            metadata_json={"goal_id": str(goal_id)},
        )
    )
    await db.commit()


async def get_student_progress_overview(
    db: AsyncSession, profile: StudentProfile
) -> ProgressOverviewResponse:
    goals = await recalculate_student_learning_goals(db, profile)

    attempts_res = await db.execute(
        select(AssessmentAttempt)
        .options(selectinload(AssessmentAttempt.assessment).selectinload(Assessment.skill))
        .where(AssessmentAttempt.student_id == profile.id)
        .order_by(AssessmentAttempt.completed_at.asc())
    )
    attempts = list(attempts_res.scalars().all())

    rm_res = await db.execute(
        select(LearningRoadmap)
        .options(selectinload(LearningRoadmap.items))
        .where(LearningRoadmap.student_id == profile.id)
        .order_by(desc(LearningRoadmap.created_at))
        .limit(1)
    )
    latest_rm = rm_res.scalar_one_or_none()
    roadmap_completion = (
        round(sum(i.progress_percent for i in latest_rm.items) / len(latest_rm.items), 1)
        if latest_rm and latest_rm.items
        else 0.0
    )

    total_goals = len(goals)
    completed_goals = sum(1 for g in goals if g.status == "completed")
    active_goals = total_goals - completed_goals
    avg_goal_progress = (
        round(sum(g.progress_percent for g in goals) / total_goals, 1)
        if total_goals
        else 0.0
    )

    total_assessments = len(attempts)
    passed_assessments = sum(1 for a in attempts if a.passed)
    avg_assessment_score = (
        round(sum(a.score_percent for a in attempts) / total_assessments, 1)
        if total_assessments
        else 0.0
    )

    trend_points: list[ProgressTrendPoint] = []
    for att in attempts:
        skill_or_title = (
            att.assessment.skill.name
            if att.assessment and att.assessment.skill
            else (att.assessment.title if att.assessment else "Assessment")
        )
        short_label = (
            f"{skill_or_title[:14]}…" if len(skill_or_title) > 16 else skill_or_title
        )
        passing_score = att.assessment.passing_score if att.assessment else 60.0
        trend_points.append(
            ProgressTrendPoint(
                label=short_label,
                source="assessment",
                score=round(att.score_percent, 1),
                assessment_score=round(att.score_percent, 1),
                goal_progress=avg_goal_progress if total_goals > 0 else None,
                benchmark=round(passing_score, 1),
                date=att.completed_at.date().isoformat() if att.completed_at else None,
            )
        )

    for g in reversed(goals):
        short_goal = f"{g.title[:14]}…" if len(g.title) > 16 else g.title
        trend_points.append(
            ProgressTrendPoint(
                label=short_goal,
                source="goal",
                score=float(g.progress_percent),
                assessment_score=avg_assessment_score if total_assessments > 0 else None,
                goal_progress=float(g.progress_percent),
                benchmark=70.0,
                date=g.target_date or g.created_at.date().isoformat(),
            )
        )

    if not trend_points and latest_rm and latest_rm.items:
        for item in latest_rm.items:
            trend_points.append(
                ProgressTrendPoint(
                    label=f"Week {item.week_number}",
                    source="roadmap",
                    score=float(item.progress_percent),
                    assessment_score=None,
                    goal_progress=float(item.progress_percent),
                    benchmark=70.0,
                    date=latest_rm.created_at.date().isoformat(),
                )
            )

    return ProgressOverviewResponse(
        total_goals=total_goals,
        completed_goals=completed_goals,
        active_goals=active_goals,
        avg_goal_progress=avg_goal_progress,
        total_assessments=total_assessments,
        passed_assessments=passed_assessments,
        avg_assessment_score=avg_assessment_score,
        roadmap_completion_percent=roadmap_completion,
        trend_points=trend_points,
    )
