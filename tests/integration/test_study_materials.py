"""Integration tests for PDF Study Material Management, Security, Authorization, Downloads, and Stats."""

import pytest
from httpx import AsyncClient


def _make_minimal_pdf(text: str = "SkillVista Study Material") -> bytes:
    stream = f"BT /F1 12 Tf 40 720 Td ({text}) Tj ET".encode("latin-1")
    objs = [
        b"1 0 obj << /Type /Catalog /Pages 2 0 R >> endobj\n",
        b"2 0 obj << /Type /Pages /Kids [3 0 R] /Count 1 >> endobj\n",
        b"3 0 obj << /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >> endobj\n",
        b"4 0 obj << /Type /Font /Subtype /Type1 /BaseFont /Helvetica >> endobj\n",
        f"5 0 obj << /Length {len(stream)} >>\nstream\n".encode("latin-1") + stream + b"\nendstream endobj\n",
    ]
    out = bytearray(b"%PDF-1.4\n")
    offsets = [0]
    for obj in objs:
        offsets.append(len(out))
        out.extend(obj)
    xref = len(out)
    out.extend(f"xref\n0 {len(objs) + 1}\n0000000000 65535 f \n".encode("latin-1"))
    for off in offsets[1:]:
        out.extend(f"{off:010d} 00000 n \n".encode("latin-1"))
    out.extend(f"trailer << /Size {len(objs) + 1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n".encode("latin-1"))
    return bytes(out)


def _make_minimal_png() -> bytes:
    return b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01\x08\x02\x00\x00\x00\x90wS\xde\x00\x00\x00\x0cIDATx\x9cc```\x00\x00\x00\x04\x00\x01\xf6\x178U\x00\x00\x00\x00IEND\xaeB`\x82"


