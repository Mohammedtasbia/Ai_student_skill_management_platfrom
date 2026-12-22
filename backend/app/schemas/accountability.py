"""Pydantic schemas for Weekly Learning Accountability, Reminders, Reports, and AI Recovery Plans."""

import uuid
from datetime import date, datetime
from typing import Any, Dict, List, Literal, Optional

from pydantic import BaseModel, Field


class ScheduleCreateRequest(BaseModel):
    title: Optional[str] = Field(default=None, min_length=3, max_length=200)
    week_start_date: Optional[date] = None
    timezone: str = Field(default="Asia/Kolkata", max_length=80)
    weekly_study_hours_target: float = Field(default=10.0, ge=1.0, le=80.0)
    available_days: List[str] = Field(
        default_factory=lambda: ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat"]
    )


class ActivityCreateRequest(BaseModel):
    schedule_id: Optional[uuid.UUID] = None
    title: str = Field(min_length=2, max_length=220)
    description: Optional[str] = Field(default=None, max_length=1000)
    skill_name: Optional[str] = Field(default=None, max_length=120)
    activity_type: Literal["study", "practice", "assessment", "project", "review"] = "study"
    priority: Literal["high", "medium", "low"] = "medium"
    estimated_minutes: int = Field(default=60, ge=10, le=480)
    scheduled_date: date
    scheduled_start_time: str = Field(default="18:00", max_length=16)
    due_at: Optional[datetime] = None


class ActivityUpdateRequest(BaseModel):
    title: Optional[str] = Field(default=None, min_length=2, max_length=220)
    description: Optional[str] = Field(default=None, max_length=1000)
    skill_name: Optional[str] = Field(default=None, max_length=120)
    priority: Optional[Literal["high", "medium", "low"]] = None
    estimated_minutes: Optional[int] = Field(default=None, ge=10, le=480)
    scheduled_date: Optional[date] = None
    scheduled_start_time: Optional[str] = Field(default=None, max_length=16)
    due_at: Optional[datetime] = None
    reason: Optional[str] = Field(default=None, max_length=240)


class ActivityCompleteRequest(BaseModel):
    actual_minutes: Optional[int] = Field(default=None, ge=5, le=600)
    notes: Optional[str] = Field(default=None, max_length=500)


class ActivityCompletionResponse(BaseModel):
    id: uuid.UUID
    completed_at: datetime
    actual_minutes: int
    verification_source: str
    notes: Optional[str] = None

    model_config = {"from_attributes": True}


class LearningActivityResponse(BaseModel):
    id: uuid.UUID
    schedule_id: uuid.UUID
    title: str
    description: Optional[str]
    skill_name: Optional[str]
    activity_type: str
    priority: str
    estimated_minutes: int
    scheduled_date: date
    scheduled_start_time: str
    due_at: datetime
    original_due_at: Optional[datetime] = None
    rescheduled_count: int = 0
    status: str
    is_overdue: bool = False
    is_upcoming_deadline: bool = False
    completion: Optional[ActivityCompletionResponse] = None


class ScheduleHistoryEntry(BaseModel):
    timestamp: str
    action: str
    summary: str


class LearningScheduleResponse(BaseModel):
    id: uuid.UUID
    title: str
    week_start_date: date
    week_end_date: date
    timezone: str
    weekly_study_hours_target: float
    available_days: List[str]
    status: str
    schedule_history: List[Dict[str, Any]] = Field(default_factory=list)


class NotificationPreferenceUpdate(BaseModel):
    in_app_enabled: Optional[bool] = None
    email_enabled: Optional[bool] = None
    daily_reminder_enabled: Optional[bool] = None
    daily_reminder_time: Optional[str] = Field(default=None, max_length=10)
    deadline_reminder_hours: Optional[int] = Field(default=None, ge=1, le=168)
    weekly_summary_enabled: Optional[bool] = None
    timezone: Optional[str] = Field(default=None, max_length=80)
    quiet_hours_start: Optional[str] = Field(default=None, max_length=10)
    quiet_hours_end: Optional[str] = Field(default=None, max_length=10)


class NotificationPreferenceResponse(BaseModel):
    in_app_enabled: bool
    email_enabled: bool
    daily_reminder_enabled: bool
    daily_reminder_time: str
    deadline_reminder_hours: int
    weekly_summary_enabled: bool
    timezone: str
    quiet_hours_start: Optional[str] = None
    quiet_hours_end: Optional[str] = None
    updated_at: datetime

    model_config = {"from_attributes": True}


class NotificationResponse(BaseModel):
    id: uuid.UUID
    notification_type: str
    title: str
    message: str
    channel: str
    email_status: str
    is_read: bool
    action_url: Optional[str] = None
    created_at: datetime
    read_at: Optional[datetime] = None

    model_config = {"from_attributes": True}


class WeeklyProgressReportResponse(BaseModel):
    id: uuid.UUID
    week_start_date: date
    week_end_date: date
    planned_count: int
    completed_count: int
    incomplete_count: int
    overdue_count: int
    completion_percent: float
    total_planned_minutes: int
    completed_minutes: int
    summary_text: str
    generated_at: datetime

    model_config = {"from_attributes": True}


class RecoveryGenerateRequest(BaseModel):
    available_hours: float = Field(default=6.0, ge=0.5, le=80.0)
    preferred_days: List[str] = Field(
        default_factory=lambda: ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat"]
    )
    student_note: Optional[str] = Field(default=None, max_length=500)


class RecoverySlotEdit(BaseModel):
    activity_id: str
    scheduled_date: date
    scheduled_start_time: str = Field(default="18:00", max_length=16)


class RecoveryRespondRequest(BaseModel):
    action: Literal["accept", "edit", "reject"]
    edited_slots: List[RecoverySlotEdit] = Field(default_factory=list)


class RecoveryPlanResponse(BaseModel):
    id: uuid.UUID
    schedule_id: uuid.UUID
    available_hours: float
    preferred_days: List[str]
    analysis_summary: str
    coaching_note: str
    proposed_slots: List[Dict[str, Any]]
    warnings: List[str]
    status: str
    created_at: datetime
    responded_at: Optional[datetime] = None

    model_config = {"from_attributes": True}


class ReminderCycleSummary(BaseModel):
    reminders_created: int
    notifications_created: int
    emails_attempted: int
    weekly_report_updated: bool


class AccountabilityDashboardResponse(BaseModel):
    schedule: LearningScheduleResponse
    weekly_completion_percent: float
    planned_count: int
    completed_count: int
    incomplete_count: int
    overdue_count: int
    upcoming_deadline_count: int
    completed_minutes: int
    total_planned_minutes: int
    completed_activities: List[LearningActivityResponse]
    incomplete_activities: List[LearningActivityResponse]
    overdue_activities: List[LearningActivityResponse]
    upcoming_deadlines: List[LearningActivityResponse]
    all_activities: List[LearningActivityResponse]
    unread_notification_count: int
    notifications: List[NotificationResponse]
    preferences: NotificationPreferenceResponse
    latest_weekly_report: Optional[WeeklyProgressReportResponse] = None
    weekly_reports_history: List[WeeklyProgressReportResponse] = Field(default_factory=list)
    active_recovery_plan: Optional[RecoveryPlanResponse] = None
