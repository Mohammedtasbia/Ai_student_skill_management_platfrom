"""Centralized PDF certificate generation, deduplicated issuance, verification & revocation."""

import re
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from app.core.config import get_settings
from app.models import (
    ActivityLog,
    CertificateAuditLog,
    IssuedCertificate,
    StudentProfile,
    User,
)
from app.schemas.certificate import (
    CertificateAuditLogResponse,
    CertificateVerificationResponse,
    IssuedCertificateResponse,
)
from app.services.crypto_signing_service import (
    OFFICIAL_ISSUING_AUTHORITY,
    build_credential_payload,
    normalize_issued_iso,
    sha256_bytes,
    sign_certificate_payload,
    verify_certificate_signature,
)
from app.services.student_service import CERT_UPLOAD_ROOT
from fastapi import HTTPException, status
from sqlalchemy import desc, func, select
from sqlalchemy.ext.asyncio import AsyncSession


def _pdf_escape(text: str) -> str:
    # Encode with Windows-1252 so en-dash (\u2013) renders cleanly under WinAnsiEncoding
    cp1252_text = (text or "").encode("cp1252", "replace").decode("latin-1")
    return cp1252_text.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")


def _safe_filename(name: str) -> str:
    cleaned = re.sub(r"[^A-Za-z0-9._-]", "_", name or "certificate")
    return cleaned[:90].strip("_") or "certificate"


def _centered_x(text: str, font_size: float, page_width: float = 792.0, bold: bool = False) -> float:
    factor = 0.53 if bold else 0.49
    est_width = len(text) * font_size * factor
    return max(56.0, round((page_width - est_width) / 2.0, 1))


