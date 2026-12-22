"""APScheduler AsyncIOScheduler service for periodic accountability reminders and weekly reports."""

import logging

from app.core.config import get_settings
from app.core.database import AsyncSessionLocal
from app.models import StudentProfile, User
from app.services.accountability_service import get_or_create_active_schedule
from app.services.reminder_service import evaluate_reminders_for_student
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from sqlalchemy import select
from sqlalchemy.orm import selectinload

logger = logging.getLogger(__name__)
_scheduler: AsyncIOScheduler | None = None


async def run_scheduled_accountability_tick() -> int:
    """Iterate active student accounts and evaluate reminders + weekly reports safely."""
    processed = 0
    async with AsyncSessionLocal() as db:
        res = await db.execute(
            select(StudentProfile)
            .options(selectinload(StudentProfile.user))
            .join(User, User.id == StudentProfile.user_id)
            .where(User.is_active.is_(True), User.role == "student")
        )
        profiles = list(res.scalars().all())
        for profile in profiles:
            if not profile.user:
                continue
            try:
                schedule = await get_or_create_active_schedule(db, profile)
                await evaluate_reminders_for_student(
                    db=db,
                    user=profile.user,
                    profile=profile,
                    schedule=schedule,
                    force_check=False,
                )
                processed += 1
            except Exception as exc:  # noqa: BLE001
                logger.warning("Accountability tick error for student %s: %s", profile.id, exc)
    return processed


def start_accountability_scheduler() -> None:
    global _scheduler  # noqa: PLW0603
    settings = get_settings()
    if not settings.ENABLE_BACKGROUND_SCHEDULER:
        return
    if _scheduler and _scheduler.running:
        return

    _scheduler = AsyncIOScheduler()
    _scheduler.add_job(
        run_scheduled_accountability_tick,
        trigger="interval",
        minutes=max(1, settings.REMINDER_CHECK_INTERVAL_MINUTES),
        id="weekly_accountability_reminder_job",
        replace_existing=True,
    )
    _scheduler.start()
    logger.info(
        "APScheduler accountability reminder job started (interval=%sm).",
        settings.REMINDER_CHECK_INTERVAL_MINUTES,
    )


def stop_accountability_scheduler() -> None:
    global _scheduler  # noqa: PLW0603
    if _scheduler and _scheduler.running:
        _scheduler.shutdown(wait=False)
    _scheduler = None
