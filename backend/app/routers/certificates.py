"""Public QR verification, student certificate downloads, and signing metadata router."""

from app.core.database import get_db
from app.core.dependencies import get_current_student_profile, get_current_user, require_student
from app.models import StudentProfile, User
from app.schemas.certificate import (
    CertificateVerificationResponse,
    IssuedCertificateResponse,
    PublicSigningKeyResponse,
)
from app.services.certificate_service import (
    list_student_certificates,
    resolve_downloadable_certificate_by_id,
    verify_certificate_by_id,
)
from app.services.crypto_signing_service import get_public_key_metadata
from fastapi import APIRouter, Depends, File, Form, UploadFile
from fastapi.responses import FileResponse
from sqlalchemy.ext.asyncio import AsyncSession

router = APIRouter(prefix="/certificates", tags=["Certificates"])


@router.get("/public-key", response_model=PublicSigningKeyResponse)
async def get_certificate_public_key() -> PublicSigningKeyResponse:
    """Expose the public verification key and authority info (never the private key)."""
    meta = get_public_key_metadata()
    return PublicSigningKeyResponse(**meta)


@router.get("/verify/{certificate_id}", response_model=CertificateVerificationResponse)
async def verify_certificate_public(
    certificate_id: str,
    db: AsyncSession = Depends(get_db),
) -> CertificateVerificationResponse:
    """Public QR verification endpoint returning validity, signature & revocation status."""
    return await verify_certificate_by_id(db, certificate_id)


@router.post("/verify-pdf", response_model=CertificateVerificationResponse)
async def verify_certificate_pdf_public(
    certificate_id: str = Form(...),
    file: UploadFile = File(...),
    db: AsyncSession = Depends(get_db),
) -> CertificateVerificationResponse:
    """Verify both cryptographic signature and exact SHA-256 hash of a certificate PDF file."""
    pdf_bytes = await file.read()
    return await verify_certificate_by_id(db, certificate_id, uploaded_pdf_bytes=pdf_bytes)


@router.get("/me", response_model=list[IssuedCertificateResponse])
async def get_my_issued_certificates(
    profile: StudentProfile = Depends(get_current_student_profile),
    db: AsyncSession = Depends(get_db),
) -> list[IssuedCertificateResponse]:
    return await list_student_certificates(db, profile)


@router.get("/{certificate_id}/download")
async def download_certificate_by_id(
    certificate_id: str,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> FileResponse:
    profile = None
    if user.role == "student":
        profile = await get_current_student_profile(await require_student(user), db)
    file_path, file_name = await resolve_downloadable_certificate_by_id(
        db, certificate_id, user, profile
    )
    return FileResponse(path=file_path, filename=file_name, media_type="application/pdf")
