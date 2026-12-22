"""Add youtube_url column to learning_resources.

Revision ID: 0003_add_youtube_url
Revises: 0002_add_certifications_and_projects
Create Date: 2026-12-17 15:45:00
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0003_add_youtube_url"
down_revision: Union[str, None] = "0002_add_certifications_and_projects"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "learning_resources",
        sa.Column("youtube_url", sa.String(length=500), nullable=True),
    )


def downgrade() -> None:
    op.drop_column("learning_resources", "youtube_url")