def build_certificate_pdf_bytes(
    *,
    student_name: str,
    student_email: str,
    skill_name: str,
    assessment_title: str,
    score_percent: float,
    modules_label: str,
    certificate_id: str,
    issued_date: str,
    verification_url: str,
    content_hash: str,
    digital_signature: str,
    issuing_authority: str = OFFICIAL_ISSUING_AUTHORITY,
) -> bytes:
    """Centralized landscape PDF 1.4 template with SkillVista branding, gold seal & QR code."""
    w, h = 792.0, 612.0
    cmds: list[str] = [
        # Crisp warm white canvas
        "0.988 0.992 0.998 rg",
        f"0 0 {w} {h} re f",
        # Subtle outer double frame
        "0.07 0.14 0.28 RG",
        "2 w",
        f"18 18 {w - 36} {h - 36} re S",
        "0.78 0.62 0.26 RG",
        "0.9 w",
        f"25 25 {w - 50} {h - 50} re S",
        # Top-left sweeping navy wave + metallic gold accent ribbon
        "0.78 0.62 0.26 rg",
        f"0 {h - 148} m 0 {h} l 405 {h} l 345 {h - 46} 215 {h - 118} 0 {h - 148} c f",
        "0.07 0.14 0.28 rg",
        f"0 {h - 134} m 0 {h} l 376 {h} l 312 {h - 42} 195 {h - 106} 0 {h - 134} c f",
        # Bottom-right sweeping gold & deep-navy corner waves
        "0.78 0.62 0.26 rg",
        f"{w} 0 m 382 0 l 520 38 665 112 {w} 250 c f",
        "0.07 0.14 0.28 rg",
        f"{w} 0 m 415 0 l 548 34 685 104 {w} 225 c f",
    ]

    def _add_text(font: str, size: float, x: float, y: float, rgb: str, txt: str) -> None:
        cmds.append(f"BT /{font} {size} Tf {rgb} {x} {y} Td ({_pdf_escape(txt)}) Tj ET")

    # Top-left Issue Date in white on dark navy wave
    try:
        nice_date = datetime.strptime(issued_date[:10], "%Y-%m-%d").strftime("%b %d, %Y")
    except ValueError:
        nice_date = issued_date
    _add_text("F2", 11, 36, h - 42, "0.96 0.98 1.0 rg", nice_date)
    _add_text("F1", 8.5, 36, h - 57, "0.78 0.86 0.96 rg", "VERIFIED DIGITAL CREDENTIAL")

    # Top-right SkillVista AI emblem + wordmark
    cmds.extend(
        [
            "0.07 0.14 0.28 rg",
            f"550 {h - 68} 28 28 re f",
            "0.02 0.71 0.83 rg",
            f"554 {h - 64} 20 5 re f",
            "0.78 0.62 0.26 rg",
            f"559 {h - 54} 10 8 re f",
        ]
    )
    _add_text("F2", 19, 586, h - 54, "0.07 0.14 0.28 rg", "SkillVista")
    _add_text("F2", 19, 682, h - 54, "0.02 0.56 0.78 rg", "AI")
    _add_text("F1", 8.5, 586, h - 68, "0.35 0.43 0.55 rg", "Analyze  |  Learn  |  Grow")

    # Pill header: CERTIFICATE OF ACHIEVEMENT
    pill_x, pill_y, pill_w, pill_h = 56.0, 412.0, 292.0, 28.0
    cmds.extend(
        [
            "0.07 0.14 0.28 rg",
            f"{pill_x} {pill_y} {pill_w} {pill_h} re f",
            "0.78 0.62 0.26 RG",
            "1 w",
            f"{pill_x} {pill_y} {pill_w} {pill_h} re S",
        ]
    )
    _add_text("F2", 11.5, pill_x + 26, pill_y + 9, "0.96 0.90 0.72 rg", "CERTIFICATE OF ACHIEVEMENT")

    # Recipient block
    _add_text("F2", 9.5, 56, 384, "0.38 0.45 0.56 rg", "THIS IS TO CERTIFY THAT")
    _add_text("F2", 28, 56, 344, "0.07 0.14 0.28 rg", student_name)
    _add_text("F1", 10, 56, 324, "0.40 0.47 0.58 rg", student_email)

    # Gold horizontal divider beneath student name
    cmds.extend(["0.78 0.62 0.26 RG", "1.1 w", "56 312 m 540 312 l S"])

    _add_text(
        "F2",
        9.5,
        56,
        292,
        "0.34 0.41 0.52 rg",
        f"HAS BEEN FORMALLY EVALUATED BY {issuing_authority} FOR PERFORMANCE AND MASTERY IN",
    )
    _add_text("F2", 18.5, 56, 260, "0.04 0.36 0.66 rg", assessment_title)

    # Score, Track & Modules summary card
    cmds.extend(
        [
            "0.94 0.97 1.0 rg",
            "56 206 472 36 re f",
            "0.76 0.85 0.94 RG",
            "0.8 w",
            "56 206 472 36 re S",
        ]
    )
    _add_text(
        "F2",
        10.5,
        68,
        226,
        "0.07 0.14 0.28 rg",
        f"Skill Track: {skill_name}    |    Verified Score: {score_percent}%",
    )
    _add_text(
        "F1",
        9.5,
        68,
        212,
        "0.22 0.32 0.45 rg",
        f"Completed Criteria: {modules_label}    |    Credential Status: Verified & Valid",
    )

    # Executive ink signature (multi-stroke calligraphic monogram + flourish) & Issuing Authority
    cmds.extend(
        [
            "1 J 1 j",
            "0.07 0.14 0.30 RG",
            "1.7 w",
            # Tall opening initial loop & stem
            "64 152 m 72 184 88 188 86 154 c 84 140 72 142 78 164 c 84 182 96 176 102 156 c S",
            # Flowing cursive middle strokes
            "1.4 w",
            "100 156 m 108 168 114 150 122 162 c 128 172 134 152 142 160 c "
            "148 168 156 150 164 159 c 172 167 180 153 190 161 c S",
            # Sweeping diagonal executive pen slash & trailing dots
            "1.25 w",
            "60 150 m 105 162 152 174 206 186 c S",
            "1.5 w",
            "209 162 m 211 162 l S",
            "216 164 m 218 164 l S",
            "0 J 0 j",
            "0.78 0.62 0.26 RG",
            "1 w",
            "56 144 m 330 144 l S",
        ]
    )
    _add_text("F2", 10.5, 56, 128, "0.07 0.14 0.28 rg", issuing_authority)
    _add_text(
        "F1",
        8.5,
        56,
        114,
        "0.36 0.44 0.56 rg",
        "Official Issuing Authority  •  Cryptographically Signed (Ed25519)",
    )

    # Certificate ID, issue date & cryptographic hashes at bottom-left
    sig_preview = (digital_signature or "")[:24]
    hash_preview = (content_hash or "")[:32]
    _add_text(
        "F2",
        9.0,
        56,
        88,
        "0.07 0.14 0.28 rg",
        f"Certificate ID: {certificate_id}    |    Issued: {issued_date}",
    )
    _add_text(
        "F1",
        7.8,
        56,
        74,
        "0.36 0.44 0.56 rg",
        f"Signed Digest (SHA-256): {hash_preview}...    |    Sig: {sig_preview}...",
    )
    _add_text(
        "F1",
        7.5,
        56,
        61,
        "0.36 0.44 0.56 rg",
        f"Verify Online: {verification_url}",
    )

    # Metallic circular gold seal badge anchored at bottom-right above wave (no QR scanner box)
    cx, cy, r_outer, r_inner = 642.0, 212.0, 68.0, 56.0
    # Bezier circle approximation k = 0.55228475
    k = 0.55228475

    def _fill_circle(x0: float, y0: float, rad: float, fill_rgb: str, stroke_rgb: str | None = None) -> None:
        d = rad * k
        cmds.append(fill_rgb)
        if stroke_rgb:
            cmds.append(stroke_rgb)
            cmds.append("1.6 w")
        cmds.append(
            f"{x0 + rad} {y0} m "
            f"{x0 + rad} {y0 + d} {x0 + d} {y0 + rad} {x0} {y0 + rad} c "
            f"{x0 - d} {y0 + rad} {x0 - rad} {y0 + d} {x0 - rad} {y0} c "
            f"{x0 - rad} {y0 - d} {x0 - d} {y0 - rad} {x0} {y0 - rad} c "
            f"{x0 + d} {y0 - rad} {x0 + rad} {y0 - d} {x0 + rad} {y0} c "
            + ("B" if stroke_rgb else "f")
        )

    _fill_circle(cx, cy, r_outer, "0.78 0.62 0.26 rg", "0.55 0.40 0.12 RG")
    _fill_circle(cx, cy, r_inner, "0.24 0.19 0.08 rg", "0.94 0.82 0.48 RG")
    _add_text("F2", 8.5, cx - 24, cy + 25, "0.96 0.86 0.52 rg", "VERIFIED")
    _add_text("F2", 13.5, cx - 37, cy - 2, "1 1 1 rg", "SkillVista AI")
    _add_text("F1", 8.2, cx - 26, cy - 26, "0.96 0.86 0.52 rg", "CERTIFIED")

    stream = "\n".join(cmds).encode("latin-1")

    objects = [
        b"1 0 obj\n<< /Type /Catalog /Pages 2 0 R >>\nendobj\n",
        b"2 0 obj\n<< /Type /Pages /Kids [3 0 R] /Count 1 >>\nendobj\n",
        (
            f"3 0 obj\n<< /Type /Page /Parent 2 0 R /MediaBox [0 0 {int(w)} {int(h)}] "
            f"/Resources << /Font << /F1 4 0 R /F2 5 0 R >> >> /Contents 6 0 R >>\nendobj\n"
        ).encode("latin-1"),
        b"4 0 obj\n<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>\nendobj\n",
        b"5 0 obj\n<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold /Encoding /WinAnsiEncoding >>\nendobj\n",
        (
            f"6 0 obj\n<< /Length {len(stream)} >>\nstream\n".encode("latin-1")
            + stream
            + b"\nendstream\nendobj\n"
        ),
    ]

    pdf = bytearray(b"%PDF-1.4\n")
    offsets: list[int] = [0]
    for obj in objects:
        offsets.append(len(pdf))
        pdf.extend(obj)

    xref_pos = len(pdf)
    pdf.extend(f"xref\n0 {len(offsets)}\n0000000000 65535 f \n".encode("latin-1"))
    for off in offsets[1:]:
        pdf.extend(f"{off:010d} 00000 n \n".encode("latin-1"))
    pdf.extend(
        f"trailer\n<< /Size {len(offsets)} /Root 1 0 R >>\nstartxref\n{xref_pos}\n%%EOF\n".encode(
            "latin-1"
        )
    )
    return bytes(pdf)


