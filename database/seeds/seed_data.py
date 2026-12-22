"""Idempotent database seeder for SkillVista AI.

Creates:
- Admin account (is_demo=False)
- Realistic Demo Student accounts (is_demo=True)
- Core Skills taxonomy
- Careers & Skill Requirements
- Assessments & Question Banks
- Curated Learning Resources (courses, projects, certifications, articles)
"""

import asyncio
import hashlib
import sys
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Dict

from sqlalchemy import select

ROOT_DIR = Path(__file__).resolve().parents[2]
BACKEND_DIR = ROOT_DIR / "backend"
for path in (str(ROOT_DIR), str(BACKEND_DIR)):
    if path not in sys.path:
        sys.path.insert(0, path)

from app.core.database import AsyncSessionLocal  # noqa: E402
from app.core.security import hash_password  # noqa: E402
from app.models import (  # noqa: E402
    AcademicRecord,
    AcademicRollRegistry,
    ActivityCompletion,
    ActivityLog,
    Assessment,
    AssessmentAttempt,
    AssessmentQuestion,
    Career,
    CareerSkillRequirement,
    LearningActivity,
    LearningGoal,
    LearningResource,
    LearningSchedule,
    MaterialCategory,
    MaterialPermission,
    MaterialSubject,
    Notification,
    NotificationPreference,
    ResourceSkill,
    Skill,
    StudentProfile,
    StudentSkill,
    StudyMaterial,
    User,
)
from app.services.study_material_service import PDF_STORAGE_ROOT  # noqa: E402

from database.seeds.assessment_questions_bank import ASSESSMENTS_DATA  # noqa: E402
from database.seeds.study_material_pdf_builder import build_seeded_study_pdf  # noqa: E402

SKILLS_DATA = [
    ("Python", "Programming", "Core Python programming, OOP, async I/O, and clean scripting."),
    ("Data Structures & Algorithms", "Core CS", "Problem solving with trees, graphs, dynamic programming, and complexity analysis."),
    ("SQL & Relational Databases", "Data & AI", "PostgreSQL querying, indexing, joins, normalization, and query optimization."),
    ("Machine Learning", "Data & AI", "Supervised and unsupervised learning, feature engineering, and model evaluation."),
    ("Deep Learning & LLMs", "Data & AI", "Neural networks, transformers, prompt engineering, RAG, and agent workflows."),
    ("FastAPI & REST APIs", "Backend & Cloud", "Asynchronous API design, Pydantic validation, authentication, and OpenAPI docs."),
    ("React.js & TypeScript", "Frontend", "Component architecture, hooks, state management, and responsive SaaS UI."),
    ("Docker & DevOps", "Backend & Cloud", "Containerization, multi-service compose orchestration, and CI/CD pipelines."),
    ("Data Visualization", "Data & AI", "Communicating insights with charts, dashboards, and statistical storytelling."),
    ("System Design", "Core CS", "Scalable distributed systems, caching, queues, and database partitioning."),
    ("Communication", "Soft Skills", "Technical writing, stakeholder presentations, and cross-functional collaboration."),
    ("Problem Solving", "Soft Skills", "Structured debugging, root-cause decomposition, and analytical thinking."),
]

