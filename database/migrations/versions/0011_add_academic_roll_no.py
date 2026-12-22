"""Add academic_no verification columns and academic_roll_registry table.

Revision ID: 0011_academic_roll_no
Revises: 0010_study_materials
Create Date: 2026-12-19 16:00:00
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0011_academic_roll_no"
down_revision: Union[str, None] = "0010_study_materials"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("student_profiles", sa.Column("academic_no", sa.String(length=40), nullable=True))
    op.add_column(
        "student_profiles", sa.Column("expected_academic_no", sa.String(length=40), nullable=True)
    )
    op.add_column(
        "student_profiles",
        sa.Column(
            "academic_no_verified",
            sa.Boolean(),
            nullable=False,
            server_default=sa.text("false"),
        ),
    )
    op.add_column(
        "student_profiles",
        sa.Column(
            "academic_no_locked",
            sa.Boolean(),
            nullable=False,
            server_default=sa.text("false"),
        ),
    )
    op.create_index("ix_student_profiles_academic_no", "student_profiles", ["academic_no"], unique=True)
    op.create_index(
        "ix_student_profiles_expected_academic_no",
        "student_profiles",
        ["expected_academic_no"],
    )

    op.create_table(
        "academic_roll_registry",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("roll_no", sa.String(length=40), nullable=False),
        sa.Column("student_email", sa.String(length=255), nullable=True),
        sa.Column("student_name", sa.String(length=200), nullable=True),
        sa.Column(
            "is_active",
            sa.Boolean(),
            nullable=False,
            server_default=sa.text("true"),
        ),
        sa.Column(
            "created_by",
            sa.Uuid(),
            sa.ForeignKey("users.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index(
        "ix_academic_roll_registry_roll_no", "academic_roll_registry", ["roll_no"], unique=True
    )
    op.create_index(
        "ix_academic_roll_registry_student_email",
        "academic_roll_registry",
        ["student_email"],
    )


def downgrade() -> None:
    op.drop_index("ix_academic_roll_registry_student_email", table_name="academic_roll_registry")
    op.drop_index("ix_academic_roll_registry_roll_no", table_name="academic_roll_registry")
    op.drop_table("academic_roll_registry")

    op.drop_index("ix_student_profiles_expected_academic_no", table_name="student_profiles")
    op.drop_index("ix_student_profiles_academic_no", table_name="student_profiles")
    op.drop_column("student_profiles", "academic_no_locked")
    op.drop_column("student_profiles", "academic_no_verified")
    op.drop_column("student_profiles", "expected_academic_no")
    op.drop_column("student_profiles", "academic_no")