def _sync_profile_cert_entry(profile: StudentProfile, cert_entry: dict[str, Any]) -> None:
    existing = list(profile.certifications or [])
    cert_id = cert_entry.get("certificate_id")
    title_low = cert_entry.get("title", "").strip().lower()
    updated = [
        c
        for c in existing
        if not (
            isinstance(c, dict)
            and (
                (cert_id and c.get("certificate_id") == cert_id)
                or c.get("title", "").strip().lower() == title_low
            )
        )
    ]
    updated.append(cert_entry)
    profile.certifications = updated


def _record_to_cert_dict(rec: IssuedCertificate) -> dict[str, Any]:
    return {
        "title": f"SkillVista Certified: {rec.skill_name}",
        "issuer": rec.issuing_authority,
        "credential_url": rec.verification_url,
        "file_name": rec.file_name,
        "stored_file": rec.stored_file,
        "certificate_id": rec.certificate_id,
        "score_percent": rec.verified_score,
        "issued_at": normalize_issued_iso(rec.issued_at),
        "status": rec.status,
        "content_hash": rec.content_hash,
        "document_hash": rec.document_hash,
        "verification_url": rec.verification_url,
    }


def _to_issued_response(rec: IssuedCertificate) -> IssuedCertificateResponse:
    return IssuedCertificateResponse(
        id=rec.id,
        certificate_id=rec.certificate_id,
        student_id=rec.student_id,
        assessment_id=rec.assessment_id,
        student_name=rec.student_name,
        student_email=rec.student_email,
        assessment_title=rec.assessment_title,
        skill_name=rec.skill_name,
        passed_modules=rec.passed_modules,
        verified_score=rec.verified_score,
        issuing_authority=rec.issuing_authority,
        issued_at=rec.issued_at,
        status=rec.status,
        content_hash=rec.content_hash,
        document_hash=rec.document_hash,
        digital_signature_preview=(rec.digital_signature or "")[:32],
        key_id=rec.key_id,
        verification_url=rec.verification_url,
        file_name=rec.file_name,
        revoked_at=rec.revoked_at,
        revocation_reason=rec.revocation_reason,
    )


