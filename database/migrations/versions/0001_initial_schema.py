"""Initial schema for SkillVista AI with pgvector support.

Revision ID: 0001_initial_schema
Revises:
Create Date: 2026-12-16 20:30:00
"""

from typing import Sequence, Union

import pgvector.sqlalchemy
import sqlalchemy as sa
from alembic import op

revision: str = "0001_initial_schema"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute("CREATE EXTENSION IF NOT EXISTS vector")

    user_role_enum = sa.Enum("student", "admin", name="user_role_enum")
    resource_type_enum = sa.Enum(
        "course", "project", "certification", "article", name="resource_type_enum"
    )
    roadmap_status_enum = sa.Enum(
        "pending", "in_progress", "completed", name="roadmap_item_status_enum"
    )

    op.create_table(
        "users",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("email", sa.String(255), nullable=False, unique=True),
        sa.Column("password_hash", sa.String(512), nullable=False),
        sa.Column("role", user_role_enum, nullable=False, server_default="student"),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("is_demo", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_users_email", "users", ["email"], unique=True)

    op.create_table(
        "skills",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("name", sa.String(120), nullable=False, unique=True),
        sa.Column("category", sa.String(100), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("embedding", pgvector.sqlalchemy.Vector(384), nullable=True),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_skills_name", "skills", ["name"], unique=True)
    op.create_index("ix_skills_category", "skills", ["category"])

    op.create_table(
        "careers",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("title", sa.String(160), nullable=False, unique=True),
        sa.Column("domain", sa.String(120), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("salary_range", sa.String(120), nullable=True),
        sa.Column("growth_outlook", sa.String(120), nullable=True),
        sa.Column("embedding", pgvector.sqlalchemy.Vector(384), nullable=True),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_careers_title", "careers", ["title"], unique=True)

    op.create_table(
        "learning_resources",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("title", sa.String(220), nullable=False),
        sa.Column("resource_type", resource_type_enum, nullable=False, server_default="course"),
        sa.Column("provider", sa.String(120), nullable=False),
        sa.Column("url", sa.String(500), nullable=False),
        sa.Column("difficulty", sa.String(50), nullable=False, server_default="intermediate"),
        sa.Column("duration_hours", sa.Integer(), nullable=False, server_default="10"),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("embedding", pgvector.sqlalchemy.Vector(384), nullable=True),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )

    op.create_table(
        "student_profiles",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("user_id", sa.Uuid(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, unique=True),
        sa.Column("full_name", sa.String(200), nullable=False),
        sa.Column("university", sa.String(255), nullable=True),
        sa.Column("degree", sa.String(150), nullable=True),
        sa.Column("major", sa.String(150), nullable=True),
        sa.Column("graduation_year", sa.Integer(), nullable=True),
        sa.Column("cgpa", sa.Float(), nullable=True),
        sa.Column("interests", sa.JSON(), nullable=False),
        sa.Column("career_goal", sa.String(255), nullable=True),
        sa.Column("bio", sa.Text(), nullable=True),
        sa.Column("avatar_url", sa.String(500), nullable=True),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )

    op.create_table(
        "academic_records",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("student_id", sa.Uuid(), sa.ForeignKey("student_profiles.id", ondelete="CASCADE"), nullable=False),
        sa.Column("course_code", sa.String(50), nullable=False),
        sa.Column("course_name", sa.String(200), nullable=False),
        sa.Column("semester", sa.String(50), nullable=False),
        sa.Column("grade", sa.String(10), nullable=False),
        sa.Column("credits", sa.Float(), nullable=False, server_default="3.0"),
        sa.Column("score_percent", sa.Float(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_academic_records_student_id", "academic_records", ["student_id"])

    op.create_table(
        "student_skills",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("student_id", sa.Uuid(), sa.ForeignKey("student_profiles.id", ondelete="CASCADE"), nullable=False),
        sa.Column("skill_id", sa.Uuid(), sa.ForeignKey("skills.id", ondelete="CASCADE"), nullable=False),
        sa.Column("self_rating", sa.Float(), nullable=True),
        sa.Column("assessed_score", sa.Float(), nullable=True),
        sa.Column("combined_score", sa.Float(), nullable=False, server_default="0.0"),
        sa.Column("source", sa.String(50), nullable=False, server_default="self"),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("student_id", "skill_id", name="uq_student_skill"),
    )

    op.create_table(
        "assessments",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("skill_id", sa.Uuid(), sa.ForeignKey("skills.id", ondelete="CASCADE"), nullable=False),
        sa.Column("title", sa.String(200), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("difficulty", sa.String(50), nullable=False, server_default="intermediate"),
        sa.Column("duration_minutes", sa.Integer(), nullable=False, server_default="20"),
        sa.Column("passing_score", sa.Float(), nullable=False, server_default="60.0"),
        sa.Column("is_published", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )

    op.create_table(
        "assessment_questions",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("assessment_id", sa.Uuid(), sa.ForeignKey("assessments.id", ondelete="CASCADE"), nullable=False),
        sa.Column("question_text", sa.Text(), nullable=False),
        sa.Column("question_type", sa.String(50), nullable=False, server_default="mcq"),
        sa.Column("options", sa.JSON(), nullable=False),
        sa.Column("correct_answer", sa.String(500), nullable=False),
        sa.Column("explanation", sa.Text(), nullable=True),
        sa.Column("weight", sa.Float(), nullable=False, server_default="1.0"),
    )

    op.create_table(
        "assessment_attempts",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("student_id", sa.Uuid(), sa.ForeignKey("student_profiles.id", ondelete="CASCADE"), nullable=False),
        sa.Column("assessment_id", sa.Uuid(), sa.ForeignKey("assessments.id", ondelete="CASCADE"), nullable=False),
        sa.Column("score_percent", sa.Float(), nullable=False),
        sa.Column("passed", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("answers_snapshot", sa.JSON(), nullable=False),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("status", sa.String(50), nullable=False, server_default="completed"),
    )

    op.create_table(
        "career_skill_requirements",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("career_id", sa.Uuid(), sa.ForeignKey("careers.id", ondelete="CASCADE"), nullable=False),
        sa.Column("skill_id", sa.Uuid(), sa.ForeignKey("skills.id", ondelete="CASCADE"), nullable=False),
        sa.Column("required_score", sa.Float(), nullable=False),
        sa.Column("importance_weight", sa.Float(), nullable=False, server_default="1.0"),
        sa.UniqueConstraint("career_id", "skill_id", name="uq_career_skill"),
    )

    op.create_table(
        "resource_skills",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("resource_id", sa.Uuid(), sa.ForeignKey("learning_resources.id", ondelete="CASCADE"), nullable=False),
        sa.Column("skill_id", sa.Uuid(), sa.ForeignKey("skills.id", ondelete="CASCADE"), nullable=False),
        sa.Column("target_gain", sa.Float(), nullable=False, server_default="15.0"),
        sa.UniqueConstraint("resource_id", "skill_id", name="uq_resource_skill"),
    )

    op.create_table(
        "ai_analysis_runs",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("student_id", sa.Uuid(), sa.ForeignKey("student_profiles.id", ondelete="CASCADE"), nullable=False),
        sa.Column("target_career_id", sa.Uuid(), sa.ForeignKey("careers.id", ondelete="SET NULL"), nullable=True),
        sa.Column("input_snapshot", sa.JSON(), nullable=False),
        sa.Column("skill_analysis_output", sa.JSON(), nullable=True),
        sa.Column("career_rec_output", sa.JSON(), nullable=True),
        sa.Column("gap_analysis_output", sa.JSON(), nullable=True),
        sa.Column("learning_plan_output", sa.JSON(), nullable=True),
        sa.Column("model_name", sa.String(120), nullable=False),
        sa.Column("status", sa.String(50), nullable=False, server_default="completed"),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )

    op.create_table(
        "learning_roadmaps",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("student_id", sa.Uuid(), sa.ForeignKey("student_profiles.id", ondelete="CASCADE"), nullable=False),
        sa.Column("career_id", sa.Uuid(), sa.ForeignKey("careers.id", ondelete="SET NULL"), nullable=True),
        sa.Column("analysis_run_id", sa.Uuid(), sa.ForeignKey("ai_analysis_runs.id", ondelete="SET NULL"), nullable=True),
        sa.Column("title", sa.String(220), nullable=False),
        sa.Column("total_weeks", sa.Integer(), nullable=False, server_default="8"),
        sa.Column("status", sa.String(50), nullable=False, server_default="active"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )

    op.create_table(
        "roadmap_items",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("roadmap_id", sa.Uuid(), sa.ForeignKey("learning_roadmaps.id", ondelete="CASCADE"), nullable=False),
        sa.Column("resource_id", sa.Uuid(), sa.ForeignKey("learning_resources.id", ondelete="SET NULL"), nullable=True),
        sa.Column("week_number", sa.Integer(), nullable=False),
        sa.Column("phase_title", sa.String(160), nullable=False),
        sa.Column("rationale", sa.Text(), nullable=False),
        sa.Column("status", roadmap_status_enum, nullable=False, server_default="pending"),
        sa.Column("progress_percent", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
    )

    op.create_table(
        "learning_goals",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("student_id", sa.Uuid(), sa.ForeignKey("student_profiles.id", ondelete="CASCADE"), nullable=False),
        sa.Column("title", sa.String(200), nullable=False),
        sa.Column("target_date", sa.String(40), nullable=True),
        sa.Column("status", sa.String(50), nullable=False, server_default="active"),
        sa.Column("progress_percent", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )

    op.create_table(
        "activity_logs",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("user_id", sa.Uuid(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("action_type", sa.String(80), nullable=False),
        sa.Column("description", sa.String(350), nullable=False),
        sa.Column("metadata_json", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )


def downgrade() -> None:
    for table in [
        "activity_logs",
        "learning_goals",
        "roadmap_items",
        "learning_roadmaps",
        "ai_analysis_runs",
        "resource_skills",
        "career_skill_requirements",
        "assessment_attempts",
        "assessment_questions",
        "assessments",
        "student_skills",
        "academic_records",
        "student_profiles",
        "learning_resources",
        "careers",
        "skills",
        "users",
    ]:
        op.drop_table(table)
    sa.Enum(name="roadmap_item_status_enum").drop(op.get_bind(), checkfirst=True)
    sa.Enum(name="resource_type_enum").drop(op.get_bind(), checkfirst=True)
    sa.Enum(name="user_role_enum").drop(op.get_bind(), checkfirst=True)
