"""FastAPI router for AI Weekly Learning Accountability, Reminders, Reports, and Recovery Planner."""

import uuid

from app.core.database import get_db
from app.core.dependencies import get_current_student_profile, require_student
from app.models import StudentProfile, User
from app.schemas.accountability import (
    AccountabilityDashboardResponse,
    ActivityCompleteRequest,
    ActivityCreateRequest,
    ActivityUpdateRequest,
    LearningActivityResponse,
    LearningScheduleResponse,
    NotificationPreferenceResponse,
    NotificationPreferenceUpdate,
    NotificationResponse,
    RecoveryGenerateRequest,
    RecoveryPlanResponse,
    RecoveryRespondRequest,
    ReminderCycleSummary,
    ScheduleCreateRequest,
    WeeklyProgressReportResponse,
)
from app.services.accountability_service import (
    add_learning_activity,
    build_accountability_dashboard,
    complete_learning_activity,
    create_or_update_weekly_schedule,
    delete_learning_activity,
    generate_ai_recovery_plan,
    get_or_create_active_schedule,
    respond_to_recovery_plan,
    sync_roadmap_and_goals_into_schedule,
    update_or_reschedule_activity,
)
from app.services.reminder_service import (
    evaluate_reminders_for_student,
    get_or_create_notification_preferences,
    list_student_notifications,
    list_weekly_reports,
    mark_all_notifications_read,
    mark_notification_read,
    update_notification_preferences,
)
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

router = APIRouter(prefix="/accountability", tags=["Weekly Accountability & Reminders"])


@router.get("/dashboard", response_model=AccountabilityDashboardResponse)
async def get_accountability_dashboard(
    profile: StudentProfile = Depends(get_current_student_profile),
    db: AsyncSession = Depends(get_db),
) -> AccountabilityDashboardResponse:
    return await build_accountability_dashboard(db, profile)


@router.post("/schedules", response_model=LearningScheduleResponse)
async def save_weekly_schedule(
    payload: ScheduleCreateRequest,
    user: User = Depends(require_student),
    profile: StudentProfile = Depends(get_current_student_profile),
    db: AsyncSession = Depends(get_db),
) -> LearningScheduleResponse:
    return await create_or_update_weekly_schedule(db, user, profile, payload)


@router.post("/schedules/sync-from-roadmap")
async def sync_schedule_from_roadmap_and_goals(
    user: User = Depends(require_student),
    profile: StudentProfile = Depends(get_current_student_profile),
    db: AsyncSession = Depends(get_db),
) -> dict:
    added = await sync_roadmap_and_goals_into_schedule(db, user, profile)
    return {"added_activities": added}


@router.post("/activities", response_model=LearningActivityResponse, status_code=201)
async def create_activity(
    payload: ActivityCreateRequest,
    user: User = Depends(require_student),
    profile: StudentProfile = Depends(get_current_student_profile),
    db: AsyncSession = Depends(get_db),
) -> LearningActivityResponse:
    return await add_learning_activity(db, user, profile, payload)


@router.patch("/activities/{activity_id}", response_model=LearningActivityResponse)
async def edit_or_reschedule_activity(
    activity_id: uuid.UUID,
    payload: ActivityUpdateRequest,
    user: User = Depends(require_student),
    profile: StudentProfile = Depends(get_current_student_profile),
    db: AsyncSession = Depends(get_db),
) -> LearningActivityResponse:
    return await update_or_reschedule_activity(db, user, profile, activity_id, payload)


@router.post("/activities/{activity_id}/complete", response_model=LearningActivityResponse)
async def complete_activity(
    activity_id: uuid.UUID,
    payload: ActivityCompleteRequest,
    user: User = Depends(require_student),
    profile: StudentProfile = Depends(get_current_student_profile),
    db: AsyncSession = Depends(get_db),
) -> LearningActivityResponse:
    return await complete_learning_activity(db, user, profile, activity_id, payload)


@router.delete("/activities/{activity_id}", status_code=204)
async def remove_activity(
    activity_id: uuid.UUID,
    user: User = Depends(require_student),
    profile: StudentProfile = Depends(get_current_student_profile),
    db: AsyncSession = Depends(get_db),
) -> None:
    await delete_learning_activity(db, user, profile, activity_id)


@router.get("/notifications", response_model=list[NotificationResponse])
async def get_notifications(
    profile: StudentProfile = Depends(get_current_student_profile),
    db: AsyncSession = Depends(get_db),
) -> list[NotificationResponse]:
    return await list_student_notifications(db, profile)


@router.patch("/notifications/{notification_id}/read", response_model=NotificationResponse)
async def read_notification(
    notification_id: uuid.UUID,
    profile: StudentProfile = Depends(get_current_student_profile),
    db: AsyncSession = Depends(get_db),
) -> NotificationResponse:
    return await mark_notification_read(db, profile, notification_id)


@router.post("/notifications/read-all")
async def read_all_notifications(
    profile: StudentProfile = Depends(get_current_student_profile),
    db: AsyncSession = Depends(get_db),
) -> dict:
    updated = await mark_all_notifications_read(db, profile)
    return {"marked_read": updated}


@router.get("/preferences", response_model=NotificationPreferenceResponse)
async def get_preferences(
    profile: StudentProfile = Depends(get_current_student_profile),
    db: AsyncSession = Depends(get_db),
) -> NotificationPreferenceResponse:
    pref = await get_or_create_notification_preferences(db, profile)
    return NotificationPreferenceResponse.model_validate(pref)


@router.put("/preferences", response_model=NotificationPreferenceResponse)
async def save_preferences(
    payload: NotificationPreferenceUpdate,
    profile: StudentProfile = Depends(get_current_student_profile),
    db: AsyncSession = Depends(get_db),
) -> NotificationPreferenceResponse:
    return await update_notification_preferences(db, profile, payload)


@router.post("/reminders/run", response_model=ReminderCycleSummary)
async def trigger_reminder_evaluation(
    user: User = Depends(require_student),
    profile: StudentProfile = Depends(get_current_student_profile),
    db: AsyncSession = Depends(get_db),
) -> ReminderCycleSummary:
    schedule = await get_or_create_active_schedule(db, profile)
    return await evaluate_reminders_for_student(
        db=db,
        user=user,
        profile=profile,
        schedule=schedule,
        force_check=True,
    )


@router.get("/reports", response_model=list[WeeklyProgressReportResponse])
async def get_weekly_reports(
    profile: StudentProfile = Depends(get_current_student_profile),
    db: AsyncSession = Depends(get_db),
) -> list[WeeklyProgressReportResponse]:
    return await list_weekly_reports(db, profile)


@router.post("/recovery/generate", response_model=RecoveryPlanResponse, status_code=201)
async def create_recovery_plan(
    payload: RecoveryGenerateRequest,
    user: User = Depends(require_student),
    profile: StudentProfile = Depends(get_current_student_profile),
    db: AsyncSession = Depends(get_db),
) -> RecoveryPlanResponse:
    return await generate_ai_recovery_plan(db, user, profile, payload)


@router.post("/recovery/{plan_id}/respond", response_model=RecoveryPlanResponse)
async def respond_recovery_plan(
    plan_id: uuid.UUID,
    payload: RecoveryRespondRequest,
    user: User = Depends(require_student),
    profile: StudentProfile = Depends(get_current_student_profile),
    db: AsyncSession = Depends(get_db),
) -> RecoveryPlanResponse:
    return await respond_to_recovery_plan(db, user, profile, plan_id, payload)