async def issue_assessment_certificate(
    db: AsyncSession,
    user: User,
    profile: StudentProfile,
    assessment_id: uuid.UUID,
    skill_name: str,
    assessment_title: str,
    score_percent: float,
    modules_label: str,
) -> dict[str, Any]:
    """Issue a cryptographically signed certificate once per (student, assessment)."""
    existing_rec = (
        await db.execute(
            select(IssuedCertificate).where(
                IssuedCertificate.student_id == profile.id,
                IssuedCertificate.assessment_id == assessment_id,
            )
        )
    ).scalar_one_or_none()

    settings = get_settings()
    base_url = settings.FRONTEND_PUBLIC_URL.rstrip("/")

    # Prevent duplicate issuance: preserve previously issued certificate & history
    if existing_rec is not None:
        student_dir = CERT_UPLOAD_ROOT / str(profile.id)
        student_dir.mkdir(parents=True, exist_ok=True)
        pdf_path = (student_dir / Path(existing_rec.stored_file).name).resolve()
        if not pdf_path.is_file():
            pdf_bytes = build_certificate_pdf_bytes(
                student_name=existing_rec.student_name,
                student_email=existing_rec.student_email,
                skill_name=existing_rec.skill_name,
                assessment_title=existing_rec.assessment_title,
                score_percent=existing_rec.verified_score,
                modules_label=existing_rec.passed_modules,
                certificate_id=existing_rec.certificate_id,
                issued_date=normalize_issued_iso(existing_rec.issued_at)[:10],
                verification_url=existing_rec.verification_url,
                content_hash=existing_rec.content_hash,
                digital_signature=existing_rec.digital_signature,
                issuing_authority=existing_rec.issuing_authority,
            )
            pdf_path.write_bytes(pdf_bytes)
            existing_rec.document_hash = sha256_bytes(pdf_bytes)

        cert_entry = _record_to_cert_dict(existing_rec)
        _sync_profile_cert_entry(profile, cert_entry)
        return cert_entry

    # Preserve legacy certificate_id if previously stored in StudentProfile.certifications
    cert_title = f"SkillVista Certified: {skill_name}"
    prev_entry = next(
        (
            c
            for c in (profile.certifications or [])
            if isinstance(c, dict) and c.get("title", "").strip().lower() == cert_title.lower()
        ),
        None,
    )
    cert_id = (
        prev_entry.get("certificate_id")
        if prev_entry and prev_entry.get("certificate_id")
        else f"SV-{uuid.uuid4().hex[:8].upper()}"
    )
    now = (
        datetime.fromisoformat(prev_entry["issued_at"].replace("Z", "+00:00"))
        if prev_entry and prev_entry.get("issued_at")
        else datetime.now(timezone.utc)
    ).replace(microsecond=0)
    if now.tzinfo is None:
        now = now.replace(tzinfo=timezone.utc)
    issued_date = now.strftime("%Y-%m-%d")
    verification_url = f"{base_url}/verify/{cert_id}"
    issuing_authority = OFFICIAL_ISSUING_AUTHORITY

    payload = build_credential_payload(
        certificate_id=cert_id,
        student_id=str(profile.id),
        student_name=profile.full_name,
        student_email=user.email,
        assessment_title=assessment_title,
        skill_name=skill_name,
        verified_score=score_percent,
        passed_modules=modules_label,
        issuing_authority=issuing_authority,
        issued_at=now,
    )
    sig_meta = sign_certificate_payload(payload)

    pdf_bytes = build_certificate_pdf_bytes(
        student_name=profile.full_name,
        student_email=user.email,
        skill_name=skill_name,
        assessment_title=assessment_title,
        score_percent=round(float(score_percent), 1),
        modules_label=modules_label,
        certificate_id=cert_id,
        issued_date=issued_date,
        verification_url=verification_url,
        content_hash=sig_meta["content_hash"],
        digital_signature=sig_meta["digital_signature"],
        issuing_authority=issuing_authority,
    )
    document_hash = sha256_bytes(pdf_bytes)

    student_dir = CERT_UPLOAD_ROOT / str(profile.id)
    student_dir.mkdir(parents=True, exist_ok=True)
    if prev_entry and prev_entry.get("stored_file"):
        old_path = (student_dir / Path(prev_entry["stored_file"]).name).resolve()
        if str(old_path).startswith(str(student_dir.resolve())) and old_path.is_file():
            old_path.unlink()

    safe_name = f"SkillVista_{_safe_filename(skill_name)}_Certificate.pdf"
    stored_file = f"{uuid.uuid4().hex}_{safe_name}"
    (student_dir / stored_file).write_bytes(pdf_bytes)

    record = IssuedCertificate(
        certificate_id=cert_id,
        student_id=profile.id,
        assessment_id=assessment_id,
        student_name=profile.full_name.strip(),
        student_email=user.email.strip().lower(),
        assessment_title=assessment_title.strip(),
        skill_name=skill_name.strip(),
        passed_modules=modules_label.strip(),
        verified_score=round(float(score_percent), 1),
        issuing_authority=issuing_authority,
        issued_at=now,
        status="valid",
        content_hash=sig_meta["content_hash"],
        document_hash=document_hash,
        digital_signature=sig_meta["digital_signature"],
        key_id=sig_meta["key_id"],
        verification_url=verification_url,
        file_name=safe_name,
        stored_file=stored_file,
    )
    db.add(record)
    await db.flush()

    db.add(
        CertificateAuditLog(
            certificate_pk=record.id,
            certificate_id=cert_id,
            event_type="issued",
            actor_user_id=user.id,
            actor_role=user.role,
            details={
                "issuing_authority": issuing_authority,
                "verified_score": record.verified_score,
                "passed_modules": modules_label,
                "content_hash": sig_meta["content_hash"],
                "document_hash": document_hash,
                "key_id": sig_meta["key_id"],
            },
        )
    )
    db.add(
        ActivityLog(
            user_id=user.id,
            action_type="certificate_generated",
            description=f"Earned signed certificate: {cert_title} ({record.verified_score}%)",
            metadata_json={
                "certificate_id": cert_id,
                "skill": skill_name,
                "score": record.verified_score,
                "issuing_authority": issuing_authority,
            },
        )
    )

    cert_entry = _record_to_cert_dict(record)
    _sync_profile_cert_entry(profile, cert_entry)
    return cert_entry


