"""Add theory_notes column to learning_resources.

Revision ID: 0005_add_theory_notes
Revises: 0004_goal_priority
Create Date: 2026-12-17 23:45:00
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0005_add_theory_notes"
down_revision: Union[str, None] = "0004_goal_priority"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "learning_resources",
        sa.Column("theory_notes", sa.Text(), nullable=True),
    )


def downgrade() -> None:
    op.drop_column("learning_resources", "theory_notes")