CAREERS_DATA = [
    {
        "title": "AI/ML Engineer",
        "domain": "Artificial Intelligence",
        "description": "Design, train, evaluate, and deploy machine learning models and LLM-powered agentic systems into production.",
        "salary_range": "$110,000 - $175,000",
        "growth_outlook": "Very High (+26% 10-yr)",
        "requirements": [
            ("Python", 85.0, 1.5),
            ("Data Structures & Algorithms", 75.0, 1.2),
            ("SQL & Relational Databases", 75.0, 1.0),
            ("Machine Learning", 85.0, 1.6),
            ("Deep Learning & LLMs", 80.0, 1.5),
            ("FastAPI & REST APIs", 70.0, 1.0),
            ("Docker & DevOps", 65.0, 0.9),
            ("Problem Solving", 80.0, 1.1),
        ],
    },
    {
        "title": "Data Scientist",
        "domain": "Data Science",
        "description": "Extract actionable insights from complex datasets through statistical modeling, experimentation, and predictive analytics.",
        "salary_range": "$105,000 - $165,000",
        "growth_outlook": "Very High (+22% 10-yr)",
        "requirements": [
            ("Python", 80.0, 1.4),
            ("SQL & Relational Databases", 85.0, 1.5),
            ("Machine Learning", 85.0, 1.6),
            ("Data Visualization", 80.0, 1.3),
            ("Communication", 80.0, 1.2),
            ("Problem Solving", 80.0, 1.1),
        ],
    },
    {
        "title": "Python Backend Developer",
        "domain": "Software Engineering",
        "description": "Architect resilient APIs, microservices, data pipelines, and secure authentication systems in Python.",
        "salary_range": "$95,000 - $150,000",
        "growth_outlook": "High (+18% 10-yr)",
        "requirements": [
            ("Python", 85.0, 1.6),
            ("FastAPI & REST APIs", 85.0, 1.5),
            ("SQL & Relational Databases", 80.0, 1.4),
            ("Data Structures & Algorithms", 75.0, 1.2),
            ("Docker & DevOps", 75.0, 1.1),
            ("System Design", 75.0, 1.2),
        ],
    },
    {
        "title": "Full Stack Developer",
        "domain": "Web Engineering",
        "description": "Build end-to-end modern web applications combining responsive React interfaces with scalable backend APIs.",
        "salary_range": "$95,000 - $155,000",
        "growth_outlook": "High (+17% 10-yr)",
        "requirements": [
            ("React.js & TypeScript", 85.0, 1.6),
            ("FastAPI & REST APIs", 80.0, 1.4),
            ("SQL & Relational Databases", 75.0, 1.2),
            ("Python", 75.0, 1.2),
            ("Docker & DevOps", 70.0, 1.0),
            ("Communication", 75.0, 1.0),
        ],
    },
    {
        "title": "Cloud & DevOps Engineer",
        "domain": "Cloud Infrastructure",
        "description": "Automate deployments, container orchestration, observability, and high-availability infrastructure.",
        "salary_range": "$105,000 - $165,000",
        "growth_outlook": "High (+20% 10-yr)",
        "requirements": [
            ("Docker & DevOps", 90.0, 1.7),
            ("System Design", 80.0, 1.4),
            ("Python", 70.0, 1.1),
            ("SQL & Relational Databases", 70.0, 1.0),
            ("Problem Solving", 80.0, 1.2),
        ],
    },
    {
        "title": "Data Analyst",
        "domain": "Business Intelligence",
        "description": "Transform operational data into executive dashboards, KPIs, and product growth recommendations.",
        "salary_range": "$75,000 - $120,000",
        "growth_outlook": "High (+15% 10-yr)",
        "requirements": [
            ("SQL & Relational Databases", 85.0, 1.6),
            ("Data Visualization", 85.0, 1.5),
            ("Python", 70.0, 1.2),
            ("Communication", 80.0, 1.3),
            ("Problem Solving", 75.0, 1.1),
        ],
    },
]