async def backfill_legacy_certificate_if_needed(
    db: AsyncSession, certificate_id: str
) -> IssuedCertificate | None:
    """Upgrade any pre-existing StudentProfile.certifications entry into IssuedCertificate."""
    clean_id = (certificate_id or "").strip().upper()
    if not clean_id:
        return None
    profiles = (await db.execute(select(StudentProfile))).scalars().all()
    for prof in profiles:
        for entry in prof.certifications or []:
            if (
                isinstance(entry, dict)
                and str(entry.get("certificate_id") or "").strip().upper() == clean_id
            ):
                user = (
                    await db.execute(select(User).where(User.id == prof.user_id))
                ).scalar_one_or_none()
                if not user:
                    continue
                skill_name = entry.get("title", "").replace("SkillVista Certified:", "").strip() or "Verified Skill"
                issued_dt = (
                    datetime.fromisoformat(entry["issued_at"].replace("Z", "+00:00"))
                    if entry.get("issued_at")
                    else datetime.now(timezone.utc)
                ).replace(microsecond=0)
                if issued_dt.tzinfo is None:
                    issued_dt = issued_dt.replace(tzinfo=timezone.utc)
                score = round(float(entry.get("score_percent") or 100.0), 1)
                settings = get_settings()
                ver_url = f"{settings.FRONTEND_PUBLIC_URL.rstrip('/')}/verify/{clean_id}"
                payload = build_credential_payload(
                    certificate_id=clean_id,
                    student_id=str(prof.id),
                    student_name=prof.full_name,
                    student_email=user.email,
                    assessment_title=f"{skill_name} Competency Assessment",
                    skill_name=skill_name,
                    verified_score=score,
                    passed_modules="Modules 1 & 2 Passed",
                    issuing_authority=OFFICIAL_ISSUING_AUTHORITY,
                    issued_at=issued_dt,
                )
                sig_meta = sign_certificate_payload(payload)
                pdf_bytes = build_certificate_pdf_bytes(
                    student_name=prof.full_name,
                    student_email=user.email,
                    skill_name=skill_name,
                    assessment_title=f"{skill_name} Competency Assessment",
                    score_percent=score,
                    modules_label="Modules 1 & 2 Passed",
                    certificate_id=clean_id,
                    issued_date=issued_dt.strftime("%Y-%m-%d"),
                    verification_url=ver_url,
                    content_hash=sig_meta["content_hash"],
                    digital_signature=sig_meta["digital_signature"],
                    issuing_authority=OFFICIAL_ISSUING_AUTHORITY,
                )
                student_dir = CERT_UPLOAD_ROOT / str(prof.id)
                student_dir.mkdir(parents=True, exist_ok=True)
                stored_name = entry.get("stored_file") or f"{uuid.uuid4().hex}_SkillVista_{_safe_filename(skill_name)}_Certificate.pdf"
                (student_dir / Path(stored_name).name).write_bytes(pdf_bytes)
                rec = IssuedCertificate(
                    certificate_id=clean_id,
                    student_id=prof.id,
                    assessment_id=None,
                    student_name=prof.full_name,
                    student_email=user.email.lower(),
                    assessment_title=f"{skill_name} Competency Assessment",
                    skill_name=skill_name,
                    passed_modules="Modules 1 & 2 Passed",
                    verified_score=score,
                    issuing_authority=OFFICIAL_ISSUING_AUTHORITY,
                    issued_at=issued_dt,
                    status="valid",
                    content_hash=sig_meta["content_hash"],
                    document_hash=sha256_bytes(pdf_bytes),
                    digital_signature=sig_meta["digital_signature"],
                    key_id=sig_meta["key_id"],
                    verification_url=ver_url,
                    file_name=entry.get("file_name") or f"SkillVista_{_safe_filename(skill_name)}_Certificate.pdf",
                    stored_file=Path(stored_name).name,
                )
                db.add(rec)
                await db.flush()
                _sync_profile_cert_entry(prof, _record_to_cert_dict(rec))
                await db.commit()
                await db.refresh(rec)
                return rec
    return None


