"""Add module_number to assessment_questions and assessment_attempts.

Revision ID: 0007_assessment_modules
Revises: 0006_add_resume_fields
Create Date: 2026-12-18 14:35:00
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0007_assessment_modules"
down_revision: Union[str, None] = "0006_add_resume_fields"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "assessment_questions",
        sa.Column("module_number", sa.Integer(), nullable=False, server_default="1"),
    )
    op.add_column(
        "assessment_attempts",
        sa.Column("module_number", sa.Integer(), nullable=False, server_default="1"),
    )


def downgrade() -> None:
    op.drop_column("assessment_attempts", "module_number")
    op.drop_column("assessment_questions", "module_number")
