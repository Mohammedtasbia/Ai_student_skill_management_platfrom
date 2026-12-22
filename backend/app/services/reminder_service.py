"""Smart Alert, Email Delivery, Deduplication, Notification Preferences, and Weekly Summary Service."""

import asyncio
import smtplib
import uuid
from datetime import datetime, timedelta, timezone
from email.message import EmailMessage
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from app.core.config import get_settings
from app.models import (
    LearningActivity,
    LearningReminder,
    LearningSchedule,
    Notification,
    NotificationPreference,
    StudentProfile,
    User,
    WeeklyProgressReport,
)
from app.schemas.accountability import (
    NotificationPreferenceResponse,
    NotificationPreferenceUpdate,
    NotificationResponse,
    ReminderCycleSummary,
    WeeklyProgressReportResponse,
)
from fastapi import HTTPException, status
from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession


def resolve_timezone(tz_name: str | None) -> ZoneInfo:
    try:
        return ZoneInfo((tz_name or "Asia/Kolkata").strip())
    except (ZoneInfoNotFoundError, Exception):  # noqa: BLE001
        return ZoneInfo("UTC")


def _ensure_aware_utc(dt: datetime) -> datetime:
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def _in_quiet_hours(local_dt: datetime, pref: NotificationPreference) -> bool:
    if not pref.quiet_hours_start or not pref.quiet_hours_end:
        return False
    cur_hhmm = local_dt.strftime("%H:%M")
    start, end = pref.quiet_hours_start, pref.quiet_hours_end
    if start <= end:
        return start <= cur_hhmm <= end
    return cur_hhmm >= start or cur_hhmm <= end


def _send_smtp_sync(to_email: str, subject: str, body: str) -> str:
    settings = get_settings()
    if not settings.SMTP_HOST or not settings.SMTP_USERNAME:
        return "logged_dry_run"

    msg = EmailMessage()
    msg["From"] = settings.SMTP_FROM_EMAIL
    msg["To"] = to_email
    msg["Subject"] = subject
    msg.set_content(body)

    try:
        with smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT, timeout=10) as server:
            if settings.SMTP_USE_TLS:
                server.starttls()
            if settings.SMTP_PASSWORD:
                server.login(settings.SMTP_USERNAME, settings.SMTP_PASSWORD)
            server.send_message(msg)
        return "sent"
    except Exception:  # noqa: BLE001
        return "failed"


async def send_email_notification(to_email: str, subject: str, body: str) -> str:
    return await asyncio.to_thread(_send_smtp_sync, to_email, subject, body)


async def get_or_create_notification_preferences(
    db: AsyncSession, profile: StudentProfile
) -> NotificationPreference:
    res = await db.execute(
        select(NotificationPreference).where(NotificationPreference.student_id == profile.id)
    )
    pref = res.scalar_one_or_none()
    if not pref:
        pref = NotificationPreference(
            student_id=profile.id,
            in_app_enabled=True,
            email_enabled=False,
            daily_reminder_enabled=True,
            daily_reminder_time="09:00",
            deadline_reminder_hours=24,
            weekly_summary_enabled=True,
            timezone="Asia/Kolkata",
        )
        db.add(pref)
        await db.commit()
        await db.refresh(pref)
    return pref


async def update_notification_preferences(
    db: AsyncSession, profile: StudentProfile, payload: NotificationPreferenceUpdate
) -> NotificationPreferenceResponse:
    pref = await get_or_create_notification_preferences(db, profile)
    updates = payload.model_dump(exclude_unset=True)
    if "timezone" in updates and updates["timezone"]:
        try:
            ZoneInfo(updates["timezone"])
        except ZoneInfoNotFoundError as exc:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Unknown timezone '{updates['timezone']}'. Use an IANA timezone like 'Asia/Kolkata' or 'UTC'.",
            ) from exc

    for key, val in updates.items():
        setattr(pref, key, val)
    pref.updated_at = datetime.now(timezone.utc)
    await db.commit()
    await db.refresh(pref)
    return NotificationPreferenceResponse.model_validate(pref)


