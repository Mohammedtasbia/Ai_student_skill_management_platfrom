"""SQLAlchemy ORM models for Weekly Learning Accountability, Reminders, Notifications, and AI Recovery Plans."""

import uuid
from datetime import date, datetime, timezone
from typing import Any, Dict, List, Optional

from app.core.database import Base
from sqlalchemy import (
    JSON,
    Boolean,
    Date,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
    Uuid,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship


class LearningSchedule(Base):
    __tablename__ = "learning_schedules"
    __table_args__ = (
        Index("ix_learning_schedules_student_week", "student_id", "week_start_date"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    student_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("student_profiles.id", ondelete="CASCADE"), nullable=False, index=True
    )
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    week_start_date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    week_end_date: Mapped[date] = mapped_column(Date, nullable=False)
    timezone: Mapped[str] = mapped_column(String(80), default="Asia/Kolkata", nullable=False)
    weekly_study_hours_target: Mapped[float] = mapped_column(Float, default=10.0, nullable=False)
    available_days: Mapped[List[str]] = mapped_column(
        JSON, default=lambda: ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat"], nullable=False
    )
    status: Mapped[str] = mapped_column(String(40), default="active", nullable=False)
    schedule_history: Mapped[List[Dict[str, Any]]] = mapped_column(
        JSON, default=list, nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    student = relationship("StudentProfile", back_populates="learning_schedules")
    activities = relationship(
        "LearningActivity",
        back_populates="schedule",
        cascade="all, delete-orphan",
        order_by="LearningActivity.due_at",
    )


class LearningActivity(Base):
    __tablename__ = "learning_activities"
    __table_args__ = (
        Index("ix_learning_activities_student_due", "student_id", "due_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    schedule_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("learning_schedules.id", ondelete="CASCADE"), nullable=False, index=True
    )
    student_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("student_profiles.id", ondelete="CASCADE"), nullable=False, index=True
    )
    roadmap_item_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid, ForeignKey("roadmap_items.id", ondelete="SET NULL"), nullable=True
    )
    goal_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid, ForeignKey("learning_goals.id", ondelete="SET NULL"), nullable=True
    )
    title: Mapped[str] = mapped_column(String(220), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    skill_name: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)
    activity_type: Mapped[str] = mapped_column(String(40), default="study", nullable=False)
    priority: Mapped[str] = mapped_column(String(20), default="medium", nullable=False)
    estimated_minutes: Mapped[int] = mapped_column(Integer, default=60, nullable=False)
    scheduled_date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    scheduled_start_time: Mapped[str] = mapped_column(String(16), default="18:00", nullable=False)
    due_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, index=True)
    original_due_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    rescheduled_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    status: Mapped[str] = mapped_column(String(40), default="planned", nullable=False, index=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    schedule = relationship("LearningSchedule", back_populates="activities")
    student = relationship("StudentProfile", back_populates="learning_activities")
    completion = relationship(
        "ActivityCompletion",
        back_populates="activity",
        uselist=False,
        cascade="all, delete-orphan",
    )


class ActivityCompletion(Base):
    __tablename__ = "activity_completions"
    __table_args__ = (
        UniqueConstraint("activity_id", name="uq_activity_completion_activity"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    activity_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("learning_activities.id", ondelete="CASCADE"), nullable=False, index=True
    )
    student_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("student_profiles.id", ondelete="CASCADE"), nullable=False, index=True
    )
    completed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False
    )
    actual_minutes: Mapped[int] = mapped_column(Integer, default=60, nullable=False)
    verification_source: Mapped[str] = mapped_column(String(40), default="manual", nullable=False)
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    activity = relationship("LearningActivity", back_populates="completion")


class LearningReminder(Base):
    __tablename__ = "learning_reminders"
    __table_args__ = (
        UniqueConstraint("dedupe_key", name="uq_learning_reminder_dedupe"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    student_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("student_profiles.id", ondelete="CASCADE"), nullable=False, index=True
    )
    activity_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid, ForeignKey("learning_activities.id", ondelete="CASCADE"), nullable=True, index=True
    )
    reminder_type: Mapped[str] = mapped_column(String(50), nullable=False, index=True)
    dedupe_key: Mapped[str] = mapped_column(String(180), nullable=False)
    scheduled_for: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    sent_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    channel: Mapped[str] = mapped_column(String(30), default="in_app", nullable=False)
    status: Mapped[str] = mapped_column(String(30), default="sent", nullable=False)
    payload: Mapped[Dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False
    )


