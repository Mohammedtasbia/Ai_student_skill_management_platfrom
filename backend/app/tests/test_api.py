"""End-to-end integration tests across all 8 platform modules, LangGraph workflow, and ReportLab PDF export."""


def _hdr(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def test_health_and_demo_student(client):
    res = client.get("/api/health")
    assert res.status_code == 200
    assert res.json()["status"] == "healthy"

    login = client.post("/api/auth/login", json={"email": "priya@skillsync.ai", "password": "Student@123"})
    assert login.status_code == 200
    token = login.json()["access_token"]

    dash = client.get("/api/student/dashboard", headers=_hdr(token))
    assert dash.status_code == 200
    body = dash.json()
    assert body["first_name"] == "Priya"
    assert body["total_skills"] >= 8
    assert body["completed_assessments"] >= 1
    assert body["profile_completion"] == 100


def test_full_student_journey_skills_assessment_langgraph_pdf(client):
    reg = client.post(
        "/api/auth/register",
        json={
            "full_name": "Jordan Verma",
            "email": "jordan@skillsync.ai",
            "password": "Password123!",
            "degree": "B.Tech AI & Data Science",
            "target_career_role": "AI/ML Engineer",
        },
    )
    assert reg.status_code == 201
    token = reg.json()["access_token"]
    headers = _hdr(token)

    # New student starts with zero pre-filled/fake skills
    initial_skills = client.get("/api/skills/me", headers=headers)
    assert initial_skills.status_code == 200
    assert initial_skills.json() == []

    # Update profile
    prof = client.put(
        "/api/student/profile",
        headers=headers,
        json={
            "university": "NIT Trichy",
            "cgpa": 9.0,
            "certifications": ["AWS ML Specialty"],
            "projects": [{"title": "Vision Classifier", "description": "PyTorch", "tech_stack": ["Python"]}],
            "interests": ["AI", "Machine Learning", "Python"],
        },
    )
    assert prof.status_code == 200
    assert prof.json()["university"] == "NIT Trichy"

    # Add, update, and delete a skill
    added = client.post(
        "/api/skills/me",
        headers=headers,
        json={"skill_name": "FastAPI & REST APIs", "proficiency_level": 78, "years_experience": 1.0},
    )
    assert added.status_code == 201
    skill_row_id = added.json()["id"]

    updated = client.put(
        f"/api/skills/me/{skill_row_id}",
        headers=headers,
        json={"proficiency_level": 84, "years_experience": 2.0, "category": "Web Development"},
    )
    assert updated.status_code == 200
    assert updated.json()["proficiency_level"] == 84
    assert updated.json()["category"] == "Web Development"
    assert updated.json()["years_experience"] == 2.0

    # Verify downstream AI Skill Gaps synced immediately after skill edit
    synced_gaps = client.get("/api/agents/skill-gaps", headers=headers)
    assert synced_gaps.status_code == 200
    fastapi_gap = next((g for g in synced_gaps.json() if g["skill_name"] == "FastAPI & REST APIs"), None)
    assert fastapi_gap is not None
    assert fastapi_gap["current_level"] == 84

    # Take an interactive assessment
    ass_list = client.get("/api/assessments", headers=headers).json()
    ass_id = ass_list[0]["id"]
    detail = client.get(f"/api/assessments/{ass_id}", headers=headers).json()
    answers = {str(q["id"]): 1 for q in detail["questions"]}
    sub = client.post(f"/api/assessments/{ass_id}/submit", headers=headers, json={"answers": answers})
    assert sub.status_code == 201
    assert sub.json()["total_questions"] == len(detail["questions"])

    # Verify Skill Gap Analysis updated immediately after quiz submission
    post_quiz_gaps = client.get("/api/agents/skill-gaps", headers=headers).json()
    python_gap = next((g for g in post_quiz_gaps if g["skill_name"] == "Python"), None)
    assert python_gap is not None
    assert python_gap["current_level"] > 0

    # Run 7-agent LangGraph workflow
    wf = client.post("/api/agents/run", headers=headers, json={"target_career_role": "AI/ML Engineer"})
    assert wf.status_code == 200
    wf_data = wf.json()
    assert len(wf_data["agents_executed"]) == 7
    assert wf_data["career_recommendations"][0]["match_score"] > 0
    assert len(wf_data["roadmap"]["tasks"]) >= 1

    # Update roadmap task progress
    task_id = wf_data["roadmap"]["tasks"][0]["id"]
    task_upd = client.patch(
        f"/api/agents/roadmap/tasks/{task_id}",
        headers=headers,
        json={"progress_percentage": 60},
    )
    assert task_upd.status_code == 200
    assert task_upd.json()["status"] == "in_progress"

    # Generate report & download ReportLab PDF
    rep = client.post("/api/reports/generate", headers=headers, json={"report_type": "skill_gap"})
    assert rep.status_code == 201
    rep_id = rep.json()["id"]

    pdf = client.get(f"/api/reports/{rep_id}/pdf", headers=headers)
    assert pdf.status_code == 200
    assert pdf.headers["content-type"] == "application/pdf"
    assert pdf.content.startswith(b"%PDF")

    # Delete custom skill works cleanly
    deleted = client.delete(f"/api/skills/me/{skill_row_id}", headers=headers)
    assert deleted.status_code == 204


def test_admin_rbac_and_management(client):
    stu_token = client.post("/api/auth/login", json={"email": "priya@skillsync.ai", "password": "Student@123"}).json()["access_token"]
    assert client.get("/api/admin/analytics", headers=_hdr(stu_token)).status_code == 403

    adm_token = client.post("/api/auth/login", json={"email": "admin@skillsync.ai", "password": "Admin@123"}).json()["access_token"]
    headers = _hdr(adm_token)

    analytics = client.get("/api/admin/analytics", headers=headers)
    assert analytics.status_code == 200
    assert analytics.json()["total_students"] >= 3

    new_skill = client.post(
        "/api/admin/skills",
        headers=headers,
        json={"name": "Kubernetes", "skill_type": "technical", "category": "Cloud & DevOps"},
    )
    assert new_skill.status_code == 201

    new_res = client.post(
        "/api/admin/resources",
        headers=headers,
        json={
            "title": "Kubernetes in Production",
            "provider": "CNCF",
            "skill_name": "Kubernetes",
            "resource_type": "Course",
            "difficulty": "Intermediate",
            "estimated_hours": 15,
        },
    )
    assert new_res.status_code == 201
