"""Add resume upload and parsed recommendation columns to student_profiles.

Revision ID: 0006_add_resume_fields
Revises: 0005_add_theory_notes
Create Date: 2026-12-18 11:35:00
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0006_add_resume_fields"
down_revision: Union[str, None] = "0005_add_theory_notes"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("student_profiles", sa.Column("resume_file_name", sa.String(length=255), nullable=True))
    op.add_column("student_profiles", sa.Column("resume_stored_file", sa.String(length=255), nullable=True))
    op.add_column(
        "student_profiles",
        sa.Column("resume_uploaded_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.add_column("student_profiles", sa.Column("resume_data", sa.JSON(), nullable=True))


def downgrade() -> None:
    op.drop_column("student_profiles", "resume_data")
    op.drop_column("student_profiles", "resume_uploaded_at")
    op.drop_column("student_profiles", "resume_stored_file")
    op.drop_column("student_profiles", "resume_file_name")