class Notification(Base):
    __tablename__ = "notifications"
    __table_args__ = (
        UniqueConstraint("dedupe_key", name="uq_notification_dedupe"),
        Index("ix_notifications_student_unread", "student_id", "is_read"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    student_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("student_profiles.id", ondelete="CASCADE"), nullable=False, index=True
    )
    reminder_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid, ForeignKey("learning_reminders.id", ondelete="SET NULL"), nullable=True
    )
    notification_type: Mapped[str] = mapped_column(String(50), nullable=False)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    message: Mapped[str] = mapped_column(Text, nullable=False)
    dedupe_key: Mapped[str] = mapped_column(String(180), nullable=False)
    channel: Mapped[str] = mapped_column(String(30), default="in_app", nullable=False)
    email_status: Mapped[str] = mapped_column(String(40), default="not_requested", nullable=False)
    is_read: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    action_url: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False, index=True
    )
    read_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)

    student = relationship("StudentProfile", back_populates="notifications")


class WeeklyProgressReport(Base):
    __tablename__ = "weekly_progress_reports"
    __table_args__ = (
        UniqueConstraint("student_id", "week_start_date", name="uq_weekly_report_student_week"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    student_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("student_profiles.id", ondelete="CASCADE"), nullable=False, index=True
    )
    schedule_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid, ForeignKey("learning_schedules.id", ondelete="SET NULL"), nullable=True
    )
    week_start_date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    week_end_date: Mapped[date] = mapped_column(Date, nullable=False)
    planned_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    completed_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    incomplete_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    overdue_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    completion_percent: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    total_planned_minutes: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    completed_minutes: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    summary_text: Mapped[str] = mapped_column(Text, nullable=False)
    generated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False
    )

    student = relationship("StudentProfile", back_populates="weekly_reports")


class NotificationPreference(Base):
    __tablename__ = "notification_preferences"
    __table_args__ = (
        UniqueConstraint("student_id", name="uq_notification_pref_student"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    student_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("student_profiles.id", ondelete="CASCADE"), nullable=False, index=True
    )
    in_app_enabled: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    email_enabled: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    daily_reminder_enabled: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    daily_reminder_time: Mapped[str] = mapped_column(String(10), default="09:00", nullable=False)
    deadline_reminder_hours: Mapped[int] = mapped_column(Integer, default=24, nullable=False)
    weekly_summary_enabled: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    timezone: Mapped[str] = mapped_column(String(80), default="Asia/Kolkata", nullable=False)
    quiet_hours_start: Mapped[Optional[str]] = mapped_column(String(10), nullable=True)
    quiet_hours_end: Mapped[Optional[str]] = mapped_column(String(10), nullable=True)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    student = relationship("StudentProfile", back_populates="notification_preference")


class RecoveryPlan(Base):
    """Stores LangGraph AI recovery proposals requiring explicit student approval before applying."""

    __tablename__ = "recovery_plans"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    student_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("student_profiles.id", ondelete="CASCADE"), nullable=False, index=True
    )
    schedule_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("learning_schedules.id", ondelete="CASCADE"), nullable=False, index=True
    )
    available_hours: Mapped[float] = mapped_column(Float, default=6.0, nullable=False)
    preferred_days: Mapped[List[str]] = mapped_column(JSON, default=list, nullable=False)
    analysis_summary: Mapped[str] = mapped_column(Text, nullable=False)
    coaching_note: Mapped[str] = mapped_column(Text, nullable=False)
    proposed_slots: Mapped[List[Dict[str, Any]]] = mapped_column(JSON, default=list, nullable=False)
    warnings: Mapped[List[str]] = mapped_column(JSON, default=list, nullable=False)
    status: Mapped[str] = mapped_column(String(40), default="pending_approval", nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False
    )
    responded_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)

    student = relationship("StudentProfile", back_populates="recovery_plans")
