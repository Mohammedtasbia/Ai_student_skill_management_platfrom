"""Issued certificates and verification/revocation audit trail ORM models."""

import uuid
from datetime import datetime, timezone
from typing import Any, Dict, Optional

from app.core.database import Base
from sqlalchemy import JSON, DateTime, Float, ForeignKey, String, Text, UniqueConstraint, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship


class IssuedCertificate(Base):
    """Cryptographically signed SkillVista AI assessment certificate registry."""

    __tablename__ = "issued_certificates"
    __table_args__ = (
        UniqueConstraint(
            "student_id",
            "assessment_id",
            name="uq_issued_cert_student_assessment",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    certificate_id: Mapped[str] = mapped_column(String(40), unique=True, nullable=False, index=True)
    student_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("student_profiles.id", ondelete="CASCADE"), nullable=False, index=True
    )
    assessment_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid, ForeignKey("assessments.id", ondelete="SET NULL"), nullable=True, index=True
    )
    student_name: Mapped[str] = mapped_column(String(200), nullable=False)
    student_email: Mapped[str] = mapped_column(String(255), nullable=False)
    assessment_title: Mapped[str] = mapped_column(String(255), nullable=False)
    skill_name: Mapped[str] = mapped_column(String(150), nullable=False)
    passed_modules: Mapped[str] = mapped_column(String(120), nullable=False)
    verified_score: Mapped[float] = mapped_column(Float, nullable=False)
    issuing_authority: Mapped[str] = mapped_column(
        String(150), default="SKILLVISTA AI \u2013 ASSESSMENT BOARD", nullable=False
    )
    issued_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False
    )
    status: Mapped[str] = mapped_column(String(20), default="valid", nullable=False, index=True)

    content_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    document_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    digital_signature: Mapped[str] = mapped_column(Text, nullable=False)
    key_id: Mapped[str] = mapped_column(String(40), nullable=False)
    verification_url: Mapped[str] = mapped_column(String(500), nullable=False)

    file_name: Mapped[str] = mapped_column(String(255), nullable=False)
    stored_file: Mapped[str] = mapped_column(String(255), nullable=False)

    revoked_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    revoked_by: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid, ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    revocation_reason: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    audit_logs = relationship(
        "CertificateAuditLog",
        back_populates="certificate",
        cascade="all, delete-orphan",
        order_by="CertificateAuditLog.created_at.desc()",
    )


class CertificateAuditLog(Base):
    """Immutable lifecycle and verification history log for issued certificates."""

    __tablename__ = "certificate_audit_logs"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    certificate_pk: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("issued_certificates.id", ondelete="CASCADE"), nullable=False, index=True
    )
    certificate_id: Mapped[str] = mapped_column(String(40), nullable=False, index=True)
    event_type: Mapped[str] = mapped_column(String(40), nullable=False, index=True)
    actor_user_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid, ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    actor_role: Mapped[Optional[str]] = mapped_column(String(30), nullable=True)
    details: Mapped[Optional[Dict[str, Any]]] = mapped_column(JSON, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False
    )

    certificate = relationship("IssuedCertificate", back_populates="audit_logs")