@pytest.mark.asyncio
async def test_study_materials_security_upload_preview_download_and_stats(client: AsyncClient):
    # 1. Login Admin and Register Student
    admin_login = await client.post(
        "/api/v1/auth/login",
        json={"email": "admin@example.com", "password": "AdminPass123!"},
    )
    assert admin_login.status_code == 200
    admin_headers = {"Authorization": f"Bearer {admin_login.json()['access_token']}"}

    stu_reg = await client.post(
        "/api/v1/auth/register",
        json={
            "email": "pdf_reader@example.com",
            "password": "Password123!",
            "full_name": "PDF Student",
        },
    )
    assert stu_reg.status_code == 201
    stu_headers = {"Authorization": f"Bearer {stu_reg.json()['access_token']}"}

    # 2. Admin creates Subject and Category
    subj_res = await client.post(
        "/api/v1/study-materials/subjects",
        headers=admin_headers,
        json={"name": "Distributed Systems", "code": "CS401", "semester_hint": "Semester 5"},
    )
    assert subj_res.status_code == 201
    subject_id = subj_res.json()["id"]

    cat_res = await client.post(
        "/api/v1/study-materials/categories",
        headers=admin_headers,
        json={"name": "Architecture Notes", "color_tag": "purple"},
    )
    assert cat_res.status_code == 201
    category_id = cat_res.json()["id"]

    valid_pdf = _make_minimal_pdf("Raft Consensus Notes")
    valid_png = _make_minimal_png()

    # 3. Student cannot upload study materials (RBAC)
    forbidden_upload = await client.post(
        "/api/v1/study-materials",
        headers=stu_headers,
        data={
            "title": "Unauthorized PDF",
            "description": "Should be rejected",
            "subject_id": subject_id,
            "category_id": category_id,
            "topic": "Security",
            "academic_year": "2026-2027",
            "semester": "Semester 5",
        },
        files={"file": ("notes.pdf", valid_pdf, "application/pdf")},
    )
    assert forbidden_upload.status_code == 403

    # 4. Reject forged script disguised as .pdf
    forged_upload = await client.post(
        "/api/v1/study-materials",
        headers=admin_headers,
        data={
            "title": "Malicious File",
            "description": "Disguised HTML script",
            "subject_id": subject_id,
            "category_id": category_id,
            "topic": "XSS",
            "academic_year": "2026-2027",
            "semester": "Semester 5",
        },
        files={"file": ("evil.pdf", b"<script>alert('xss')</script>", "application/pdf")},
    )
    assert forged_upload.status_code == 400

    # 5. Admin uploads valid PDF + PNG thumbnail
    upload_res = await client.post(
        "/api/v1/study-materials",
        headers=admin_headers,
        data={
            "title": "Raft Consensus Study Pack",
            "description": "Leader election, log replication, and safety proofs.",
            "subject_id": subject_id,
            "category_id": category_id,
            "topic": "Consensus",
            "academic_year": "2026-2027",
            "semester": "Semester 5",
            "is_published": "true",
            "can_download": "true",
        },
        files={
            "file": ("raft_notes.pdf", valid_pdf, "application/pdf"),
            "thumbnail": ("cover.png", valid_png, "image/png"),
        },
    )
    assert upload_res.status_code == 201
    mat = upload_res.json()
    mat_id = mat["id"]
    assert mat["has_thumbnail"] is True
    assert mat["file_size_bytes"] == len(valid_pdf)
    assert "stored_file_name" not in mat
    assert "storage" not in str(mat).lower()

    # 6. Student search, filter, thumbnail, preview, and offline download
    search_res = await client.get(
        "/api/v1/study-materials",
        headers=stu_headers,
        params={"q": "Consensus", "semester": "Semester 5", "category_id": category_id},
    )
    assert search_res.status_code == 200
    assert len(search_res.json()) == 1

    thumb_res = await client.get(f"/api/v1/study-materials/{mat_id}/thumbnail", headers=stu_headers)
    assert thumb_res.status_code == 200
    assert thumb_res.headers["content-type"].startswith("image/png")

    prev_res = await client.get(f"/api/v1/study-materials/{mat_id}/preview", headers=stu_headers)
    assert prev_res.status_code == 200
    assert prev_res.headers["content-type"] == "application/pdf"
    assert prev_res.content.startswith(b"%PDF-")

    dl_res = await client.get(
        f"/api/v1/study-materials/{mat_id}/download",
        headers=stu_headers,
        params={"mode": "offline"},
    )
    assert dl_res.status_code == 200
    assert dl_res.content.startswith(b"%PDF-")

    # 7. Unpublishing hides material from student listing, preview, and download
    unpub_res = await client.post(
        f"/api/v1/study-materials/{mat_id}/publish",
        headers=admin_headers,
        json={"is_published": False},
    )
    assert unpub_res.status_code == 200
    assert unpub_res.json()["is_published"] is False

    stu_list_hidden = await client.get("/api/v1/study-materials", headers=stu_headers)
    assert all(item["id"] != mat_id for item in stu_list_hidden.json())
    assert (
        await client.get(f"/api/v1/study-materials/{mat_id}/download", headers=stu_headers)
    ).status_code == 403

    # 8. Republish with view-only permission (can_download=False)
    repub_res = await client.patch(
        f"/api/v1/study-materials/{mat_id}",
        headers=admin_headers,
        json={
            "title": "Raft Consensus v2",
            "is_published": True,
            "can_download": False,
        },
    )
    assert repub_res.status_code == 200
    assert repub_res.json()["title"] == "Raft Consensus v2"
    assert (
        await client.get(f"/api/v1/study-materials/{mat_id}/preview", headers=stu_headers)
    ).status_code == 200
    assert (
        await client.get(f"/api/v1/study-materials/{mat_id}/download", headers=stu_headers)
    ).status_code == 403

    # 9. Replace PDF file & verify stats + student download history + delete cleanup
    replacement_pdf = _make_minimal_pdf("Updated Raft Consensus Pack v2")
    rep_res = await client.put(
        f"/api/v1/study-materials/{mat_id}/replace",
        headers=admin_headers,
        files={"file": ("raft_v2.pdf", replacement_pdf, "application/pdf")},
    )
    assert rep_res.status_code == 200
    assert rep_res.json()["file_size_bytes"] == len(replacement_pdf)

    stats_res = await client.get("/api/v1/study-materials/stats/overview", headers=admin_headers)
    assert stats_res.status_code == 200
    stats = stats_res.json()
    assert stats["total_offline_saves"] >= 1
    assert stats["total_previews"] >= 2
    assert stats["unique_downloaders"] == 1

    my_dl_res = await client.get("/api/v1/study-materials/downloads/me", headers=stu_headers)
    assert my_dl_res.status_code == 200
    assert len(my_dl_res.json()) >= 2

    del_res = await client.delete(f"/api/v1/study-materials/{mat_id}", headers=admin_headers)
    assert del_res.status_code == 204
    assert (
        await client.get(f"/api/v1/study-materials/{mat_id}", headers=admin_headers)
    ).status_code == 404
