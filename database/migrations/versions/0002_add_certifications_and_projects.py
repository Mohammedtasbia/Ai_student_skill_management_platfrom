"""Add certifications and projects JSON columns to student_profiles.

Revision ID: 0002_add_certifications_and_projects
Revises: 0001_initial_schema
Create Date: 2026-12-17 11:00:00
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0002_add_certifications_and_projects"
down_revision: Union[str, None] = "0001_initial_schema"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "student_profiles",
        sa.Column("certifications", sa.JSON(), nullable=False, server_default="[]"),
    )
    op.add_column(
        "student_profiles",
        sa.Column("projects", sa.JSON(), nullable=False, server_default="[]"),
    )


def downgrade() -> None:
    op.drop_column("student_profiles", "projects")
    op.drop_column("student_profiles", "certifications")