RESOURCES_DATA = [
    {
        "title": "Advanced Python & Async Systems Mastery",
        "resource_type": "course",
        "provider": "Coursera / University of Michigan",
        "url": "https://www.coursera.org/specializations/python",
        "youtube_url": "https://www.youtube.com/watch?v=eWRfhZUzrAc",
        "difficulty": "intermediate",
        "duration_hours": 18,
        "description": "Deep dive into Python internals, async/await, type hints, testing, and clean package architecture.",
        "theory_notes": (
            "Key Concepts: Python data model (dunder methods), generators & iterators for lazy evaluation, "
            "decorators, context managers (`with` / `async with`), and `asyncio` event-loop cooperative concurrency. "
            "Use `async/await` for I/O-bound workloads (HTTP, DB queries) and type hints + pytest fixtures to keep modules reliable."
        ),
        "skills": [("Python", 20.0)],
    },
    {
        "title": "Mastering Data Structures & Algorithms in Python",
        "resource_type": "course",
        "provider": "NeetCode / AlgoAcademy",
        "url": "https://neetcode.io/roadmap",
        "youtube_url": "https://www.youtube.com/watch?v=RpLnQnurpLY",
        "difficulty": "intermediate",
        "duration_hours": 30,
        "description": "Structured problem-solving track covering arrays, trees, graphs, heaps, and dynamic programming.",
        "theory_notes": (
            "Key Concepts: Big-O time & space complexity, hash maps & two-pointer patterns for O(n) lookups, "
            "BFS (Queue) vs DFS (Stack/Recursion) for trees & graphs, priority queues/heaps for top-K problems, "
            "and breaking overlapping subproblems into memoized DP states and transitions."
        ),
        "skills": [("Data Structures & Algorithms", 25.0), ("Problem Solving", 15.0)],
    },
    {
        "title": "PostgreSQL Performance, Indexing & Window Functions",
        "resource_type": "course",
        "provider": "PostgreSQL Exercises / Udemy",
        "url": "https://pgexercises.com/",
        "youtube_url": "https://www.youtube.com/watch?v=qw--VYLpxG4",
        "difficulty": "intermediate",
        "duration_hours": 14,
        "description": "Hands-on relational modeling, CTEs, window analytics, EXPLAIN ANALYZE, and pgvector indexing.",
        "theory_notes": (
            "Key Concepts: 3NF schema normalization, foreign key constraints, B-Tree vs GIN/HNSW indexes, "
            "Common Table Expressions (`WITH`), window functions (`ROW_NUMBER()`, `RANK() OVER (PARTITION BY ...)`), "
            "and reading `EXPLAIN ANALYZE` query plans to eliminate sequential scan bottlenecks."
        ),
        "skills": [("SQL & Relational Databases", 22.0)],
    },
    {
        "title": "Machine Learning Specialization",
        "resource_type": "course",
        "provider": "DeepLearning.AI",
        "url": "https://www.deeplearning.ai/courses/machine-learning-specialization/",
        "youtube_url": "https://www.youtube.com/watch?v=i_LwzRVP7bg",
        "difficulty": "intermediate",
        "duration_hours": 32,
        "description": "Supervised regression/classification, neural networks, decision trees, and practical ML diagnostics.",
        "theory_notes": (
            "Key Concepts: Bias-variance tradeoff, gradient descent optimization, regularization (L1/L2) to curb overfitting, "
            "tree ensembles (Random Forest, Gradient Boosting), cross-validation without data leakage, "
            "and choosing Precision/Recall/PR-AUC over accuracy on imbalanced datasets."
        ),
        "skills": [("Machine Learning", 25.0), ("Python", 10.0)],
    },
    {
        "title": "Multi-Agent Systems with LangGraph & Local LLMs",
        "resource_type": "course",
        "provider": "LangChain Academy",
        "url": "https://academy.langchain.com/",
        "youtube_url": "https://www.youtube.com/watch?v=jGg_1h0qzaM",
        "difficulty": "advanced",
        "duration_hours": 16,
        "description": "Build stateful multi-agent workflows, structured JSON output validators, and RAG pipelines.",
        "theory_notes": (
            "Key Concepts: Stateful `StateGraph` nodes & conditional edges in LangGraph, typed `TypedDict` state passing, "
            "structured JSON output parsing with Pydantic validation, deterministic fallback guards against LLM hallucinations, "
            "and Retrieval-Augmented Generation (RAG) grounding responses in database facts."
        ),
        "skills": [("Deep Learning & LLMs", 25.0), ("Python", 10.0)],
    },
    {
        "title": "Production FastAPI & Microservices Workshop",
        "resource_type": "course",
        "provider": "FastAPI Official Docs & TestDriven.io",
        "url": "https://fastapi.tiangolo.com/tutorial/",
        "youtube_url": "https://www.youtube.com/watch?v=iukOehU5aF4",
        "difficulty": "intermediate",
        "duration_hours": 15,
        "description": "Async SQLAlchemy, Alembic migrations, JWT + Argon2 security, and pytest API testing.",
        "theory_notes": (
            "Key Concepts: Dependency injection (`Depends`) for DB sessions and RBAC guards, Pydantic v2 request/response validation, "
            "stateless JWT access/refresh tokens with Argon2id password hashing, async SQLAlchemy 2.0 ORM queries, "
            "and schema evolution using Alembic migrations."
        ),
        "skills": [("FastAPI & REST APIs", 22.0), ("SQL & Relational Databases", 10.0)],
    },
    {
        "title": "Modern React + Tailwind SaaS Dashboard Project",
        "resource_type": "project",
        "provider": "Frontend Mentor / SkillVista Labs",
        "url": "https://react.dev/learn",
        "youtube_url": "https://www.youtube.com/watch?v=n_fUlVNAyrE",
        "difficulty": "intermediate",
        "duration_hours": 20,
        "description": "Build a multi-role analytics dashboard with Recharts, protected routing, and dark glass UI.",
        "theory_notes": (
            "Key Concepts: Component composition, controlled vs uncontrolled state with `useState`/`useEffect`, "
            "Axios interceptors for automatic JWT refresh, protected role-based routes in React Router, "
            "and responsive Tailwind CSS layouts paired with interactive Recharts visualizations."
        ),
        "skills": [("React.js & TypeScript", 25.0), ("Data Visualization", 15.0)],
    },
    {
        "title": "Build an End-to-End Semantic Resume & Skill Matcher",
        "resource_type": "project",
        "provider": "SkillVista Applied AI Lab",
        "url": "https://www.sbert.net/",
        "youtube_url": "https://www.youtube.com/watch?v=N4C8CI67HCU",
        "difficulty": "advanced",
        "duration_hours": 18,
        "description": "Implement Sentence Transformer embeddings with pgvector similarity ranking and FastAPI endpoints.",
        "theory_notes": (
            "Key Concepts: Dense vector embeddings (`all-MiniLM-L6-v2`, 384 dims) capturing semantic meaning beyond keyword overlap, "
            "L2 normalization & cosine similarity scoring, storing vectors in PostgreSQL `pgvector` columns, "
            "and blending semantic fit with deterministic requirement readiness."
        ),
        "skills": [("Deep Learning & LLMs", 18.0), ("Machine Learning", 15.0), ("SQL & Relational Databases", 12.0)],
    },
    {
        "title": "Containerized Full-Stack Deployment Capstone",
        "resource_type": "project",
        "provider": "Docker Curriculum",
        "url": "https://docs.docker.com/get-started/",
        "youtube_url": "https://www.youtube.com/watch?v=3c-iBn73dDE",
        "difficulty": "intermediate",
        "duration_hours": 12,
        "description": "Dockerize React, FastAPI, and PostgreSQL with healthchecks, Nginx reverse proxy, and GitHub CI.",
        "theory_notes": (
            "Key Concepts: Multi-stage `Dockerfile` builds for lean production images, `docker-compose` service networking & healthchecks, "
            "persistent database volumes, Nginx reverse-proxying `/api` to FastAPI while serving static Vite bundles, "
            "and automated test pipelines in CI."
        ),
        "skills": [("Docker & DevOps", 25.0), ("System Design", 12.0)],
    },
    {
        "title": "AWS Certified Machine Learning - Specialty Prep",
        "resource_type": "certification",
        "provider": "AWS Training & Certification",
        "url": "https://aws.amazon.com/certification/certified-machine-learning-specialty/",
        "youtube_url": "https://www.youtube.com/watch?v=Zz-h-cbT-wU",
        "difficulty": "advanced",
        "duration_hours": 40,
        "description": "Industry certification validating ML data engineering, modeling, and cloud deployment.",
        "theory_notes": (
            "Key Concepts: End-to-end cloud ML lifecycle—data ingestion (S3, Glue), feature engineering & scaling, "
            "managed model training & hyperparameter tuning (SageMaker), confusion-matrix/AUC evaluation, "
            "and low-latency production endpoint monitoring with drift detection."
        ),
        "skills": [("Machine Learning", 20.0), ("Docker & DevOps", 12.0)],
    },
    {
        "title": "Meta Front-End Developer Professional Certificate",
        "resource_type": "certification",
        "provider": "Coursera / Meta",
        "url": "https://www.coursera.org/professional-certificates/meta-front-end-developer",
        "youtube_url": "https://www.youtube.com/watch?v=bMknfKXIFA8",
        "difficulty": "beginner",
        "duration_hours": 35,
        "description": "Professional credential covering React, UI/UX design systems, accessibility, and frontend testing.",
        "theory_notes": (
            "Key Concepts: Semantic HTML & WCAG accessibility (ARIA labels, keyboard focus), responsive CSS grid/flex systems, "
            "React virtual DOM reconciliation, props/context state flow, form validation UX, "
            "and component testing with Vitest & Testing Library."
        ),
        "skills": [("React.js & TypeScript", 22.0), ("Communication", 10.0)],
    },
    {
        "title": "Designing Data-Intensive Applications Study Guide",
        "resource_type": "article",
        "provider": "System Design Primer",
        "url": "https://github.com/donnemartin/system-design-primer",
        "youtube_url": "https://www.youtube.com/watch?v=C842vFY5kRo",
        "difficulty": "advanced",
        "duration_hours": 14,
        "description": "Comprehensive architectural patterns for replication, sharding, caching, and distributed reliability.",
        "theory_notes": (
            "Key Concepts: Horizontal scaling & stateless APIs, read replicas vs partitioning/sharding, "
            "Redis write-through/cache-aside strategies, load balancing & CDNs, CAP theorem tradeoffs, "
            "and asynchronous message queues for resilient background processing."
        ),
        "skills": [("System Design", 25.0), ("Problem Solving", 12.0)],
    },
    {
        "title": "Technical Storytelling & Data Visualization Playbook",
        "resource_type": "article",
        "provider": "Storytelling with Data",
        "url": "https://www.storytellingwithdata.com/",
        "youtube_url": "https://www.youtube.com/watch?v=ptsmJveoH2g",
        "difficulty": "beginner",
        "duration_hours": 8,
        "description": "Design executive charts, reduce cognitive clutter, and present analytical findings persuasively.",
        "theory_notes": (
            "Key Concepts: Choosing the right visual encoding (line/area for trends, bar for comparisons, radar for multi-axis competency), "
            "maximizing data-ink ratio, using color intentionally to highlight key gaps or benchmarks, "
            "and structuring technical narratives around insight -> evidence -> action."
        ),
        "skills": [("Data Visualization", 20.0), ("Communication", 20.0)],
    },
]


