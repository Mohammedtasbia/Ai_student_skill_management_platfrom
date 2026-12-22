"""End-to-end API integration tests covering Auth, RBAC, Assessments, AI, Roadmaps, Reports, and Admin."""

import io
import zipfile
from unittest.mock import patch

import pytest


@pytest.mark.asyncio
async def test_full_student_and_admin_lifecycle(client):
    # 1. Register Student
    reg_res = await client.post(
        "/api/v1/auth/register",
        json={
            "email": "student1@example.com",
            "password": "Password123!",
            "full_name": "Student One",
            "university": "Tech University",
            "major": "Computer Science",
            "graduation_year": 2027,
        },
    )
    assert reg_res.status_code == 201
    stu_tokens = reg_res.json()
    stu_headers = {"Authorization": f"Bearer {stu_tokens['access_token']}"}
    assert stu_tokens["user"]["role"] == "student"
    assert stu_tokens["user"]["is_demo"] is False

    # 2. Student cannot access Admin endpoint (RBAC check)
    forbidden_res = await client.get("/api/v1/admin/overview", headers=stu_headers)
    assert forbidden_res.status_code == 403

    # 2b. Forgot Password & Reset Password Flow
    fp_res = await client.post(
        "/api/v1/auth/forgot-password",
        json={"email": "student1@example.com"},
    )
    assert fp_res.status_code == 200
    reset_token = fp_res.json()["reset_token"]
    assert reset_token is not None

    rp_res = await client.post(
        "/api/v1/auth/reset-password",
        json={"token": reset_token, "new_password": "NewPassword123!"},
    )
    assert rp_res.status_code == 200

    relogin_res = await client.post(
        "/api/v1/auth/login",
        json={"email": "student1@example.com", "password": "NewPassword123!"},
    )
    assert relogin_res.status_code == 200

    # 3. Update Profile & Add Academic Record
    prof_res = await client.put(
        "/api/v1/students/me/profile",
        headers=stu_headers,
        json={
            "cgpa": 8.9,
            "career_goal": "Python Backend Developer",
            "interests": ["APIs", "Python"],
            "certifications": ["AWS Cloud Practitioner"],
            "projects": [{"title": "Skill Tracker", "summary": "FastAPI + React app"}],
        },
    )
    assert prof_res.status_code == 200
    assert prof_res.json()["cgpa"] == 8.9
    assert prof_res.json()["certifications"][0]["title"] == "AWS Cloud Practitioner"
    assert prof_res.json()["projects"][0]["title"] == "Skill Tracker"

    # Upload & retrieve a certificate file
    up_res = await client.post(
        "/api/v1/students/me/certifications/upload",
        headers=stu_headers,
        data={"title": "Python Mastery Cert", "issuer": "SkillVista"},
        files={"file": ("python_cert.pdf", b"%PDF-1.4 sample cert", "application/pdf")},
    )
    assert up_res.status_code == 201
    uploaded_entry = next(c for c in up_res.json()["certifications"] if c["title"] == "Python Mastery Cert")
    assert uploaded_entry["stored_file"] != ""

    dl_res = await client.get(
        f"/api/v1/students/me/certifications/files/{uploaded_entry['stored_file']}",
        headers=stu_headers,
    )
    assert dl_res.status_code == 200
    assert b"%PDF-1.4" in dl_res.content

    acad_res = await client.post(
        "/api/v1/students/me/academics",
        headers=stu_headers,
        json={
            "course_code": "CS302",
            "course_name": "Database Systems",
            "semester": "Sem 5",
            "grade": "A",
            "credits": 4.0,
            "score_percent": 90.0,
        },
    )
    assert acad_res.status_code == 201

    # 4. List & Submit Skill Assessment
    list_assess = await client.get("/api/v1/assessments", headers=stu_headers)
    assert list_assess.status_code == 200
    assessment_id = list_assess.json()[0]["id"]

    detail_res = await client.get(f"/api/v1/assessments/{assessment_id}", headers=stu_headers)
    questions = detail_res.json()["questions"]
    # Answer both questions correctly ("4" and "def")
    answers = {questions[0]["id"]: "4", questions[1]["id"]: "def"}
    submit_res = await client.post(
        f"/api/v1/assessments/{assessment_id}/submit",
        headers=stu_headers,
        json={"answers": answers},
    )
    assert submit_res.status_code == 200
    assert submit_res.json()["score_percent"] == 100.0
    assert submit_res.json()["passed"] is True

    # Manual skill percentage editing must be blocked
    locked_skills_res = await client.put(
        "/api/v1/students/me/skills",
        headers=stu_headers,
        json={"skills": []},
    )
    assert locked_skills_res.status_code == 403

    # 5. Career Recommendations & Deterministic Skill Gap
    rec_res = await client.get("/api/v1/careers/recommendations/me", headers=stu_headers)
    assert rec_res.status_code == 200
    career_id = rec_res.json()[0]["career_id"]
    gap_res = await client.get(f"/api/v1/careers/{career_id}/gap", headers=stu_headers)
    assert gap_res.status_code == 200
    assert gap_res.json()["readiness_score"] > 0

    # 6. Trigger AI Analysis (with Ollama connection mocked cleanly to test DB persistence)
    with patch("ai_engine.agents.base.build_ollama_llm", side_effect=ConnectionError("No local Ollama in CI")):
        ai_res = await client.post(
            "/api/v1/ai/analyze",
            headers=stu_headers,
            json={"target_career_id": career_id},
        )
    assert ai_res.status_code == 201
    assert ai_res.json()["skill_analysis_output"] is not None

    # 7. Generate Learning Roadmap & Update Progress
    rm_res = await client.post(
        "/api/v1/roadmaps/generate",
        headers=stu_headers,
        json={"target_career_id": career_id},
    )
    assert rm_res.status_code == 201
    item_id = rm_res.json()["items"][0]["id"]

    open_res = await client.post(
        f"/api/v1/roadmaps/items/{item_id}/open",
        headers=stu_headers,
    )
    assert open_res.status_code == 200
    assert open_res.json()["status"] == "in_progress"
    assert open_res.json()["progress_percent"] == 50

    # Passing the Python assessment auto-completes the Python-linked roadmap item
    re_submit = await client.post(
        f"/api/v1/assessments/{assessment_id}/submit",
        headers=stu_headers,
        json={"answers": answers},
    )
    assert re_submit.status_code == 200
    rm_list = await client.get("/api/v1/roadmaps/me", headers=stu_headers)
    assert rm_list.json()[0]["items"][0]["status"] == "completed"
    assert rm_list.json()[0]["items"][0]["progress_percent"] == 100

    # 7b. Learning Goal CRUD, Overview chart data, Activity logs & Account isolation
    goal_res = await client.post(
        "/api/v1/progress/goals",
        headers=stu_headers,
        json={"title": "Master Python Programming", "target_date": "2027-04-01", "priority": "high"},
    )
    assert goal_res.status_code == 201
    assert goal_res.json()["progress_percent"] == 100
    assert goal_res.json()["priority"] == "high"
    assert goal_res.json()["target_date"] == "2027-04-01"
    goal_id = goal_res.json()["id"]

    goals_list = await client.get("/api/v1/progress/goals", headers=stu_headers)
    assert goals_list.status_code == 200
    assert len(goals_list.json()) == 1

    manual_patch = await client.patch(
        f"/api/v1/progress/goals/{goal_id}",
        headers=stu_headers,
        json={"progress_percent": 50},
    )
    assert manual_patch.status_code == 403

    edit_patch = await client.patch(
        f"/api/v1/progress/goals/{goal_id}",
        headers=stu_headers,
        json={
            "title": "Complete Python & Async Architecture",
            "priority": "medium",
            "target_date": "2027-05-15",
            "status": "completed",
        },
    )
    assert edit_patch.status_code == 200
    assert edit_patch.json()["title"] == "Complete Python & Async Architecture"
    assert edit_patch.json()["priority"] == "medium"
    assert edit_patch.json()["status"] == "completed"

    overview_res = await client.get("/api/v1/progress/overview", headers=stu_headers)
    assert overview_res.status_code == 200
    ov = overview_res.json()
    assert ov["total_goals"] == 1
    assert ov["completed_goals"] == 1
    assert ov["total_assessments"] == 2
    assert ov["avg_assessment_score"] == 100.0
    assert len(ov["trend_points"]) >= 2

    act_res = await client.get("/api/v1/progress/activity", headers=stu_headers)
    assert act_res.status_code == 200
    assert any("learning goal" in a["description"].lower() for a in act_res.json())

    # Switching between student accounts: Student 2 has isolated goals & overview
    reg2_res = await client.post(
        "/api/v1/auth/register",
        json={
            "email": "student2@example.com",
            "password": "Password123!",
            "full_name": "Student Two",
        },
    )
    assert reg2_res.status_code == 201
    stu2_headers = {"Authorization": f"Bearer {reg2_res.json()['access_token']}"}
    stu2_goals = await client.get("/api/v1/progress/goals", headers=stu2_headers)
    assert stu2_goals.status_code == 200
    assert stu2_goals.json() == []
    stu2_overview = await client.get("/api/v1/progress/overview", headers=stu2_headers)
    assert stu2_overview.status_code == 200
    assert stu2_overview.json()["total_assessments"] == 0
    assert stu2_overview.json()["trend_points"] == []
    cross_del = await client.delete(f"/api/v1/progress/goals/{goal_id}", headers=stu2_headers)
    assert cross_del.status_code == 404

    del_goal_res = await client.delete(f"/api/v1/progress/goals/{goal_id}", headers=stu_headers)
    assert del_goal_res.status_code == 204
    after_del = await client.get("/api/v1/progress/goals", headers=stu_headers)
    assert after_del.json() == []

    # 8. Student Report & CSV Export
    rep_res = await client.get("/api/v1/reports/student/summary", headers=stu_headers)
    assert rep_res.status_code == 200
    assert rep_res.json()["assessments_passed"] == 2

    csv_res = await client.get("/api/v1/reports/student/export?format=csv", headers=stu_headers)
    assert csv_res.status_code == 200
    assert "Student One" in csv_res.text

    # 9. Admin Login & Analytics Check
    admin_login = await client.post(
        "/api/v1/auth/login",
        json={"email": "admin@example.com", "password": "AdminPass123!"},
    )
    assert admin_login.status_code == 200
    admin_headers = {"Authorization": f"Bearer {admin_login.json()['access_token']}"}

    ov_res = await client.get("/api/v1/admin/overview", headers=admin_headers)
    assert ov_res.status_code == 200
    assert ov_res.json()["total_students"] == 2
    assert ov_res.json()["real_students"] == 2

    ana_res = await client.get("/api/v1/admin/analytics", headers=admin_headers)
    assert ana_res.status_code == 200
    assert ana_res.json()["assessment_pass_rate"] == 100.0

    # 10. Admin Create & Update Career and Resource
    new_career = await client.post(
        "/api/v1/admin/careers",
        headers=admin_headers,
        json={
            "title": "MLOps Engineer",
            "domain": "AI Infrastructure",
            "description": "Deploy and monitor ML models reliably in production.",
            "requirements": [],
        },
    )
    assert new_career.status_code == 201
    new_career_id = new_career.json()["id"]

    upd_career = await client.put(
        f"/api/v1/admin/careers/{new_career_id}",
        headers=admin_headers,
        json={
            "title": "MLOps Engineer",
            "domain": "Cloud & AI Infrastructure",
            "description": "Deploy, scale, and monitor ML models in production.",
            "requirements": [],
        },
    )
    assert upd_career.status_code == 200
    assert upd_career.json()["domain"] == "Cloud & AI Infrastructure"

    new_res = await client.post(
        "/api/v1/admin/resources",
        headers=admin_headers,
        json={
            "title": "Docker for ML Engineers",
            "resource_type": "course",
            "provider": "SkillVista",
            "url": "https://docs.docker.com/",
            "youtube_url": "https://www.youtube.com/watch?v=3c-iBn73dDE",
            "difficulty": "intermediate",
            "duration_hours": 8,
            "description": "Containerize Python ML services and pipelines.",
            "skill_ids": [],
        },
    )
    assert new_res.status_code == 201
    assert new_res.json()["youtube_url"] == "https://www.youtube.com/watch?v=3c-iBn73dDE"
    new_res_id = new_res.json()["id"]

    upd_res = await client.put(
        f"/api/v1/admin/resources/{new_res_id}",
        headers=admin_headers,
        json={
            "title": "Docker & FastAPI for ML",
            "resource_type": "project",
            "provider": "SkillVista",
            "url": "https://docs.docker.com/",
            "youtube_url": "https://www.youtube.com/watch?v=iukOehU5aF4",
            "difficulty": "advanced",
            "duration_hours": 10,
            "description": "Containerize and ship Python ML services with FastAPI.",
            "skill_ids": [],
        },
    )
    assert upd_res.status_code == 200
    assert upd_res.json()["title"] == "Docker & FastAPI for ML"
    assert upd_res.json()["youtube_url"] == "https://www.youtube.com/watch?v=iukOehU5aF4"