async def verify_certificate_by_id(
    db: AsyncSession,
    certificate_id: str,
    *,
    uploaded_pdf_bytes: bytes | None = None,
) -> CertificateVerificationResponse:
    """Publicly verify a certificate's authenticity, cryptographic signature, hash & revocation."""
    clean_id = (certificate_id or "").strip().upper()
    rec = (
        await db.execute(
            select(IssuedCertificate).where(
                func.upper(IssuedCertificate.certificate_id) == clean_id
            )
        )
    ).scalar_one_or_none()

    if rec is None:
        rec = await backfill_legacy_certificate_if_needed(db, clean_id)

    if rec is None:
        return CertificateVerificationResponse(
            found=False,
            status="invalid",
            certificate_id=clean_id,
            issuing_authority=OFFICIAL_ISSUING_AUTHORITY,
            signature_valid=False,
            tampered=False,
            message="Certificate ID not found in the SKILLVISTA AI \u2013 ASSESSMENT BOARD registry.",
        )

    payload = build_credential_payload(
        certificate_id=rec.certificate_id,
        student_id=str(rec.student_id),
        student_name=rec.student_name,
        student_email=rec.student_email,
        assessment_title=rec.assessment_title,
        skill_name=rec.skill_name,
        verified_score=rec.verified_score,
        passed_modules=rec.passed_modules,
        issuing_authority=rec.issuing_authority,
        issued_at=rec.issued_at,
    )
    sig_ok, sig_reason = verify_certificate_signature(
        payload, rec.content_hash, rec.digital_signature
    )

    # Check stored PDF file integrity (or uploaded PDF file hash if supplied)
    doc_hash_ok: bool | None = None
    if uploaded_pdf_bytes is not None:
        doc_hash_ok = sha256_bytes(uploaded_pdf_bytes) == rec.document_hash
    else:
        pdf_path = (CERT_UPLOAD_ROOT / str(rec.student_id) / Path(rec.stored_file).name).resolve()
        if pdf_path.is_file():
            doc_hash_ok = sha256_bytes(pdf_path.read_bytes()) == rec.document_hash

    tampered = (not sig_ok) or (doc_hash_ok is False)

    if tampered:
        final_status = "invalid"
        event_type = "tamper_detected"
        msg = (
            "Uploaded PDF document hash does not match the signed credential record."
            if doc_hash_ok is False and sig_ok
            else sig_reason
        )
    elif rec.status == "revoked":
        final_status = "revoked"
        event_type = "verified_revoked"
        msg = f"This certificate was revoked on {normalize_issued_iso(rec.revoked_at)[:10] if rec.revoked_at else 'record'}."
    else:
        final_status = "valid"
        event_type = "verified_valid"
        msg = f"Verified authentic credential issued by {rec.issuing_authority}."

    db.add(
        CertificateAuditLog(
            certificate_pk=rec.id,
            certificate_id=rec.certificate_id,
            event_type=event_type,
            actor_role="public_verifier",
            details={"signature_valid": sig_ok, "document_hash_valid": doc_hash_ok},
        )
    )
    await db.commit()

    return CertificateVerificationResponse(
        found=True,
        status=final_status,
        certificate_id=rec.certificate_id,
        student_name=rec.student_name,
        student_email=rec.student_email,
        assessment_title=rec.assessment_title,
        skill_name=rec.skill_name,
        passed_modules=rec.passed_modules,
        verified_score=rec.verified_score,
        issued_at=rec.issued_at,
        issuing_authority=rec.issuing_authority,
        content_hash=rec.content_hash,
        document_hash=rec.document_hash,
        digital_signature_preview=(rec.digital_signature or "")[:32],
        key_id=rec.key_id,
        verification_url=rec.verification_url,
        signature_valid=sig_ok,
        document_hash_valid=doc_hash_ok,
        tampered=tampered,
        revoked_at=rec.revoked_at,
        revocation_reason=rec.revocation_reason,
        message=msg,
    )


