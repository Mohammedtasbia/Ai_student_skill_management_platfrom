"""Pydantic schemas for digital certificates, QR verification, and revocation audit logs."""

import uuid
from datetime import datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


class CertificateAuditLogResponse(BaseModel):
    id: uuid.UUID
    certificate_id: str
    event_type: str
    actor_user_id: Optional[uuid.UUID] = None
    actor_role: Optional[str] = None
    details: Optional[Dict[str, Any]] = None
    created_at: datetime

    model_config = {"from_attributes": True}


class IssuedCertificateResponse(BaseModel):
    id: uuid.UUID
    certificate_id: str
    student_id: uuid.UUID
    assessment_id: Optional[uuid.UUID] = None
    student_name: str
    student_email: str
    assessment_title: str
    skill_name: str
    passed_modules: str
    verified_score: float
    issuing_authority: str
    issued_at: datetime
    status: str
    content_hash: str
    document_hash: str
    digital_signature_preview: str
    key_id: str
    verification_url: str
    file_name: str
    revoked_at: Optional[datetime] = None
    revocation_reason: Optional[str] = None

    model_config = {"from_attributes": True}


class CertificateVerificationResponse(BaseModel):
    found: bool
    status: str  # valid | revoked | invalid
    certificate_id: str
    student_name: Optional[str] = None
    student_email: Optional[str] = None
    assessment_title: Optional[str] = None
    skill_name: Optional[str] = None
    passed_modules: Optional[str] = None
    verified_score: Optional[float] = None
    issued_at: Optional[datetime] = None
    issuing_authority: str
    content_hash: Optional[str] = None
    document_hash: Optional[str] = None
    digital_signature_preview: Optional[str] = None
    key_id: Optional[str] = None
    verification_url: Optional[str] = None
    signature_valid: bool = False
    document_hash_valid: Optional[bool] = None
    tampered: bool = False
    revoked_at: Optional[datetime] = None
    revocation_reason: Optional[str] = None
    message: str


class CertificateRevokeRequest(BaseModel):
    reason: str = Field(min_length=3, max_length=500)


class PublicSigningKeyResponse(BaseModel):
    algorithm: str = "Ed25519"
    key_id: str
    issuing_authority: str
    public_key_pem: str
    audit_events_supported: List[str] = Field(
        default_factory=lambda: [
            "issued",
            "verified_valid",
            "verified_revoked",
            "verified_invalid",
            "tamper_detected",
            "downloaded",
            "revoked",
        ]
    )
