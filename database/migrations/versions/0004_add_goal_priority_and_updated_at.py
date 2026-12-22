"""Add priority and updated_at columns to learning_goals.

Revision ID: 0004_goal_priority
Revises: 0003_add_youtube_url
Create Date: 2026-12-17 23:20:00
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0004_goal_priority"
down_revision: Union[str, None] = "0003_add_youtube_url"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "learning_goals",
        sa.Column("priority", sa.String(length=20), nullable=False, server_default="medium"),
    )
    op.add_column(
        "learning_goals",
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=True),
    )


def downgrade() -> None:
    op.drop_column("learning_goals", "updated_at")
    op.drop_column("learning_goals", "priority")
