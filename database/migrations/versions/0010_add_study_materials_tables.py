"""Add PDF study materials, categories, subjects, downloads, and permissions tables.

Revision ID: 0010_study_materials
Revises: 0009_weekly_accountability
Create Date: 2026-12-19 15:00:00
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0010_study_materials"
down_revision: Union[str, None] = "0009_weekly_accountability"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "material_categories",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("name", sa.String(length=120), nullable=False, unique=True),
        sa.Column("slug", sa.String(length=140), nullable=False, unique=True),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("color_tag", sa.String(length=32), nullable=False, server_default="cyan"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_material_categories_name", "material_categories", ["name"])
    op.create_index("ix_material_categories_slug", "material_categories", ["slug"])

    op.create_table(
        "material_subjects",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("name", sa.String(length=140), nullable=False, unique=True),
        sa.Column("code", sa.String(length=32), nullable=True),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("semester_hint", sa.String(length=40), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_material_subjects_name", "material_subjects", ["name"])

    op.create_table(
        "study_materials",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("title", sa.String(length=220), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column(
            "subject_id",
            sa.Uuid(),
            sa.ForeignKey("material_subjects.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column(
            "category_id",
            sa.Uuid(),
            sa.ForeignKey("material_categories.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column("topic", sa.String(length=160), nullable=False),
        sa.Column("academic_year", sa.String(length=32), nullable=False, server_default="2026-2027"),
        sa.Column("semester", sa.String(length=40), nullable=False),
        sa.Column("file_name", sa.String(length=255), nullable=False),
        sa.Column("stored_file_name", sa.String(length=255), nullable=False, unique=True),
        sa.Column("mime_type", sa.String(length=100), nullable=False, server_default="application/pdf"),
        sa.Column("file_size_bytes", sa.BigInteger(), nullable=False),
        sa.Column("file_hash", sa.String(length=64), nullable=False),
        sa.Column("page_count", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("thumbnail_file_name", sa.String(length=255), nullable=True),
        sa.Column("thumbnail_mime_type", sa.String(length=80), nullable=True),
        sa.Column("is_published", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("published_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "uploaded_by",
            sa.Uuid(),
            sa.ForeignKey("users.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column("download_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_study_materials_title", "study_materials", ["title"])
    op.create_index("ix_study_materials_subject_id", "study_materials", ["subject_id"])
    op.create_index("ix_study_materials_category_id", "study_materials", ["category_id"])
    op.create_index("ix_study_materials_topic", "study_materials", ["topic"])
    op.create_index("ix_study_materials_semester", "study_materials", ["semester"])
    op.create_index("ix_study_materials_is_published", "study_materials", ["is_published"])
    op.create_index("ix_study_materials_file_hash", "study_materials", ["file_hash"])
    op.create_index(
        "ix_study_materials_published_semester", "study_materials", ["is_published", "semester"]
    )
    op.create_index(
        "ix_study_materials_subject_category", "study_materials", ["subject_id", "category_id"]
    )

    op.create_table(
        "material_permissions",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column(
            "material_id",
            sa.Uuid(),
            sa.ForeignKey("study_materials.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("role", sa.String(length=32), nullable=True),
        sa.Column(
            "user_id",
            sa.Uuid(),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=True,
        ),
        sa.Column("semester_filter", sa.String(length=40), nullable=True),
        sa.Column("can_view", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("can_download", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_material_permissions_material_id", "material_permissions", ["material_id"])
    op.create_index("ix_material_permissions_user_id", "material_permissions", ["user_id"])
    op.create_index("ix_material_permissions_mat_role", "material_permissions", ["material_id", "role"])

    op.create_table(
        "material_downloads",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column(
            "material_id",
            sa.Uuid(),
            sa.ForeignKey("study_materials.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "user_id",
            sa.Uuid(),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("action_type", sa.String(length=32), nullable=False, server_default="download"),
        sa.Column("file_size_bytes", sa.BigInteger(), nullable=False, server_default="0"),
        sa.Column("device_info", sa.String(length=160), nullable=True),
        sa.Column("downloaded_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_material_downloads_material_id", "material_downloads", ["material_id"])
    op.create_index("ix_material_downloads_user_id", "material_downloads", ["user_id"])
    op.create_index("ix_material_downloads_downloaded_at", "material_downloads", ["downloaded_at"])
    op.create_index("ix_material_downloads_user_mat", "material_downloads", ["user_id", "material_id"])


def downgrade() -> None:
    op.drop_table("material_downloads")
    op.drop_table("material_permissions")
    op.drop_table("study_materials")
    op.drop_table("material_subjects")
    op.drop_table("material_categories")
