"""Add issued_certificates and certificate_audit_logs tables.

Revision ID: 0012_issued_certificates
Revises: 0011_academic_roll_no
Create Date: 2026-12-19 21:55:00
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0012_issued_certificates"
down_revision: Union[str, None] = "0011_academic_roll_no"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "issued_certificates",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("certificate_id", sa.String(length=40), nullable=False),
        sa.Column(
            "student_id",
            sa.Uuid(),
            sa.ForeignKey("student_profiles.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "assessment_id",
            sa.Uuid(),
            sa.ForeignKey("assessments.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column("student_name", sa.String(length=200), nullable=False),
        sa.Column("student_email", sa.String(length=255), nullable=False),
        sa.Column("assessment_title", sa.String(length=255), nullable=False),
        sa.Column("skill_name", sa.String(length=150), nullable=False),
        sa.Column("passed_modules", sa.String(length=120), nullable=False),
        sa.Column("verified_score", sa.Float(), nullable=False),
        sa.Column("issuing_authority", sa.String(length=150), nullable=False),
        sa.Column("issued_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("status", sa.String(length=20), nullable=False, server_default="valid"),
        sa.Column("content_hash", sa.String(length=64), nullable=False),
        sa.Column("document_hash", sa.String(length=64), nullable=False),
        sa.Column("digital_signature", sa.Text(), nullable=False),
        sa.Column("key_id", sa.String(length=40), nullable=False),
        sa.Column("verification_url", sa.String(length=500), nullable=False),
        sa.Column("file_name", sa.String(length=255), nullable=False),
        sa.Column("stored_file", sa.String(length=255), nullable=False),
        sa.Column("revoked_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "revoked_by",
            sa.Uuid(),
            sa.ForeignKey("users.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column("revocation_reason", sa.Text(), nullable=True),
        sa.UniqueConstraint(
            "student_id",
            "assessment_id",
            name="uq_issued_cert_student_assessment",
        ),
    )
    op.create_index(
        "ix_issued_certificates_certificate_id",
        "issued_certificates",
        ["certificate_id"],
        unique=True,
    )
    op.create_index("ix_issued_certificates_student_id", "issued_certificates", ["student_id"])
    op.create_index(
        "ix_issued_certificates_assessment_id", "issued_certificates", ["assessment_id"]
    )
    op.create_index("ix_issued_certificates_status", "issued_certificates", ["status"])

    op.create_table(
        "certificate_audit_logs",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column(
            "certificate_pk",
            sa.Uuid(),
            sa.ForeignKey("issued_certificates.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("certificate_id", sa.String(length=40), nullable=False),
        sa.Column("event_type", sa.String(length=40), nullable=False),
        sa.Column(
            "actor_user_id",
            sa.Uuid(),
            sa.ForeignKey("users.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column("actor_role", sa.String(length=30), nullable=True),
        sa.Column("details", sa.JSON(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index(
        "ix_certificate_audit_logs_certificate_pk",
        "certificate_audit_logs",
        ["certificate_pk"],
    )
    op.create_index(
        "ix_certificate_audit_logs_certificate_id",
        "certificate_audit_logs",
        ["certificate_id"],
    )
    op.create_index(
        "ix_certificate_audit_logs_event_type",
        "certificate_audit_logs",
        ["event_type"],
    )


def downgrade() -> None:
    op.drop_index("ix_certificate_audit_logs_event_type", table_name="certificate_audit_logs")
    op.drop_index("ix_certificate_audit_logs_certificate_id", table_name="certificate_audit_logs")
    op.drop_index("ix_certificate_audit_logs_certificate_pk", table_name="certificate_audit_logs")
    op.drop_table("certificate_audit_logs")

    op.drop_index("ix_issued_certificates_status", table_name="issued_certificates")
    op.drop_index("ix_issued_certificates_assessment_id", table_name="issued_certificates")
    op.drop_index("ix_issued_certificates_student_id", table_name="issued_certificates")
    op.drop_index("ix_issued_certificates_certificate_id", table_name="issued_certificates")
    op.drop_table("issued_certificates")