async def list_student_notifications(
    db: AsyncSession, profile: StudentProfile, limit: int = 30
) -> list[NotificationResponse]:
    res = await db.execute(
        select(Notification)
        .where(Notification.student_id == profile.id)
        .order_by(desc(Notification.created_at))
        .limit(limit)
    )
    return [NotificationResponse.model_validate(n) for n in res.scalars().all()]


async def mark_notification_read(
    db: AsyncSession, profile: StudentProfile, notification_id: uuid.UUID
) -> NotificationResponse:
    res = await db.execute(
        select(Notification).where(
            Notification.id == notification_id,
            Notification.student_id == profile.id,
        )
    )
    notif = res.scalar_one_or_none()
    if not notif:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Notification not found.")
    if not notif.is_read:
        notif.is_read = True
        notif.read_at = datetime.now(timezone.utc)
        await db.commit()
        await db.refresh(notif)
    return NotificationResponse.model_validate(notif)


async def mark_all_notifications_read(db: AsyncSession, profile: StudentProfile) -> int:
    res = await db.execute(
        select(Notification).where(
            Notification.student_id == profile.id,
            Notification.is_read.is_(False),
        )
    )
    now = datetime.now(timezone.utc)
    items = list(res.scalars().all())
    for item in items:
        item.is_read = True
        item.read_at = now
    if items:
        await db.commit()
    return len(items)


async def generate_weekly_progress_report(
    db: AsyncSession,
    profile: StudentProfile,
    schedule: LearningSchedule,
) -> WeeklyProgressReport:
    act_res = await db.execute(
        select(LearningActivity).where(LearningActivity.schedule_id == schedule.id)
    )
    activities = list(act_res.scalars().all())
    now_utc = datetime.now(timezone.utc)

    planned_count = len(activities)
    completed = [a for a in activities if a.status == "completed"]
    incomplete = [a for a in activities if a.status != "completed"]
    overdue = [a for a in incomplete if _ensure_aware_utc(a.due_at) < now_utc]

    completion_pct = round((len(completed) / planned_count) * 100.0, 1) if planned_count else 0.0
    total_mins = sum(a.estimated_minutes for a in activities)
    completed_mins = sum(a.estimated_minutes for a in completed)

    if planned_count == 0:
        summary_text = (
            f"No activities scheduled yet for week {schedule.week_start_date} to "
            f"{schedule.week_end_date}. Add tasks or sync from your Learning Roadmap."
        )
    else:
        summary_text = (
            f"Week {schedule.week_start_date} to {schedule.week_end_date}: "
            f"Completed {len(completed)} of {planned_count} planned activities ({completion_pct}%), "
            f"logging {completed_mins} of {total_mins} planned minutes. "
            f"{len(incomplete)} unfinished ({len(overdue)} overdue)."
        )

    rep_res = await db.execute(
        select(WeeklyProgressReport).where(
            WeeklyProgressReport.student_id == profile.id,
            WeeklyProgressReport.week_start_date == schedule.week_start_date,
        )
    )
    report = rep_res.scalar_one_or_none()
    if report:
        report.schedule_id = schedule.id
        report.week_end_date = schedule.week_end_date
        report.planned_count = planned_count
        report.completed_count = len(completed)
        report.incomplete_count = len(incomplete)
        report.overdue_count = len(overdue)
        report.completion_percent = completion_pct
        report.total_planned_minutes = total_mins
        report.completed_minutes = completed_mins
        report.summary_text = summary_text
        report.generated_at = now_utc
    else:
        report = WeeklyProgressReport(
            student_id=profile.id,
            schedule_id=schedule.id,
            week_start_date=schedule.week_start_date,
            week_end_date=schedule.week_end_date,
            planned_count=planned_count,
            completed_count=len(completed),
            incomplete_count=len(incomplete),
            overdue_count=len(overdue),
            completion_percent=completion_pct,
            total_planned_minutes=total_mins,
            completed_minutes=completed_mins,
            summary_text=summary_text,
            generated_at=now_utc,
        )
        db.add(report)
    await db.flush()
    return report