@pytest.mark.asyncio
async def test_resume_upload_and_recommendations(client):
    reg_res = await client.post(
        "/api/v1/auth/register",
        json={
            "email": "resume_student@example.com",
            "password": "Password123!",
            "full_name": "Resume Tester",
            "university": "Tech University",
            "major": "Computer Science",
            "graduation_year": 2027,
        },
    )
    assert reg_res.status_code == 201
    headers = {"Authorization": f"Bearer {reg_res.json()['access_token']}"}

    # Unsupported file type returns 400
    bad_res = await client.post(
        "/api/v1/students/me/resume/upload",
        headers=headers,
        files={"file": ("resume.exe", b"binary", "application/octet-stream")},
    )
    assert bad_res.status_code == 400

    # Upload a DOCX resume with contact info, summary, skills, experience, projects, education & certs
    docx_buf = io.BytesIO()
    with zipfile.ZipFile(docx_buf, "w") as zf:
        zf.writestr(
            "word/document.xml",
            (
                '<?xml version="1.0" encoding="UTF-8"?>'
                '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
                "<w:body>"
                "<w:p><w:r><w:t>Resume Tester</w:t></w:r></w:p>"
                "<w:p><w:r><w:t>resume_student@example.com | +91 9876543210 | https://github.com/resumetester</w:t></w:r></w:p>"
                "<w:p><w:r><w:t>Summary: Backend developer building scalable FastAPI and AI systems.</w:t></w:r></w:p>"
                "<w:p><w:r><w:t>Skills: Python, FastAPI, SQL, PostgreSQL, Java, Redis</w:t></w:r></w:p>"
                "<w:p><w:r><w:t>Interests: Backend Engineering, Generative AI</w:t></w:r></w:p>"
                "<w:p><w:r><w:t>Experience</w:t></w:r></w:p>"
                "<w:p><w:r><w:t>Backend Intern at CloudScale - Reduced API latency by 35%</w:t></w:r></w:p>"
                "<w:p><w:r><w:t>Projects</w:t></w:r></w:p>"
                "<w:p><w:r><w:t>AI Skill Matcher: Semantic resume parser using Python and FastAPI</w:t></w:r></w:p>"
                "<w:p><w:r><w:t>Education</w:t></w:r></w:p>"
                "<w:p><w:r><w:t>B.Tech Computer Science, Tech University (CGPA 8.9)</w:t></w:r></w:p>"
                "<w:p><w:r><w:t>Certifications</w:t></w:r></w:p>"
                "<w:p><w:r><w:t>AWS Certified Developer Associate</w:t></w:r></w:p>"
                "</w:body></w:document>"
            ),
        )
    docx_buf.seek(0)

    up_res = await client.post(
        "/api/v1/students/me/resume/upload",
        headers=headers,
        data={"apply_to_profile": "false"},
        files={
            "file": (
                "tester_resume.docx",
                docx_buf.getvalue(),
                "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            )
        },
    )
    assert up_res.status_code == 201
    body = up_res.json()
    resume = body["resume"]
    assert resume is not None
    assert resume["file_name"] == "tester_resume.docx"
    assert resume["candidate_info"]["email"] == "resume_student@example.com"
    assert "https://github.com/resumetester" in resume["candidate_info"]["links"]
    assert resume["completeness_score"] >= 80
    detected_skill_names = {s["skill_name"] for s in resume["detected_skills"]}
    assert "Python" in detected_skill_names
    assert "Java" in resume["additional_skills"]
    assert len(resume["experience"]) == 1
    assert resume["extracted_projects"][0]["title"] == "AI Skill Matcher"
    assert len(resume["education"]) == 1
    assert "AWS Certified Developer Associate" in resume["extracted_certifications"]
    assert len(resume["recommended_careers"]) >= 1
    assert len(resume["recommended_assessments"]) >= 1
    assert any(c["title"] == "FastAPI Production Guide" for c in resume["recommended_courses"])

    # Sync extracted fields from resume into profile on demand
    sync_res = await client.post(
        "/api/v1/students/me/resume/sync",
        headers=headers,
        json={
            "sync_interests": True,
            "sync_projects": True,
            "sync_certifications": True,
            "sync_career_goal": True,
            "sync_bio": True,
        },
    )
    assert sync_res.status_code == 200
    synced_body = sync_res.json()
    assert synced_body["career_goal"] == "Python Backend Developer"
    assert any(p["title"] == "AI Skill Matcher" for p in synced_body["projects"])
    assert any(c["title"] == "AWS Certified Developer Associate" for c in synced_body["certifications"])

    # Refresh recommendations endpoint works
    rec_res = await client.get("/api/v1/students/me/resume/recommendations", headers=headers)
    assert rec_res.status_code == 200
    assert rec_res.json()["suggested_career_goal"] == "Python Backend Developer"

    # Download resume file
    dl_res = await client.get("/api/v1/students/me/resume/file", headers=headers)
    assert dl_res.status_code == 200
    assert len(dl_res.content) > 0

    # Delete resume clears resume insights
    del_res = await client.delete("/api/v1/students/me/resume", headers=headers)
    assert del_res.status_code == 200
    assert del_res.json()["resume"] is None


@pytest.mark.asyncio
async def test_gemini_api_key_routing(monkeypatch):
    from unittest.mock import AsyncMock

    from pydantic import BaseModel

    from ai_engine.agents.base import invoke_structured_agent
    from ai_engine.config import get_ai_config

    class SampleOut(BaseModel):
        summary: str

    get_ai_config.cache_clear()
    monkeypatch.setenv("LLM_PROVIDER", "auto")
    monkeypatch.setenv("GEMINI_API_KEY", "test-gemini-key-123")
    monkeypatch.setenv("GEMINI_MODEL", "gemini-2.5-flash")

    cfg = get_ai_config()
    assert cfg.active_provider == "gemini"
    assert cfg.active_model == "gemini-2.5-flash"

    class DummyResp:
        status_code = 200

        def json(self):
            return {
                "candidates": [
                    {"content": {"parts": [{"text": '{"summary": "Gemini verified"}'}]}}
                ]
            }

    mock_post = AsyncMock(return_value=DummyResp())
    with patch("ai_engine.agents.base.httpx.AsyncClient.post", mock_post):
        out, err = await invoke_structured_agent("Return JSON", SampleOut)

    assert err is None
    assert out is not None
    assert out.summary == "Gemini verified"
    assert mock_post.call_args.kwargs["headers"]["x-goog-api-key"] == "test-gemini-key-123"
    get_ai_config.cache_clear()


@pytest.mark.asyncio
async def test_two_module_assessment_gating_and_unlock(client):
    # Admin creates a 2-module assessment with 10 Module 1 Qs + 10 Module 2 Qs
    admin_login = await client.post(
        "/api/v1/auth/login",
        json={"email": "admin@example.com", "password": "AdminPass123!"},
    )
    assert admin_login.status_code == 200
    admin_headers = {"Authorization": f"Bearer {admin_login.json()['access_token']}"}

    skills_res = await client.get("/api/v1/skills", headers=admin_headers)
    assert skills_res.status_code == 200
    skill_id = skills_res.json()[0]["id"]

    questions = []
    for mod in (1, 2):
        for i in range(1, 11):
            questions.append(
                {
                    "question_text": f"Module {mod} Question {i}",
                    "question_type": "mcq",
                    "module_number": mod,
                    "options": ["Wrong A", "Right B", "Wrong C", "Wrong D"],
                    "correct_answer": "Right B",
                    "explanation": f"Explanation M{mod} Q{i}",
                    "weight": 1.0,
                }
            )

    create_res = await client.post(
        "/api/v1/admin/assessments",
        headers=admin_headers,
        json={
            "skill_id": skill_id,
            "title": "Two-Module Mastery Exam",
            "description": "10 questions in Module 1 and 10 in Module 2.",
            "difficulty": "intermediate",
            "duration_minutes": 25,
            "passing_score": 60.0,
            "is_published": True,
            "questions": questions,
        },
    )
    assert create_res.status_code == 201
    assessment_id = create_res.json()["id"]

    # Register student
    reg_res = await client.post(
        "/api/v1/auth/register",
        json={
            "email": "mod_student@example.com",
            "password": "Password123!",
            "full_name": "Module Tester",
            "university": "Tech University",
            "major": "Computer Science",
            "graduation_year": 2027,
        },
    )
    assert reg_res.status_code == 201
    stu_headers = {"Authorization": f"Bearer {reg_res.json()['access_token']}"}

    # Verify summary reports 10 + 10 and Module 2 locked
    list_res = await client.get("/api/v1/assessments", headers=stu_headers)
    assert list_res.status_code == 200
    target = next(a for a in list_res.json() if a["id"] == assessment_id)
    assert target["total_modules"] == 2
    assert target["module_1_question_count"] == 10
    assert target["module_2_question_count"] == 10
    assert target["module_1_passed"] is False
    assert target["module_2_unlocked"] is False

    # Accessing or submitting Module 2 before passing Module 1 is forbidden (403)
    m2_blocked = await client.get(
        f"/api/v1/assessments/{assessment_id}?module_number=2", headers=stu_headers
    )
    assert m2_blocked.status_code == 403

    m2_sub_blocked = await client.post(
        f"/api/v1/assessments/{assessment_id}/submit",
        headers=stu_headers,
        json={"answers": {}, "module_number": 2},
    )
    assert m2_sub_blocked.status_code == 403

    # Fetch Module 1 (10 questions) and fail it first (3/10 = 30%)
    m1_res = await client.get(
        f"/api/v1/assessments/{assessment_id}?module_number=1", headers=stu_headers
    )
    assert m1_res.status_code == 200
    m1_qs = m1_res.json()["questions"]
    assert len(m1_qs) == 10

    fail_answers = {
        q["id"]: ("Right B" if idx < 3 else "Wrong A") for idx, q in enumerate(m1_qs)
    }
    fail_sub = await client.post(
        f"/api/v1/assessments/{assessment_id}/submit",
        headers=stu_headers,
        json={"answers": fail_answers, "module_number": 1},
    )
    assert fail_sub.status_code == 200
    assert fail_sub.json()["score_percent"] == 30.0
    assert fail_sub.json()["passed"] is False
    assert fail_sub.json()["next_module_unlocked"] is False

    m2_still_blocked = await client.get(
        f"/api/v1/assessments/{assessment_id}?module_number=2", headers=stu_headers
    )
    assert m2_still_blocked.status_code == 403

    # Flagged attempt (3 detector violations) cannot pass or unlock Module 2 even with 100% answers
    flagged_sub = await client.post(
        f"/api/v1/assessments/{assessment_id}/submit",
        headers=stu_headers,
        json={
            "answers": {q["id"]: "Right B" for q in m1_qs},
            "module_number": 1,
            "proctor_violations": 3,
            "proctor_events": [
                {"type": "tab_switch"},
                {"type": "window_blur"},
                {"type": "clipboard_blocked"},
            ],
        },
    )
    assert flagged_sub.status_code == 200
    assert flagged_sub.json()["integrity_status"] == "flagged"
    assert flagged_sub.json()["proctor_violations"] == 3
    assert flagged_sub.json()["passed"] is False
    assert flagged_sub.json()["next_module_unlocked"] is False

    # Pass Module 1 (8/10 = 80%) -> Module 2 unlocks
    pass_answers = {
        q["id"]: ("Right B" if idx < 8 else "Wrong A") for idx, q in enumerate(m1_qs)
    }
    pass_sub = await client.post(
        f"/api/v1/assessments/{assessment_id}/submit",
        headers=stu_headers,
        json={"answers": pass_answers, "module_number": 1},
    )
    assert pass_sub.status_code == 200
    assert pass_sub.json()["score_percent"] == 80.0
    assert pass_sub.json()["passed"] is True
    assert pass_sub.json()["next_module_unlocked"] is True
    assert pass_sub.json()["certificate"] is None

    # Certificate download is forbidden before passing Module 2
    cert_blocked = await client.get(
        f"/api/v1/assessments/{assessment_id}/certificate", headers=stu_headers
    )
    assert cert_blocked.status_code == 403

    # Now Module 2 is accessible and returns its 10 questions
    m2_res = await client.get(
        f"/api/v1/assessments/{assessment_id}?module_number=2", headers=stu_headers
    )
    assert m2_res.status_code == 200
    m2_qs = m2_res.json()["questions"]
    assert len(m2_qs) == 10
    assert all(q["module_number"] == 2 for q in m2_qs)

    m2_sub = await client.post(
        f"/api/v1/assessments/{assessment_id}/submit",
        headers=stu_headers,
        json={"answers": {q["id"]: "Right B" for q in m2_qs}, "module_number": 2},
    )
    assert m2_sub.status_code == 200
    assert m2_sub.json()["module_number"] == 2
    assert m2_sub.json()["score_percent"] == 100.0
    assert m2_sub.json()["passed"] is True
    cert_info = m2_sub.json()["certificate"]
    assert cert_info is not None
    assert cert_info["score_percent"] == 90.0
    assert cert_info["certificate_id"].startswith("SV-")

    # Certificate saved automatically to student profile certifications
    prof_after = await client.get("/api/v1/students/me/profile", headers=stu_headers)
    assert prof_after.status_code == 200
    assert any(
        c.get("certificate_id") == cert_info["certificate_id"]
        for c in prof_after.json()["certifications"]
    )

    # Download generated PDF certificate and verify valid PDF content via pypdf
    from pypdf import PdfReader

    cert_dl = await client.get(
        f"/api/v1/assessments/{assessment_id}/certificate", headers=stu_headers
    )
    assert cert_dl.status_code == 200
    assert cert_dl.headers["content-type"] == "application/pdf"
    pdf_text = "\n".join(page.extract_text() or "" for page in PdfReader(io.BytesIO(cert_dl.content)).pages)
    assert "CERTIFICATE OF ACHIEVEMENT" in pdf_text
    assert "Module Tester" in pdf_text
    assert cert_info["certificate_id"] in pdf_text
