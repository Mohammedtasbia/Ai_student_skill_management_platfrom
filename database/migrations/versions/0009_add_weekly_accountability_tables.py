"""Add weekly learning accountability, reminders, notifications, reports, preferences, and recovery plans.

Revision ID: 0009_weekly_accountability
Revises: 0008_proctor_telemetry
Create Date: 2026-12-19 12:20:00
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0009_weekly_accountability"
down_revision: Union[str, None] = "0008_proctor_telemetry"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "learning_schedules",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("student_id", sa.Uuid(), sa.ForeignKey("student_profiles.id", ondelete="CASCADE"), nullable=False),
        sa.Column("title", sa.String(length=200), nullable=False),
        sa.Column("week_start_date", sa.Date(), nullable=False),
        sa.Column("week_end_date", sa.Date(), nullable=False),
        sa.Column("timezone", sa.String(length=80), nullable=False, server_default="Asia/Kolkata"),
        sa.Column("weekly_study_hours_target", sa.Float(), nullable=False, server_default="10.0"),
        sa.Column("available_days", sa.JSON(), nullable=False),
        sa.Column("status", sa.String(length=40), nullable=False, server_default="active"),
        sa.Column("schedule_history", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_learning_schedules_student_id", "learning_schedules", ["student_id"])
    op.create_index("ix_learning_schedules_week_start_date", "learning_schedules", ["week_start_date"])
    op.create_index("ix_learning_schedules_student_week", "learning_schedules", ["student_id", "week_start_date"])

    op.create_table(
        "learning_activities",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("schedule_id", sa.Uuid(), sa.ForeignKey("learning_schedules.id", ondelete="CASCADE"), nullable=False),
        sa.Column("student_id", sa.Uuid(), sa.ForeignKey("student_profiles.id", ondelete="CASCADE"), nullable=False),
        sa.Column("roadmap_item_id", sa.Uuid(), sa.ForeignKey("roadmap_items.id", ondelete="SET NULL"), nullable=True),
        sa.Column("goal_id", sa.Uuid(), sa.ForeignKey("learning_goals.id", ondelete="SET NULL"), nullable=True),
        sa.Column("title", sa.String(length=220), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("skill_name", sa.String(length=120), nullable=True),
        sa.Column("activity_type", sa.String(length=40), nullable=False, server_default="study"),
        sa.Column("priority", sa.String(length=20), nullable=False, server_default="medium"),
        sa.Column("estimated_minutes", sa.Integer(), nullable=False, server_default="60"),
        sa.Column("scheduled_date", sa.Date(), nullable=False),
        sa.Column("scheduled_start_time", sa.String(length=16), nullable=False, server_default="18:00"),
        sa.Column("due_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("original_due_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("rescheduled_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("status", sa.String(length=40), nullable=False, server_default="planned"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_learning_activities_schedule_id", "learning_activities", ["schedule_id"])
    op.create_index("ix_learning_activities_student_id", "learning_activities", ["student_id"])
    op.create_index("ix_learning_activities_due_at", "learning_activities", ["due_at"])
    op.create_index("ix_learning_activities_student_due", "learning_activities", ["student_id", "due_at"])

    op.create_table(
        "activity_completions",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("activity_id", sa.Uuid(), sa.ForeignKey("learning_activities.id", ondelete="CASCADE"), nullable=False),
        sa.Column("student_id", sa.Uuid(), sa.ForeignKey("student_profiles.id", ondelete="CASCADE"), nullable=False),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("actual_minutes", sa.Integer(), nullable=False, server_default="60"),
        sa.Column("verification_source", sa.String(length=40), nullable=False, server_default="manual"),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.UniqueConstraint("activity_id", name="uq_activity_completion_activity"),
    )
    op.create_index("ix_activity_completions_activity_id", "activity_completions", ["activity_id"])
    op.create_index("ix_activity_completions_student_id", "activity_completions", ["student_id"])

    op.create_table(
        "learning_reminders",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("student_id", sa.Uuid(), sa.ForeignKey("student_profiles.id", ondelete="CASCADE"), nullable=False),
        sa.Column("activity_id", sa.Uuid(), sa.ForeignKey("learning_activities.id", ondelete="CASCADE"), nullable=True),
        sa.Column("reminder_type", sa.String(length=50), nullable=False),
        sa.Column("dedupe_key", sa.String(length=180), nullable=False),
        sa.Column("scheduled_for", sa.DateTime(timezone=True), nullable=False),
        sa.Column("sent_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("channel", sa.String(length=30), nullable=False, server_default="in_app"),
        sa.Column("status", sa.String(length=30), nullable=False, server_default="sent"),
        sa.Column("payload", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("dedupe_key", name="uq_learning_reminder_dedupe"),
    )
    op.create_index("ix_learning_reminders_student_id", "learning_reminders", ["student_id"])

    op.create_table(
        "notifications",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("student_id", sa.Uuid(), sa.ForeignKey("student_profiles.id", ondelete="CASCADE"), nullable=False),
        sa.Column("reminder_id", sa.Uuid(), sa.ForeignKey("learning_reminders.id", ondelete="SET NULL"), nullable=True),
        sa.Column("notification_type", sa.String(length=50), nullable=False),
        sa.Column("title", sa.String(length=200), nullable=False),
        sa.Column("message", sa.Text(), nullable=False),
        sa.Column("dedupe_key", sa.String(length=180), nullable=False),
        sa.Column("channel", sa.String(length=30), nullable=False, server_default="in_app"),
        sa.Column("email_status", sa.String(length=40), nullable=False, server_default="not_requested"),
        sa.Column("is_read", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("action_url", sa.String(length=255), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("read_at", sa.DateTime(timezone=True), nullable=True),
        sa.UniqueConstraint("dedupe_key", name="uq_notification_dedupe"),
    )
    op.create_index("ix_notifications_student_id", "notifications", ["student_id"])
    op.create_index("ix_notifications_student_unread", "notifications", ["student_id", "is_read"])

    op.create_table(
        "weekly_progress_reports",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("student_id", sa.Uuid(), sa.ForeignKey("student_profiles.id", ondelete="CASCADE"), nullable=False),
        sa.Column("schedule_id", sa.Uuid(), sa.ForeignKey("learning_schedules.id", ondelete="SET NULL"), nullable=True),
        sa.Column("week_start_date", sa.Date(), nullable=False),
        sa.Column("week_end_date", sa.Date(), nullable=False),
        sa.Column("planned_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("completed_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("incomplete_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("overdue_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("completion_percent", sa.Float(), nullable=False, server_default="0.0"),
        sa.Column("total_planned_minutes", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("completed_minutes", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("summary_text", sa.Text(), nullable=False),
        sa.Column("generated_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("student_id", "week_start_date", name="uq_weekly_report_student_week"),
    )
    op.create_index("ix_weekly_progress_reports_student_id", "weekly_progress_reports", ["student_id"])

    op.create_table(
        "notification_preferences",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("student_id", sa.Uuid(), sa.ForeignKey("student_profiles.id", ondelete="CASCADE"), nullable=False),
        sa.Column("in_app_enabled", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("email_enabled", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("daily_reminder_enabled", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("daily_reminder_time", sa.String(length=10), nullable=False, server_default="09:00"),
        sa.Column("deadline_reminder_hours", sa.Integer(), nullable=False, server_default="24"),
        sa.Column("weekly_summary_enabled", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("timezone", sa.String(length=80), nullable=False, server_default="Asia/Kolkata"),
        sa.Column("quiet_hours_start", sa.String(length=10), nullable=True),
        sa.Column("quiet_hours_end", sa.String(length=10), nullable=True),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("student_id", name="uq_notification_pref_student"),
    )
    op.create_index("ix_notification_preferences_student_id", "notification_preferences", ["student_id"])

    op.create_table(
        "recovery_plans",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("student_id", sa.Uuid(), sa.ForeignKey("student_profiles.id", ondelete="CASCADE"), nullable=False),
        sa.Column("schedule_id", sa.Uuid(), sa.ForeignKey("learning_schedules.id", ondelete="CASCADE"), nullable=False),
        sa.Column("available_hours", sa.Float(), nullable=False, server_default="6.0"),
        sa.Column("preferred_days", sa.JSON(), nullable=False),
        sa.Column("analysis_summary", sa.Text(), nullable=False),
        sa.Column("coaching_note", sa.Text(), nullable=False),
        sa.Column("proposed_slots", sa.JSON(), nullable=False),
        sa.Column("warnings", sa.JSON(), nullable=False),
        sa.Column("status", sa.String(length=40), nullable=False, server_default="pending_approval"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("responded_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.create_index("ix_recovery_plans_student_id", "recovery_plans", ["student_id"])
    op.create_index("ix_recovery_plans_schedule_id", "recovery_plans", ["schedule_id"])


def downgrade() -> None:
    op.drop_table("recovery_plans")
    op.drop_table("notification_preferences")
    op.drop_table("weekly_progress_reports")
    op.drop_table("notifications")
    op.drop_table("learning_reminders")
    op.drop_table("activity_completions")
    op.drop_table("learning_activities")
    op.drop_table("learning_schedules")