async def _create_deduped_alert(
    db: AsyncSession,
    user: User,
    profile: StudentProfile,
    pref: NotificationPreference,
    reminder_type: str,
    notification_type: str,
    dedupe_key: str,
    title: str,
    message: str,
    activity_id: uuid.UUID | None = None,
    action_url: str = "/accountability",
) -> tuple[bool, bool, bool]:
    """Create at most one reminder + notification per dedupe_key.

    Returns (reminder_created, notification_created, email_attempted).
    """
    existing_rem = await db.execute(
        select(LearningReminder.id).where(LearningReminder.dedupe_key == dedupe_key)
    )
    if existing_rem.scalar_one_or_none():
        return False, False, False

    existing_notif = await db.execute(
        select(Notification.id).where(Notification.dedupe_key == dedupe_key)
    )
    if existing_notif.scalar_one_or_none():
        return False, False, False

    now_utc = datetime.now(timezone.utc)
    channels: list[str] = []
    if pref.in_app_enabled:
        channels.append("in_app")
    if pref.email_enabled:
        channels.append("email")
    channel_str = "both" if len(channels) == 2 else (channels[0] if channels else "none")

    reminder = LearningReminder(
        student_id=profile.id,
        activity_id=activity_id,
        reminder_type=reminder_type,
        dedupe_key=dedupe_key,
        scheduled_for=now_utc,
        sent_at=now_utc if channels else None,
        channel=channel_str,
        status="sent" if channels else "skipped",
        payload={"title": title},
    )
    db.add(reminder)
    await db.flush()

    if not channels:
        return True, False, False

    email_status = "not_requested"
    email_attempted = False
    if pref.email_enabled:
        email_attempted = True
        email_status = await send_email_notification(user.email, f"[SkillVista AI] {title}", message)

    if pref.in_app_enabled:
        db.add(
            Notification(
                student_id=profile.id,
                reminder_id=reminder.id,
                notification_type=notification_type,
                title=title,
                message=message,
                dedupe_key=dedupe_key,
                channel=channel_str,
                email_status=email_status,
                is_read=False,
                action_url=action_url,
            )
        )
        return True, True, email_attempted

    return True, False, email_attempted


