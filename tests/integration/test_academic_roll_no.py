"""Integration tests for Academic No / Roll Number validation, locking, and registry verification."""

import pytest
from httpx import AsyncClient


async def _register_and_headers(client: AsyncClient, email: str, name: str) -> tuple[dict, str]:
    reg = await client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "password": "Password123!",
            "full_name": name,
            "university": "Kamala Institute",
            "degree": "B.Tech",
            "major": "CSE",
        },
    )
    assert reg.status_code == 201
    data = reg.json()
    return {"Authorization": f"Bearer {data['access_token']}"}, data["user"]["id"]


@pytest.mark.asyncio
async def test_academic_roll_no_validation_verify_duplicate_and_admin_lock(client: AsyncClient):
    admin_login = await client.post(
        "/api/v1/auth/login",
        json={"email": "admin@example.com", "password": "AdminPass123!"},
    )
    assert admin_login.status_code == 200
    admin_headers = {"Authorization": f"Bearer {admin_login.json()['access_token']}"}
    s1_headers, s1_user_id = await _register_and_headers(
        client, "roll.student1@example.com", "Student Roll One"
    )
    s2_headers, s2_user_id = await _register_and_headers(
        client, "roll.student2@example.com", "Student Roll Two"
    )

    # 1. Invalid formats & dummy roll numbers should be rejected clearly as Wrong Roll Number
    for bad_roll in ["123", "abcdef", "000000", "123456", "22281A 0501", "AB@1234"]:
        bad_res = await client.put(
            "/api/v1/students/me/profile",
            headers=s1_headers,
            json={"academic_no": bad_roll},
        )
        assert bad_res.status_code == 400, f"Expected 400 for {bad_roll}, got {bad_res.status_code}"
        assert "Wrong Roll Number" in bad_res.json()["detail"]

    # 2. Valid Academic No saves, normalizes to uppercase, and locks automatically
    ok_res = await client.put(
        "/api/v1/students/me/profile",
        headers=s1_headers,
        json={"academic_no": "22281a0501"},
    )
    assert ok_res.status_code == 200
    assert ok_res.json()["academic_no"] == "22281A0501"
    assert ok_res.json()["academic_no_locked"] is True

    # Student 1 changing saved Roll No to a different/wrong one via Save Profile is blocked
    overwrite_err = await client.put(
        "/api/v1/students/me/profile",
        headers=s1_headers,
        json={"academic_no": "22281A0999"},
    )
    assert overwrite_err.status_code == 400
    assert "Wrong Roll Number" in overwrite_err.json()["detail"]

    # Student 1 saving other profile fields while keeping same Roll No succeeds
    keep_res = await client.put(
        "/api/v1/students/me/profile",
        headers=s1_headers,
        json={"academic_no": "22281A0501", "cgpa": 8.7},
    )
    assert keep_res.status_code == 200
    assert keep_res.json()["academic_no"] == "22281A0501"
    assert keep_res.json()["cgpa"] == 8.7

    # 3. Verify endpoint passes on exact Roll No and warns on wrong Roll No
    ver_ok = await client.post(
        "/api/v1/students/me/verify-academic-no",
        headers=s1_headers,
        json={"academic_no": "22281A0501"},
    )
    assert ver_ok.status_code == 200
    assert ver_ok.json()["verified"] is True

    ver_wrong = await client.post(
        "/api/v1/students/me/verify-academic-no",
        headers=s1_headers,
        json={"academic_no": "22281A0999"},
    )
    assert ver_wrong.status_code == 400
    assert "Wrong Roll Number" in ver_wrong.json()["detail"]

    # 4. Duplicate Roll No cannot be claimed by another student
    dup_res = await client.put(
        "/api/v1/students/me/profile",
        headers=s2_headers,
        json={"academic_no": "22281A0501"},
    )
    assert dup_res.status_code == 409
    assert "Wrong Roll Number" in dup_res.json()["detail"]

    # 5. Admin assigns & locks official Roll No for student 2
    assign_res = await client.put(
        f"/api/v1/admin/students/{s2_user_id}/academic-no",
        headers=admin_headers,
        json={"expected_academic_no": "22281a0502", "lock": True, "sync_to_profile": False},
    )
    assert assign_res.status_code == 200
    assert assign_res.json()["expected_academic_no"] == "22281A0502"
    assert assign_res.json()["academic_no_locked"] is True

    # Student 2 entering a wrong Roll No is blocked
    mismatch_res = await client.put(
        "/api/v1/students/me/profile",
        headers=s2_headers,
        json={"academic_no": "22281A0599"},
    )
    assert mismatch_res.status_code == 400
    assert "Wrong Roll Number" in mismatch_res.json()["detail"]

    # Student 2 entering matching official Roll No succeeds and becomes verified
    match_res = await client.put(
        "/api/v1/students/me/profile",
        headers=s2_headers,
        json={"academic_no": "22281A0502"},
    )
    assert match_res.status_code == 200
    assert match_res.json()["academic_no"] == "22281A0502"
    assert match_res.json()["academic_no_verified"] is True

    # Student 2 cannot alter locked roll number to a wrong one later
    relock_err = await client.put(
        "/api/v1/students/me/profile",
        headers=s2_headers,
        json={"academic_no": "22281A0555"},
    )
    assert relock_err.status_code == 400
    assert "Wrong Roll Number" in relock_err.json()["detail"]

    # Admin registry listing includes assigned entry and student list shows academic_no
    reg_list = await client.get("/api/v1/admin/roll-registry", headers=admin_headers)
    assert reg_list.status_code == 200
    assert any(r["roll_no"] == "22281A0502" for r in reg_list.json())

    stu_list = await client.get("/api/v1/admin/students", headers=admin_headers)
    assert stu_list.status_code == 200
    s1_row = next(r for r in stu_list.json() if r["user_id"] == s1_user_id)
    assert s1_row["academic_no"] == "22281A0501"
