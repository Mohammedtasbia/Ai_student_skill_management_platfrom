"""Integration tests for SkillVista Certificate Authority, Ed25519 signing, QR verify & revocation."""

import io

import pytest
from app.models import IssuedCertificate
from httpx import AsyncClient
from pypdf import PdfReader
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession


@pytest.mark.asyncio
async def test_full_certificate_lifecycle_signing_qr_tamper_and_revocation(
    client: AsyncClient,
    db_session: AsyncSession,
):
    # 1. Login admin, create skill + 2-module assessment
    admin_login = await client.post(
        "/api/v1/auth/login",
        json={"email": "admin@example.com", "password": "AdminPass123!"},
    )
    assert admin_login.status_code == 200
    admin_headers = {"Authorization": f"Bearer {admin_login.json()['access_token']}"}

    skill_res = await client.post(
        "/api/v1/admin/skills",
        headers=admin_headers,
        json={"name": "Distributed Systems", "category": "Architecture", "description": "Core DS"},
    )
    assert skill_res.status_code == 201
    skill_id = skill_res.json()["id"]

    assess_res = await client.post(
        "/api/v1/admin/assessments",
        headers=admin_headers,
        json={
            "skill_id": skill_id,
            "title": "Distributed Systems Mastery Exam",
            "description": "2-module assessment",
            "difficulty": "advanced",
            "duration_minutes": 20,
            "passing_score": 60.0,
            "is_published": True,
            "questions": [
                {
                    "question_text": "Which protocol provides consensus in Raft?",
                    "question_type": "mcq",
                    "module_number": 1,
                    "options": ["Leader election & log replication", "DNS lookup"],
                    "correct_answer": "Leader election & log replication",
                    "weight": 1.0,
                },
                {
                    "question_text": "What does CAP theorem balance during partition?",
                    "question_type": "mcq",
                    "module_number": 2,
                    "options": ["Consistency vs Availability", "CPU vs RAM"],
                    "correct_answer": "Consistency vs Availability",
                    "weight": 1.0,
                },
            ],
        },
    )
    assert assess_res.status_code == 201
    assessment_id = assess_res.json()["id"]

    # 2. Register student
    reg_res = await client.post(
        "/api/v1/auth/register",
        json={
            "email": "cert.architect@example.com",
            "password": "Password123!",
            "full_name": "Koyyada Abhinav",
            "university": "Kamala Institute",
            "degree": "B.Tech",
            "major": "CSE",
        },
    )
    assert reg_res.status_code == 201
    stu_headers = {"Authorization": f"Bearer {reg_res.json()['access_token']}"}

    # Not eligible before completing modules
    pre_dl = await client.get(
        f"/api/v1/assessments/{assessment_id}/certificate",
        headers=stu_headers,
    )
    assert pre_dl.status_code == 403

    # 3. Complete Module 1 and Module 2
    m1_det = await client.get(
        f"/api/v1/assessments/{assessment_id}?module_number=1", headers=stu_headers
    )
    m1_q = m1_det.json()["questions"][0]["id"]
    m1_sub = await client.post(
        f"/api/v1/assessments/{assessment_id}/submit",
        headers=stu_headers,
        json={"answers": {m1_q: "Leader election & log replication"}, "module_number": 1},
    )
    assert m1_sub.status_code == 200
    assert m1_sub.json()["passed"] is True
    assert m1_sub.json()["certificate"] is None

    m2_det = await client.get(
        f"/api/v1/assessments/{assessment_id}?module_number=2", headers=stu_headers
    )
    m2_q = m2_det.json()["questions"][0]["id"]
    m2_sub = await client.post(
        f"/api/v1/assessments/{assessment_id}/submit",
        headers=stu_headers,
        json={"answers": {m2_q: "Consistency vs Availability"}, "module_number": 2},
    )
    assert m2_sub.status_code == 200
    cert_summary = m2_sub.json()["certificate"]
    assert cert_summary is not None
    cert_id = cert_summary["certificate_id"]
    assert cert_summary["issuer"] == "SKILLVISTA AI \u2013 ASSESSMENT BOARD"
    assert cert_summary["score_percent"] == 100.0

    # 4. Prevent duplicate issuance on retake
    m2_retake = await client.post(
        f"/api/v1/assessments/{assessment_id}/submit",
        headers=stu_headers,
        json={"answers": {m2_q: "CPU vs RAM"}, "module_number": 2},
    )
    assert m2_retake.status_code == 200
    count_rows = (
        await db_session.execute(
            select(func.count(IssuedCertificate.id)).where(
                IssuedCertificate.certificate_id == cert_id
            )
        )
    ).scalar_one()
    assert count_rows == 1

    # 5. Download PDF and inspect landscape format, issuing authority, QR & hashes
    dl_res = await client.get(
        f"/api/v1/certificates/{cert_id}/download",
        headers=stu_headers,
    )
    assert dl_res.status_code == 200
    assert dl_res.headers["content-type"] == "application/pdf"
    pdf_bytes = dl_res.content

    reader = PdfReader(io.BytesIO(pdf_bytes))
    assert len(reader.pages) == 1
    page = reader.pages[0]
    assert float(page.mediabox.width) > float(page.mediabox.height)  # Landscape
    pdf_text = page.extract_text() or ""
    assert "CERTIFICATE OF ACHIEVEMENT" in pdf_text
    assert "SKILLVISTA AI" in pdf_text
    assert "ASSESSMENT BOARD" in pdf_text
    assert "Koyyada Abhinav" in pdf_text
    assert "Distributed Systems Mastery Exam" in pdf_text
    assert "100.0%" in pdf_text
    assert cert_id in pdf_text
    assert f"/verify/{cert_id}" in pdf_text
    assert "SCAN QR TO VERIFY" not in pdf_text

    # 6. Public verification endpoint & public key endpoint (never exposes private key)
    pub_res = await client.get("/api/v1/certificates/public-key")
    assert pub_res.status_code == 200
    assert "PRIVATE KEY" not in pub_res.text
    assert "BEGIN PUBLIC KEY" in pub_res.json()["public_key_pem"]

    ver_ok = await client.get(f"/api/v1/certificates/verify/{cert_id}")
    assert ver_ok.status_code == 200
    v_data = ver_ok.json()
    assert v_data["found"] is True
    assert v_data["status"] == "valid"
    assert v_data["signature_valid"] is True
    assert v_data["document_hash_valid"] is True
    assert v_data["tampered"] is False
    assert v_data["student_name"] == "Koyyada Abhinav"
    assert v_data["issuing_authority"] == "SKILLVISTA AI \u2013 ASSESSMENT BOARD"

    # 7. PDF integrity verification (exact vs tampered PDF)
    pdf_ok = await client.post(
        "/api/v1/certificates/verify-pdf",
        data={"certificate_id": cert_id},
        files={"file": ("cert.pdf", pdf_bytes, "application/pdf")},
    )
    assert pdf_ok.status_code == 200
    assert pdf_ok.json()["status"] == "valid"
    assert pdf_ok.json()["document_hash_valid"] is True

    pdf_tampered = await client.post(
        "/api/v1/certificates/verify-pdf",
        data={"certificate_id": cert_id},
        files={"file": ("cert.pdf", pdf_bytes + b"\n%tampered", "application/pdf")},
    )
    assert pdf_tampered.status_code == 200
    assert pdf_tampered.json()["status"] == "invalid"
    assert pdf_tampered.json()["tampered"] is True
    assert pdf_tampered.json()["document_hash_valid"] is False

    # Unknown certificate ID
    ver_missing = await client.get("/api/v1/certificates/verify/SV-DOESNOTEXIST")
    assert ver_missing.status_code == 200
    assert ver_missing.json()["found"] is False
    assert ver_missing.json()["status"] == "invalid"

    # 8. Admin revokes certificate with audit reason
    rev_res = await client.post(
        f"/api/v1/admin/certificates/{cert_id}/revoke",
        headers=admin_headers,
        json={"reason": "Confirmed academic integrity violation during audit"},
    )
    assert rev_res.status_code == 200
    assert rev_res.json()["status"] == "revoked"

    ver_rev = await client.get(f"/api/v1/certificates/verify/{cert_id}")
    assert ver_rev.status_code == 200
    assert ver_rev.json()["status"] == "revoked"
    assert "academic integrity" in ver_rev.json()["revocation_reason"]

    # Downloading revoked certificate is blocked
    rev_dl = await client.get(
        f"/api/v1/certificates/{cert_id}/download",
        headers=stu_headers,
    )
    assert rev_dl.status_code == 403

    # Audit history preserves complete lifecycle
    audit_res = await client.get(
        f"/api/v1/admin/certificates/{cert_id}/audit",
        headers=admin_headers,
    )
    assert audit_res.status_code == 200
    events = {item["event_type"] for item in audit_res.json()}
    assert {"issued", "downloaded", "verified_valid", "tamper_detected", "revoked", "verified_revoked"} <= events

    # 9. DB content tampering detection (modifying stored score invalidates Ed25519 signature)
    rec = (
        await db_session.execute(
            select(IssuedCertificate).where(IssuedCertificate.certificate_id == cert_id)
        )
    ).scalar_one()
    rec.verified_score = 42.0
    await db_session.commit()

    ver_tampered_db = await client.get(f"/api/v1/certificates/verify/{cert_id}")
    assert ver_tampered_db.status_code == 200
    assert ver_tampered_db.json()["status"] == "invalid"
    assert ver_tampered_db.json()["signature_valid"] is False
    assert ver_tampered_db.json()["tampered"] is True