async def evaluate_reminders_for_student(
    db: AsyncSession,
    user: User,
    profile: StudentProfile,
    schedule: LearningSchedule,
    force_check: bool = False,
) -> ReminderCycleSummary:
    """Evaluate daily reminders, deadline alerts, missed schedule alerts, and weekly summary cleanly."""
    pref = await get_or_create_notification_preferences(db, profile)
    tz = resolve_timezone(pref.timezone or schedule.timezone)
    now_utc = datetime.now(timezone.utc)
    local_now = now_utc.astimezone(tz)
    local_today = local_now.date()

    # Always keep the current week's verified progress report accurate
    report = await generate_weekly_progress_report(db, profile, schedule)

    # Respect quiet hours unless explicitly triggered manually via button
    if not force_check and _in_quiet_hours(local_now, pref):
        await db.commit()
        return ReminderCycleSummary(
            reminders_created=0,
            notifications_created=0,
            emails_attempted=0,
            weekly_report_updated=True,
        )

    if not pref.in_app_enabled and not pref.email_enabled:
        await db.commit()
        return ReminderCycleSummary(
            reminders_created=0,
            notifications_created=0,
            emails_attempted=0,
            weekly_report_updated=True,
        )

    act_res = await db.execute(
        select(LearningActivity).where(LearningActivity.schedule_id == schedule.id)
    )
    activities = list(act_res.scalars().all())
    incomplete = [a for a in activities if a.status != "completed"]

    rem_count = 0
    notif_count = 0
    email_count = 0

    # 1. Daily learning reminder
    if pref.daily_reminder_enabled and incomplete:
        due_today = [a for a in incomplete if a.scheduled_date <= local_today]
        if due_today and (force_check or local_now.strftime("%H:%M") >= pref.daily_reminder_time):
            titles_preview = ", ".join(a.title for a in due_today[:3])
            r_c, n_c, e_c = await _create_deduped_alert(
                db=db,
                user=user,
                profile=profile,
                pref=pref,
                reminder_type="daily_digest",
                notification_type="daily_reminder",
                dedupe_key=f"daily:{profile.id}:{local_today.isoformat()}",
                title=f"Daily Study Focus ({len(due_today)} planned)",
                message=(
                    f"Hi {profile.full_name}, you have {len(due_today)} learning activit"
                    f"{'y' if len(due_today) == 1 else 'ies'} lined up today: {titles_preview}."
                ),
            )
            rem_count += int(r_c)
            notif_count += int(n_c)
            email_count += int(e_c)

    # 2. Upcoming deadline reminders within configured hours
    lead_window = now_utc + timedelta(hours=pref.deadline_reminder_hours)
    for act in incomplete:
        due_utc = _ensure_aware_utc(act.due_at)
        if now_utc <= due_utc <= lead_window:
            hours_left = max(1, int(round((due_utc - now_utc).total_seconds() / 3600)))
            r_c, n_c, e_c = await _create_deduped_alert(
                db=db,
                user=user,
                profile=profile,
                pref=pref,
                reminder_type="deadline_upcoming",
                notification_type="deadline_alert",
                dedupe_key=f"deadline:{act.id}:{due_utc.strftime('%Y%m%d%H')}",
                title=f"Upcoming Deadline: {act.title}",
                message=(
                    f"'{act.title}' is due in ~{hours_left} hour(s) "
                    f"({due_utc.astimezone(tz).strftime('%b %d %H:%M %Z')})."
                ),
                activity_id=act.id,
            )
            rem_count += int(r_c)
            notif_count += int(n_c)
            email_count += int(e_c)

    # 3. Missed / Overdue schedule detector (supportive, non-punitive + suggests AI Recovery Planner)
    overdue = [a for a in incomplete if _ensure_aware_utc(a.due_at) < now_utc]
    if overdue:
        r_c, n_c, e_c = await _create_deduped_alert(
            db=db,
            user=user,
            profile=profile,
            pref=pref,
            reminder_type="missed_schedule",
            notification_type="missed_schedule",
            dedupe_key=f"missed:{schedule.id}:{local_today.isoformat()}",
            title=f"{len(overdue)} Overdue Task(s) Ready to Reschedule",
            message=(
                f"You have {len(overdue)} overdue activity item(s) this week. "
                "Open the AI Recovery Planner to build a realistic revised schedule around your free time."
            ),
        )
        rem_count += int(r_c)
        notif_count += int(n_c)
        email_count += int(e_c)

    # 4. Weekly completion summary (end of week Fri-Sun, or manual force check)
    if pref.weekly_summary_enabled and (force_check or local_now.weekday() >= 4):
        r_c, n_c, e_c = await _create_deduped_alert(
            db=db,
            user=user,
            profile=profile,
            pref=pref,
            reminder_type="weekly_summary",
            notification_type="weekly_summary",
            dedupe_key=f"weekly:{profile.id}:{schedule.week_start_date.isoformat()}",
            title=f"Weekly Summary: {report.completion_percent}% Completed",
            message=report.summary_text,
        )
        rem_count += int(r_c)
        notif_count += int(n_c)
        email_count += int(e_c)

    await db.commit()
    return ReminderCycleSummary(
        reminders_created=rem_count,
        notifications_created=notif_count,
        emails_attempted=email_count,
        weekly_report_updated=True,
    )


async def list_weekly_reports(
    db: AsyncSession, profile: StudentProfile, limit: int = 8
) -> list[WeeklyProgressReportResponse]:
    res = await db.execute(
        select(WeeklyProgressReport)
        .where(WeeklyProgressReport.student_id == profile.id)
        .order_by(desc(WeeklyProgressReport.week_start_date))
        .limit(limit)
    )
    return [WeeklyProgressReportResponse.model_validate(r) for r in res.scalars().all()]