async def seed_database() -> None:
    async with AsyncSessionLocal() as session:
        # 1. Seed Skills
        skill_map: Dict[str, Skill] = {}
        for name, category, desc in SKILLS_DATA:
            res = await session.execute(select(Skill).where(Skill.name == name))
            skill = res.scalar_one_or_none()
            if not skill:
                skill = Skill(name=name, category=category, description=desc, is_active=True)
                session.add(skill)
                await session.flush()
            skill_map[name] = skill

        # 2. Seed Careers & Requirements
        for career_cfg in CAREERS_DATA:
            res = await session.execute(select(Career).where(Career.title == career_cfg["title"]))
            career = res.scalar_one_or_none()
            if not career:
                career = Career(
                    title=career_cfg["title"],
                    domain=career_cfg["domain"],
                    description=career_cfg["description"],
                    salary_range=career_cfg["salary_range"],
                    growth_outlook=career_cfg["growth_outlook"],
                    is_active=True,
                )
                session.add(career)
                await session.flush()
                for skill_name, req_score, weight in career_cfg["requirements"]:
                    session.add(
                        CareerSkillRequirement(
                            career_id=career.id,
                            skill_id=skill_map[skill_name].id,
                            required_score=req_score,
                            importance_weight=weight,
                        )
                    )

        # 3. Seed Assessments & Questions
        assessment_map: Dict[str, Assessment] = {}
        for assess_cfg in ASSESSMENTS_DATA:
            res = await session.execute(
                select(Assessment).where(Assessment.title == assess_cfg["title"])
            )
            assessment = res.scalar_one_or_none()
            if not assessment:
                assessment = Assessment(
                    skill_id=skill_map[assess_cfg["skill"]].id,
                    title=assess_cfg["title"],
                    description=assess_cfg["description"],
                    difficulty=assess_cfg["difficulty"],
                    duration_minutes=assess_cfg["duration_minutes"],
                    passing_score=assess_cfg["passing_score"],
                    is_published=True,
                )
                session.add(assessment)
                await session.flush()
            else:
                assessment.duration_minutes = assess_cfg["duration_minutes"]

            existing_q_res = await session.execute(
                select(AssessmentQuestion).where(
                    AssessmentQuestion.assessment_id == assessment.id
                )
            )
            existing_q_map = {q.question_text: q for q in existing_q_res.scalars().all()}
            for idx, (q_text, options, correct, explanation) in enumerate(assess_cfg["questions"]):
                mod_num = 1 if idx < 10 else 2
                if q_text in existing_q_map:
                    existing_q_map[q_text].module_number = mod_num
                    existing_q_map[q_text].options = list(options)
                    existing_q_map[q_text].correct_answer = correct
                    existing_q_map[q_text].explanation = explanation
                else:
                    session.add(
                        AssessmentQuestion(
                            assessment_id=assessment.id,
                            question_text=q_text,
                            question_type="mcq",
                            module_number=mod_num,
                            options=options,
                            correct_answer=correct,
                            explanation=explanation,
                            weight=1.0,
                        )
                    )
            assessment_map[assess_cfg["skill"]] = assessment

        # 4. Seed Learning Resources
        for res_cfg in RESOURCES_DATA:
            existing = await session.execute(
                select(LearningResource).where(LearningResource.title == res_cfg["title"])
            )
            resource = existing.scalar_one_or_none()
            if not resource:
                resource = LearningResource(
                    title=res_cfg["title"],
                    resource_type=res_cfg["resource_type"],
                    provider=res_cfg["provider"],
                    url=res_cfg["url"],
                    youtube_url=res_cfg.get("youtube_url"),
                    difficulty=res_cfg["difficulty"],
                    duration_hours=res_cfg["duration_hours"],
                    description=res_cfg["description"],
                    theory_notes=res_cfg.get("theory_notes"),
                    is_active=True,
                )
                session.add(resource)
                await session.flush()
                for skill_name, gain in res_cfg["skills"]:
                    session.add(
                        ResourceSkill(
                            resource_id=resource.id,
                            skill_id=skill_map[skill_name].id,
                            target_gain=gain,
                        )
                    )
            else:
                if not resource.youtube_url and res_cfg.get("youtube_url"):
                    resource.youtube_url = res_cfg["youtube_url"]
                if not resource.theory_notes and res_cfg.get("theory_notes"):
                    resource.theory_notes = res_cfg["theory_notes"]

        # 5. Seed Admin Account (Real/System Admin)
        admin_res = await session.execute(select(User).where(User.email == "admin@skillvista.ai"))
        if not admin_res.scalar_one_or_none():
            admin_user = User(
                email="admin@skillvista.ai",
                password_hash=hash_password("Admin@1234"),
                role="admin",
                is_active=True,
                is_demo=False,
            )
            session.add(admin_user)

        # 6. Seed Demo Student 1 (Abhinav - clearly marked is_demo=True)
        demo1_res = await session.execute(
            select(User).where(User.email == "abhinav.demo@skillvista.ai")
        )
        if not demo1_res.scalar_one_or_none():
            demo_user = User(
                email="abhinav.demo@skillvista.ai",
                password_hash=hash_password("Student@1234"),
                role="student",
                is_active=True,
                is_demo=True,
            )
            session.add(demo_user)
            await session.flush()

            profile = StudentProfile(
                user_id=demo_user.id,
                full_name="K. Abhinav (Demo)",
                academic_no="22NI1A0501",
                expected_academic_no="22NI1A0501",
                academic_no_verified=True,
                academic_no_locked=True,
                university="National Institute of Technology",
                degree="B.Tech",
                major="Computer Science & Engineering",
                graduation_year=2027,
                cgpa=8.72,
                interests=["Artificial Intelligence", "Backend Systems", "LLMs", "Data Engineering"],
                certifications=[
                    "DeepLearning.AI Machine Learning Specialization",
                    "PostgreSQL & Relational Modeling Verified",
                ],
                projects=[
                    {
                        "title": "SkillVista AI Multi-Agent Advisor",
                        "summary": "LangGraph + FastAPI + React platform for student skill and career gap analysis.",
                    },
                    {
                        "title": "Semantic Document Search Engine",
                        "summary": "Built vector search pipeline using Sentence Transformers and pgvector.",
                    },
                ],
                career_goal="AI/ML Engineer",
                bio="Final-year CS undergraduate passionate about building intelligent full-stack systems and LLM agents.",
            )
            session.add(profile)
            await session.flush()

            # Demo baseline skills
            demo_skills = [
                ("Python", 82.0, 85.0, 85.0, "assessment"),
                ("Data Structures & Algorithms", 70.0, 70.0, 70.0, "assessment"),
                ("SQL & Relational Databases", 75.0, 75.0, 75.0, "assessment"),
                ("Communication", 80.0, None, 80.0, "self"),
                ("Problem Solving", 68.0, None, 68.0, "self"),
                ("Machine Learning", 62.0, None, 62.0, "self"),
                ("FastAPI & REST APIs", 74.0, None, 74.0, "self"),
                ("Deep Learning & LLMs", 55.0, None, 55.0, "self"),
            ]
            for s_name, self_r, assess_s, comb_s, src in demo_skills:
                session.add(
                    StudentSkill(
                        student_id=profile.id,
                        skill_id=skill_map[s_name].id,
                        self_rating=self_r,
                        assessed_score=assess_s,
                        combined_score=comb_s,
                        source=src,
                    )
                )

            # Demo academic courses
            courses = [
                ("CS301", "Data Structures & Algorithms", "Sem 5", "A", 4.0, 84.0),
                ("CS305", "Database Management Systems", "Sem 5", "A", 4.0, 86.0),
                ("CS402", "Machine Learning Foundations", "Sem 6", "A+", 4.0, 91.0),
                ("CS410", "Software Engineering & APIs", "Sem 6", "B+", 3.0, 79.0),
            ]
            for code, cname, sem, grade, cred, pct in courses:
                session.add(
                    AcademicRecord(
                        student_id=profile.id,
                        course_code=code,
                        course_name=cname,
                        semester=sem,
                        grade=grade,
                        credits=cred,
                        score_percent=pct,
                    )
                )

            # Demo assessment attempts
            now = datetime.now(timezone.utc)
            for skill_name, score in [("Python", 85.0), ("Data Structures & Algorithms", 70.0), ("SQL & Relational Databases", 75.0)]:
                session.add(
                    AssessmentAttempt(
                        student_id=profile.id,
                        assessment_id=assessment_map[skill_name].id,
                        score_percent=score,
                        passed=True,
                        answers_snapshot={"seeded_demo": True},
                        started_at=now - timedelta(days=2),
                        completed_at=now - timedelta(days=2),
                        status="completed",
                    )
                )

            # Demo learning goals
            session.add(
                LearningGoal(
                    student_id=profile.id,
                    title="Reach 85% proficiency in Deep Learning & LLMs",
                    target_date="2027-02-15",
                    priority="high",
                    status="active",
                    progress_percent=55,
                )
            )
            session.add(
                LearningGoal(
                    student_id=profile.id,
                    title="Complete 30 DSA Graph & DP problems",
                    target_date="2027-01-30",
                    priority="medium",
                    status="active",
                    progress_percent=70,
                )
            )

            # Demo activity logs
            session.add(
                ActivityLog(
                    user_id=demo_user.id,
                    action_type="assessment_completed",
                    description="Completed Python Core & Async Programming Assessment (85%)",
                    metadata_json={"is_demo": True},
                    created_at=now - timedelta(hours=3),
                )
            )
            session.add(
                ActivityLog(
                    user_id=demo_user.id,
                    action_type="profile_updated",
                    description="Updated academic records and AI/ML Engineer career goal",
                    metadata_json={"is_demo": True},
                    created_at=now - timedelta(hours=6),
                )
            )

        # Idempotently seed weekly accountability schedule ONLY for the demo student
        demo_student_res = await session.execute(
            select(User).where(User.email == "abhinav.demo@skillvista.ai")
        )
        demo_account = demo_student_res.scalar_one_or_none()
        if demo_account is not None:
            demo_prof_res = await session.execute(
                select(StudentProfile).where(StudentProfile.user_id == demo_account.id)
            )
            demo_prof = demo_prof_res.scalar_one_or_none()
            if demo_prof is not None:
                if not demo_prof.academic_no:
                    demo_prof.academic_no = "22NI1A0501"
                    demo_prof.expected_academic_no = "22NI1A0501"
                    demo_prof.academic_no_verified = True
                    demo_prof.academic_no_locked = True
                reg_demo = (
                    await session.execute(
                        select(AcademicRollRegistry).where(
                            AcademicRollRegistry.roll_no == "22NI1A0501"
                        )
                    )
                ).scalar_one_or_none()
                if not reg_demo:
                    session.add(
                        AcademicRollRegistry(
                            roll_no="22NI1A0501",
                            student_email="abhinav.demo@skillvista.ai",
                            student_name=demo_prof.full_name,
                            is_active=True,
                        )
                    )
                sched_res = await session.execute(
                    select(LearningSchedule).where(LearningSchedule.student_id == demo_prof.id)
                )
                if not sched_res.scalars().first():
                    now = datetime.now(timezone.utc)
                    today = now.date()
                    week_start = today - timedelta(days=today.weekday())
                    week_end = week_start + timedelta(days=6)
                    demo_schedule = LearningSchedule(
                        student_id=demo_prof.id,
                        title=f"Weekly AI & Core CS Accountability Plan ({week_start.isoformat()})",
                        week_start_date=week_start,
                        week_end_date=week_end,
                        timezone="Asia/Kolkata",
                        weekly_study_hours_target=10.0,
                        available_days=["Mon", "Tue", "Wed", "Thu", "Fri", "Sat"],
                        status="active",
                        schedule_history=[
                            {
                                "timestamp": now.isoformat(),
                                "action": "schedule_created",
                                "summary": "Initialized demo weekly learning schedule",
                            }
                        ],
                    )
                    session.add(demo_schedule)
                    await session.flush()

                    completed_act = LearningActivity(
                        schedule_id=demo_schedule.id,
                        student_id=demo_prof.id,
                        title="Python Asyncio & FastAPI Core Patterns",
                        description="Review async database sessions and Pydantic schemas.",
                        skill_name="FastAPI & REST APIs",
                        activity_type="study",
                        priority="high",
                        estimated_minutes=60,
                        scheduled_date=today - timedelta(days=1),
                        scheduled_start_time="18:00",
                        due_at=now - timedelta(hours=18),
                        status="completed",
                    )
                    overdue_act = LearningActivity(
                        schedule_id=demo_schedule.id,
                        student_id=demo_prof.id,
                        title="Transformer Attention & RAG Lab",
                        description="Implement semantic chunking and prompt validation.",
                        skill_name="Deep Learning & LLMs",
                        activity_type="practice",
                        priority="high",
                        estimated_minutes=90,
                        scheduled_date=today - timedelta(days=1),
                        scheduled_start_time="10:00",
                        due_at=now - timedelta(hours=6),
                        status="planned",
                    )
                    upcoming_act = LearningActivity(
                        schedule_id=demo_schedule.id,
                        student_id=demo_prof.id,
                        title="DSA Graph & Shortest Path Drill",
                        description="Solve 4 Dijkstra / BFS problems and review complexity.",
                        skill_name="Data Structures & Algorithms",
                        activity_type="practice",
                        priority="medium",
                        estimated_minutes=60,
                        scheduled_date=today,
                        scheduled_start_time="20:00",
                        due_at=now + timedelta(hours=8),
                        status="planned",
                    )
                    planned_act = LearningActivity(
                        schedule_id=demo_schedule.id,
                        student_id=demo_prof.id,
                        title="Machine Learning Evaluation Metrics Quiz",
                        description="Pass Module 1 ML assessment with >= 60% accuracy.",
                        skill_name="Machine Learning",
                        activity_type="assessment",
                        priority="medium",
                        estimated_minutes=45,
                        scheduled_date=min(today + timedelta(days=2), week_end),
                        scheduled_start_time="19:00",
                        due_at=now + timedelta(days=2),
                        status="planned",
                    )
                    session.add_all([completed_act, overdue_act, upcoming_act, planned_act])
                    await session.flush()

                    session.add(
                        ActivityCompletion(
                            activity_id=completed_act.id,
                            student_id=demo_prof.id,
                            completed_at=now - timedelta(hours=17),
                            actual_minutes=55,
                            verification_source="manual",
                            notes="Completed FastAPI async session review.",
                        )
                    )
                    session.add(
                        NotificationPreference(
                            student_id=demo_prof.id,
                            in_app_enabled=True,
                            email_enabled=False,
                            daily_reminder_enabled=True,
                            daily_reminder_time="09:00",
                            deadline_reminder_hours=24,
                            weekly_summary_enabled=True,
                            timezone="Asia/Kolkata",
                        )
                    )
                    session.add(
                        Notification(
                            student_id=demo_prof.id,
                            notification_type="deadline_reminder",
                            title="Upcoming Deadline: DSA Graph & Shortest Path Drill",
                            message="Your scheduled practice session is due within 8 hours. Ready when you are!",
                            channel="in_app",
                            email_status="not_requested",
                            dedupe_key=f"seed-deadline-{demo_prof.id}-{week_start.isoformat()}",
                            action_url="/accountability",
                        )
                    )

        # Idempotently seed PDF Study Material Categories, Subjects, and 4 starter PDFs
        existing_cat = await session.execute(select(MaterialCategory))
        if not existing_cat.scalars().first():
            cat_rows = [
                MaterialCategory(name="Lecture Notes", slug="lecture-notes", description="Structured semester lecture notes and theory summaries", color_tag="cyan"),
                MaterialCategory(name="Lab Manual", slug="lab-manual", description="Hands-on lab guides and practical implementations", color_tag="purple"),
                MaterialCategory(name="Exam Prep", slug="exam-prep", description="Revision sheets and solved practice questions", color_tag="amber"),
                MaterialCategory(name="Reference Guide", slug="reference-guide", description="Deep-dive architecture and system reference guides", color_tag="emerald"),
            ]
            session.add_all(cat_rows)
            await session.flush()
        else:
            cat_rows = list((await session.execute(select(MaterialCategory))).scalars().all())
        cat_by_name = {c.name: c for c in cat_rows}

        existing_subj = await session.execute(select(MaterialSubject))
        if not existing_subj.scalars().first():
            subj_rows = [
                MaterialSubject(name="Programming", code="CS101", semester_hint="Semester 1", description="Python & software fundamentals"),
                MaterialSubject(name="Database", code="CS204", semester_hint="Semester 2", description="Relational modeling, SQL, indexing & transactions"),
                MaterialSubject(name="Networks", code="CS208", semester_hint="Semester 2", description="TCP/IP, HTTP, DNS, routing & security"),
                MaterialSubject(name="AI & ML", code="CS302", semester_hint="Semester 2", description="Supervised learning, model evaluation & neural basics"),
            ]
            session.add_all(subj_rows)
            await session.flush()
        else:
            subj_rows = list((await session.execute(select(MaterialSubject))).scalars().all())
        subj_by_name = {s.name: s for s in subj_rows}

        starter_pdfs = [
            (
                "Python Programming Notes",
                "Complete 5-module Python study material covering data structures, decorators, OOP, async I/O, and worked exercises.",
                "Programming",
                "Lecture Notes",
                "Python Core, OOP & Async I/O",
                "Semester 1",
            ),
            (
                "Database Management Systems",
                "Comprehensive 5-module DBMS study pack with relational keys, normalization (1NF-BCNF), CTEs, B-Tree indexing, and ACID.",
                "Database",
                "Reference Guide",
                "Normalization, SQL & Indexing",
                "Semester 2",
            ),
            (
                "Computer Networks",
                "Complete 5-module Computer Networks guide covering OSI/TCP-IP, subnetting numericals, TCP vs UDP, HTTP/2, DNS, and TLS 1.3.",
                "Networks",
                "Lecture Notes",
                "TCP/IP, Subnetting, HTTP & TLS",
                "Semester 2",
            ),
            (
                "Machine Learning Basics",
                "Detailed 5-module ML study guide covering pipelines, regression, classification ensembles, bias-variance, ROC-AUC, and PCA.",
                "AI & ML",
                "Exam Prep",
                "Supervised & Unsupervised ML",
                "Semester 2",
            ),
        ]

        PDF_STORAGE_ROOT.mkdir(parents=True, exist_ok=True)
        existing_mats = list((await session.execute(select(StudyMaterial))).scalars().all())
        existing_by_title = {m.title: m for m in existing_mats}

        if not existing_mats:
            admin_acc = (
                await session.execute(select(User).where(User.role == "admin").limit(1))
            ).scalar_one_or_none()
            for title, desc_txt, subj_name, cat_name, topic, semester in starter_pdfs:
                pdf_bytes, num_pages = build_seeded_study_pdf(title)
                stored_name = f"{uuid.uuid4()}.pdf"
                (PDF_STORAGE_ROOT / stored_name).write_bytes(pdf_bytes)
                file_hash = hashlib.sha256(pdf_bytes).hexdigest()
                safe_fname = title.lower().replace(" ", "_") + ".pdf"
                mat = StudyMaterial(
                    title=title,
                    description=desc_txt,
                    subject_id=subj_by_name[subj_name].id,
                    category_id=cat_by_name[cat_name].id,
                    topic=topic,
                    academic_year="2026-2027",
                    semester=semester,
                    file_name=safe_fname,
                    stored_file_name=stored_name,
                    mime_type="application/pdf",
                    file_size_bytes=len(pdf_bytes),
                    file_hash=file_hash,
                    page_count=num_pages,
                    is_published=True,
                    published_at=datetime.now(timezone.utc),
                    uploaded_by=admin_acc.id if admin_acc else None,
                    download_count=0,
                )
                session.add(mat)
                await session.flush()
                session.add(
                    MaterialPermission(
                        material_id=mat.id,
                        role="student",
                        can_view=True,
                        can_download=True,
                    )
                )
        else:
            # Upgrade earlier 1-page starter stubs in place without touching admin uploads
            for title, desc_txt, _, _, topic, _ in starter_pdfs:
                existing_m = existing_by_title.get(title)
                if existing_m and existing_m.page_count <= 1 and existing_m.file_size_bytes < 5000:
                    old_file = existing_m.stored_file_name
                    pdf_bytes, num_pages = build_seeded_study_pdf(title)
                    new_stored = f"{uuid.uuid4()}.pdf"
                    (PDF_STORAGE_ROOT / new_stored).write_bytes(pdf_bytes)
                    existing_m.description = desc_txt
                    existing_m.topic = topic
                    existing_m.stored_file_name = new_stored
                    existing_m.file_size_bytes = len(pdf_bytes)
                    existing_m.file_hash = hashlib.sha256(pdf_bytes).hexdigest()
                    existing_m.page_count = num_pages
                    old_path = PDF_STORAGE_ROOT / old_file
                    if old_path.exists() and old_path.is_file():
                        old_path.unlink()

        await session.commit()
        print("Database seeded successfully (admin, demo student, skills, careers, assessments, resources).")


if __name__ == "__main__":
    asyncio.run(seed_database())
