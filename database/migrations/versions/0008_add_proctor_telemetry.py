"""Add proctor integrity telemetry columns to assessment_attempts.

Revision ID: 0008_proctor_telemetry
Revises: 0007_assessment_modules
Create Date: 2026-12-18 15:40:00
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0008_proctor_telemetry"
down_revision: Union[str, None] = "0007_assessment_modules"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "assessment_attempts",
        sa.Column("integrity_status", sa.String(length=40), nullable=False, server_default="clean"),
    )
    op.add_column(
        "assessment_attempts",
        sa.Column("proctor_violations", sa.Integer(), nullable=False, server_default="0"),
    )
    op.add_column(
        "assessment_attempts",
        sa.Column("proctor_events", sa.JSON(), nullable=False, server_default="[]"),
    )


def downgrade() -> None:
    op.drop_column("assessment_attempts", "proctor_events")
    op.drop_column("assessment_attempts", "proctor_violations")
    op.drop_column("assessment_attempts", "integrity_status")