async def list_student_certificates(
    db: AsyncSession, profile: StudentProfile
) -> list[IssuedCertificateResponse]:
    res = await db.execute(
        select(IssuedCertificate)
        .where(IssuedCertificate.student_id == profile.id)
        .order_by(desc(IssuedCertificate.issued_at))
    )
    return [_to_issued_response(r) for r in res.scalars().all()]


async def list_all_certificates_admin(db: AsyncSession) -> list[IssuedCertificateResponse]:
    res = await db.execute(
        select(IssuedCertificate).order_by(desc(IssuedCertificate.issued_at))
    )
    return [_to_issued_response(r) for r in res.scalars().all()]


async def get_certificate_audit_logs(
    db: AsyncSession, certificate_id: str
) -> list[CertificateAuditLogResponse]:
    clean_id = (certificate_id or "").strip().upper()
    res = await db.execute(
        select(CertificateAuditLog)
        .where(func.upper(CertificateAuditLog.certificate_id) == clean_id)
        .order_by(desc(CertificateAuditLog.created_at))
    )
    return [CertificateAuditLogResponse.model_validate(item) for item in res.scalars().all()]


async def revoke_certificate_by_id(
    db: AsyncSession,
    certificate_id: str,
    admin_user: User,
    reason: str,
) -> IssuedCertificateResponse:
    clean_id = (certificate_id or "").strip().upper()
    rec = (
        await db.execute(
            select(IssuedCertificate).where(
                func.upper(IssuedCertificate.certificate_id) == clean_id
            )
        )
    ).scalar_one_or_none()
    if not rec:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Certificate '{clean_id}' not found.",
        )

    now = datetime.now(timezone.utc)
    rec.status = "revoked"
    rec.revoked_at = now
    rec.revoked_by = admin_user.id
    rec.revocation_reason = reason.strip()

    prof = (
        await db.execute(select(StudentProfile).where(StudentProfile.id == rec.student_id))
    ).scalar_one_or_none()
    if prof is not None:
        _sync_profile_cert_entry(prof, _record_to_cert_dict(rec))

    db.add(
        CertificateAuditLog(
            certificate_pk=rec.id,
            certificate_id=rec.certificate_id,
            event_type="revoked",
            actor_user_id=admin_user.id,
            actor_role=admin_user.role,
            details={"reason": rec.revocation_reason},
        )
    )
    db.add(
        ActivityLog(
            user_id=admin_user.id,
            action_type="certificate_revoked",
            description=f"Revoked certificate {rec.certificate_id}: {rec.revocation_reason}",
            metadata_json={"certificate_id": rec.certificate_id, "reason": rec.revocation_reason},
        )
    )
    await db.commit()
    await db.refresh(rec)
    return _to_issued_response(rec)


