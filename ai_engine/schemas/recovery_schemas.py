"""Pydantic input/output contracts for the LangGraph AI Recovery Planner."""

from typing import List, Optional

from pydantic import BaseModel, Field


class RecoveryActivityInput(BaseModel):
    activity_id: str
    title: str
    skill_name: Optional[str] = None
    activity_type: str = "study"
    priority: str = "medium"
    estimated_minutes: int = Field(default=60, ge=10, le=480)
    due_at_iso: str
    is_overdue: bool = False


class RecoveryPlannerInput(BaseModel):
    student_name: str
    timezone: str = "Asia/Kolkata"
    week_start_date: str
    week_end_date: str
    available_hours: float = Field(default=6.0, ge=0.5, le=80.0)
    preferred_days: List[str] = Field(
        default_factory=lambda: ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat"]
    )
    student_note: Optional[str] = None
    completed_count: int = 0
    total_count: int = 0
    incomplete_activities: List[RecoveryActivityInput] = Field(default_factory=list)


class RecoverySlotOutput(BaseModel):
    activity_id: str
    title: str
    priority: str = "medium"
    scheduled_date: str  # YYYY-MM-DD
    scheduled_start_time: str = "18:00"
    estimated_minutes: int = Field(default=60, ge=10, le=480)
    rationale: str


class RecoveryPlanOutput(BaseModel):
    analysis_summary: str
    coaching_note: str
    total_recovery_minutes: int = 0
    prioritized_slots: List[RecoverySlotOutput] = Field(default_factory=list)