async def resolve_downloadable_certificate_by_id(
    db: AsyncSession,
    certificate_id: str,
    user: User,
    profile: StudentProfile | None,
) -> tuple[Path, str]:
    clean_id = (certificate_id or "").strip().upper()
    rec = (
        await db.execute(
            select(IssuedCertificate).where(
                func.upper(IssuedCertificate.certificate_id) == clean_id
            )
        )
    ).scalar_one_or_none()
    if rec is None:
        rec = await backfill_legacy_certificate_if_needed(db, clean_id)
    if rec is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Certificate not found.")
    if user.role != "admin" and (profile is None or rec.student_id != profile.id):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You are not authorized to download this certificate.",
        )
    if rec.status == "revoked":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="This certificate has been revoked by SKILLVISTA AI \u2013 ASSESSMENT BOARD.",
        )

    student_dir = (CERT_UPLOAD_ROOT / str(rec.student_id)).resolve()
    pdf_path = (student_dir / Path(rec.stored_file).name).resolve()
    if not str(pdf_path).startswith(str(student_dir)) or not pdf_path.is_file():
        student_dir.mkdir(parents=True, exist_ok=True)
        pdf_bytes = build_certificate_pdf_bytes(
            student_name=rec.student_name,
            student_email=rec.student_email,
            skill_name=rec.skill_name,
            assessment_title=rec.assessment_title,
            score_percent=rec.verified_score,
            modules_label=rec.passed_modules,
            certificate_id=rec.certificate_id,
            issued_date=normalize_issued_iso(rec.issued_at)[:10],
            verification_url=rec.verification_url,
            content_hash=rec.content_hash,
            digital_signature=rec.digital_signature,
            issuing_authority=rec.issuing_authority,
        )
        pdf_path.write_bytes(pdf_bytes)
        rec.document_hash = sha256_bytes(pdf_bytes)

    db.add(
        CertificateAuditLog(
            certificate_pk=rec.id,
            certificate_id=rec.certificate_id,
            event_type="downloaded",
            actor_user_id=user.id,
            actor_role=user.role,
            details={"file_name": rec.file_name},
        )
    )
    await db.commit()
    return pdf_path, rec.file_name
