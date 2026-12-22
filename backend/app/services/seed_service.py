"""Idempotent database seeder for reference catalogs, assessments, careers, and demo accounts."""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.app.agents.workflow import run_multi_agent_pipeline
from backend.app.core.security import hash_password
from backend.app.models.entities import (
    Assessment,
    AssessmentAttempt,
    AssessmentQuestion,
    AssessmentResult,
    CareerRequiredSkill,
    CareerRole,
    LearningResource,
    RoadmapTask,
    Skill,
    StudentProfile,
    StudentSkill,
    User,
)

DEFAULT_SKILLS = [
    ("Python", "technical", "Programming", "Core Python, OOP, data structures, and automation"),
    ("TypeScript", "technical", "Programming", "Strongly typed JavaScript for scalable frontend & backend apps"),
    ("Java & OOP", "technical", "Programming", "Object-oriented design patterns, collections, and concurrency"),
    ("Git & GitHub", "technical", "Programming", "Version control, branching workflows, pull requests, and CI"),
    ("Data Science", "technical", "AI & Machine Learning", "Pandas, NumPy, exploratory analysis, and statistics"),
    ("Machine Learning", "technical", "AI & Machine Learning", "Scikit-learn, regression, classification, and validation"),
    ("Deep Learning & GenAI", "technical", "AI & Machine Learning", "Neural networks, LLMs, LangGraph, and multi-agent systems"),
    ("SQL & PostgreSQL", "technical", "Database", "Schema design, joins, indexing, and query optimization"),
    ("MongoDB & NoSQL", "technical", "Database", "Document modeling, aggregation pipelines, and indexing"),
    ("FastAPI & REST APIs", "technical", "Web Development", "Async Python APIs, Pydantic, and JWT authentication"),
    ("React.js & Tailwind", "technical", "Web Development", "Modern React hooks, routing, Recharts, and Tailwind UI"),
    ("Cloud & Docker", "technical", "Cloud Computing", "Containers, Docker Compose, and cloud deployment"),
    ("AWS Cloud Fundamentals", "technical", "Cloud Computing", "EC2, S3, IAM security, RDS, and serverless basics"),
    ("Communication", "soft", "Communication", "Technical documentation, presentations, and stakeholder clarity"),
    ("Problem Solving", "soft", "Communication", "Analytical reasoning, debugging, and algorithmic thinking"),
    ("Teamwork & Collaboration", "soft", "Communication", "Agile teamwork, code reviews, and cross-functional alignment"),
    ("Critical Thinking", "soft", "Communication", "Root-cause analysis, trade-off evaluation, and structured decisions"),
]

DEFAULT_CAREER_ROLES = [
    {
        "title": "Data Scientist",
        "description": "Analyze complex datasets, build predictive models, and communicate insights for strategic decisions.",
        "industry": "Data & AI",
        "avg_salary_range": "$115,000 - $160,000",
        "demand_level": "Very High",
        "tags": ["Data Science", "Machine Learning", "Python", "Analytics"],
        "requirements": {
            "Python": 85,
            "Data Science": 90,
            "Machine Learning": 85,
            "SQL & PostgreSQL": 80,
            "Communication": 80,
            "Problem Solving": 85,
        },
    },
    {
        "title": "AI/ML Engineer",
        "description": "Design, train, optimize, and deploy production machine learning and LangGraph multi-agent systems.",
        "industry": "Artificial Intelligence",
        "avg_salary_range": "$130,000 - $185,000",
        "demand_level": "Very High",
        "tags": ["AI", "Machine Learning", "Deep Learning", "Python", "GenAI"],
        "requirements": {
            "Python": 90,
            "Machine Learning": 90,
            "Deep Learning & GenAI": 85,
            "FastAPI & REST APIs": 80,
            "Cloud & Docker": 75,
            "Problem Solving": 85,
        },
    },
    {
        "title": "Full-Stack AI Developer",
        "description": "Build responsive React + Tailwind web applications backed by FastAPI microservices and AI workflows.",
        "industry": "Software Engineering",
        "avg_salary_range": "$110,000 - $155,000",
        "demand_level": "High",
        "tags": ["React", "FastAPI", "Web Development", "GenAI", "Full-Stack"],
        "requirements": {
            "Python": 80,
            "FastAPI & REST APIs": 85,
            "React.js & Tailwind": 85,
            "SQL & PostgreSQL": 80,
            "Deep Learning & GenAI": 75,
            "Communication": 80,
        },
    },
    {
        "title": "Cloud & MLOps Engineer",
        "description": "Automate scalable cloud infrastructure, Dockerized deployments, and continuous ML pipelines.",
        "industry": "Cloud & DevOps",
        "avg_salary_range": "$125,000 - $175,000",
        "demand_level": "High",
        "tags": ["Cloud", "Docker", "DevOps", "MLOps", "Backend"],
        "requirements": {
            "Cloud & Docker": 90,
            "Python": 80,
            "FastAPI & REST APIs": 80,
            "SQL & PostgreSQL": 75,
            "Machine Learning": 75,
            "Problem Solving": 85,
        },
    },
    {
        "title": "Backend Software Engineer",
        "description": "Design high-throughput REST APIs, relational data models, authentication, and scalable services.",
        "industry": "Software Engineering",
        "avg_salary_range": "$105,000 - $150,000",
        "demand_level": "Very High",
        "tags": ["Python", "FastAPI", "SQL", "Database", "Backend"],
        "requirements": {
            "Python": 85,
            "FastAPI & REST APIs": 90,
            "SQL & PostgreSQL": 85,
            "MongoDB & NoSQL": 75,
            "Git & GitHub": 80,
            "Problem Solving": 85,
        },
    },
    {
        "title": "Frontend React Developer",
        "description": "Build accessible, responsive, data-driven user interfaces with React, TypeScript, and Tailwind CSS.",
        "industry": "Software Engineering",
        "avg_salary_range": "$95,000 - $145,000",
        "demand_level": "High",
        "tags": ["React", "TypeScript", "Web Development", "Frontend"],
        "requirements": {
            "React.js & Tailwind": 90,
            "TypeScript": 85,
            "Git & GitHub": 80,
            "Communication": 80,
            "Problem Solving": 80,
        },
    },
    {
        "title": "Data Engineer",
        "description": "Architect reliable ETL pipelines, relational warehouses, and distributed data lakes for analytics.",
        "industry": "Data & Cloud",
        "avg_salary_range": "$115,000 - $165,000",
        "demand_level": "Very High",
        "tags": ["Python", "SQL", "Database", "Data Science", "Cloud"],
        "requirements": {
            "Python": 85,
            "SQL & PostgreSQL": 90,
            "MongoDB & NoSQL": 75,
            "Data Science": 80,
            "Cloud & Docker": 80,
            "AWS Cloud Fundamentals": 80,
        },
    },
    {
        "title": "Generative AI & LLM Engineer",
        "description": "Build multi-agent LangGraph workflows, RAG systems, and LLM-powered enterprise assistants.",
        "industry": "Artificial Intelligence",
        "avg_salary_range": "$135,000 - $195,000",
        "demand_level": "Very High",
        "tags": ["AI", "GenAI", "LangGraph", "Python", "Machine Learning"],
        "requirements": {
            "Python": 90,
            "Deep Learning & GenAI": 90,
            "Machine Learning": 85,
            "FastAPI & REST APIs": 80,
            "Critical Thinking": 85,
            "Problem Solving": 85,
        },
    },
    {
        "title": "DevOps & Cloud Architect",
        "description": "Manage cloud infrastructure, CI/CD automation, container orchestration, and observability.",
        "industry": "Cloud & DevOps",
        "avg_salary_range": "$125,000 - $180,000",
        "demand_level": "High",
        "tags": ["Cloud", "AWS", "Docker", "DevOps"],
        "requirements": {
            "Cloud & Docker": 90,
            "AWS Cloud Fundamentals": 90,
            "Git & GitHub": 85,
            "Python": 75,
            "Critical Thinking": 80,
            "Communication": 80,
        },
    },
    {
        "title": "Product & Technical Analyst",
        "description": "Bridge engineering and business by analyzing product telemetry, SQL data, and stakeholder needs.",
        "industry": "Product & Analytics",
        "avg_salary_range": "$90,000 - $135,000",
        "demand_level": "High",
        "tags": ["Analytics", "SQL", "Communication", "Data Science"],
        "requirements": {
            "Data Science": 80,
            "SQL & PostgreSQL": 85,
            "Communication": 90,
            "Critical Thinking": 85,
            "Teamwork & Collaboration": 85,
            "Problem Solving": 80,
        },
    },
]

DEFAULT_RESOURCES = [
    ("Applied Data Science with Pandas & NumPy", "SkillSync Academy", "Data Science", "Course", "Intermediate", 22, "https://skillsync.example.com/data-science"),
    ("Hands-On Machine Learning with Scikit-Learn", "SkillSync Academy", "Machine Learning", "Course", "Intermediate", 28, "https://skillsync.example.com/ml"),
    ("LangGraph & Multi-Agent AI Engineering", "DeepAI Lab", "Deep Learning & GenAI", "Workshop", "Advanced", 18, "https://skillsync.example.com/langgraph"),
    ("PostgreSQL Mastery & Query Optimization", "DataForge", "SQL & PostgreSQL", "Course", "Intermediate", 16, "https://skillsync.example.com/postgres"),
    ("Production FastAPI & JWT Security", "SkillSync Academy", "FastAPI & REST APIs", "Course", "Intermediate", 14, "https://skillsync.example.com/fastapi"),
    ("Modern React, Tailwind & Recharts", "FrontendCraft", "React.js & Tailwind", "Project", "Intermediate", 20, "https://skillsync.example.com/react"),
    ("Docker & Cloud Deployment Bootcamp", "CloudNative Lab", "Cloud & Docker", "Lab", "Intermediate", 18, "https://skillsync.example.com/docker"),
    ("Technical Communication & System Design", "CareerForge", "Communication", "Guide", "Beginner", 10, "https://skillsync.example.com/comm"),
    ("Python Foundations & Algorithmic Thinking", "SkillSync Academy", "Python", "Course", "Beginner", 16, "https://skillsync.example.com/python"),
    ("Structured Problem Solving & Case Drills", "CareerForge", "Problem Solving", "Practice", "Intermediate", 12, "https://skillsync.example.com/problem-solving"),
    ("TypeScript for Modern React Applications", "FrontendCraft", "TypeScript", "Course", "Intermediate", 14, "https://skillsync.example.com/typescript"),
    ("AWS Cloud Practitioner & Architecture", "CloudNative Lab", "AWS Cloud Fundamentals", "Course", "Beginner", 18, "https://skillsync.example.com/aws"),
    ("MongoDB Schema Design & Aggregation", "DataForge", "MongoDB & NoSQL", "Workshop", "Intermediate", 10, "https://skillsync.example.com/mongodb"),
    ("Agile Teamwork & Code Review Practices", "CareerForge", "Teamwork & Collaboration", "Guide", "Beginner", 8, "https://skillsync.example.com/teamwork"),
]

DEFAULT_ASSESSMENTS = [
    {
        "title": "Data Science & Machine Learning Readiness Quiz",
        "category": "AI & Machine Learning",
        "description": "Evaluate core Python, Pandas/NumPy data manipulation, and Scikit-learn ML concepts.",
        "duration_minutes": 15,
        "questions": [
            ("Python", "Which Python data structure provides O(1) average-case key lookup?", ["List", "Dictionary", "Tuple", "Linked List"], 1, "Beginner"),
            ("Data Science", "Which Pandas method drops rows containing missing (NaN) values?", ["fillna()", "dropna()", "isna()", "merge()"], 1, "Beginner"),
            ("Machine Learning", "Which metric is best suited for imbalanced binary classification?", ["R-squared", "F1-Score / PR-AUC", "Mean Squared Error", "Silhouette Score"], 1, "Intermediate"),
            ("Machine Learning", "What is the primary purpose of cross-validation?", ["Speed up GPU training", "Estimate out-of-sample generalization", "Compress model weights", "Normalize column names"], 1, "Intermediate"),
            ("SQL & PostgreSQL", "Which SQL clause filters grouped aggregate results?", ["WHERE", "HAVING", "ORDER BY", "DISTINCT"], 1, "Intermediate"),
        ],
    },
    {
        "title": "Full-Stack AI & Cloud Engineering Assessment",
        "category": "Web Development",
        "description": "Assess FastAPI, React hooks, Docker containers, and LangGraph multi-agent architecture.",
        "duration_minutes": 15,
        "questions": [
            ("FastAPI & REST APIs", "Which library does FastAPI use for request/response schema validation?", ["Jinja2", "Pydantic", "BeautifulSoup", "Celery"], 1, "Beginner"),
            ("React.js & Tailwind", "Which React hook triggers side effects after component render?", ["useMemo", "useEffect", "useRef", "useReducer"], 1, "Beginner"),
            ("Deep Learning & GenAI", "In LangGraph, what defines the shared memory passed between agent nodes?", ["TypedDict / State schema", "CSS stylesheet", "SQL view", "Nginx proxy"], 0, "Intermediate"),
            ("Cloud & Docker", "Which file orchestrates multi-container Postgres, backend, and frontend services?", ["package.json", "docker-compose.yml", "pytest.ini", "tsconfig.json"], 1, "Beginner"),
            ("Problem Solving", "What is the time complexity of binary search on a sorted array?", ["O(n)", "O(n log n)", "O(log n)", "O(1)"], 2, "Beginner"),
        ],
    },
    {
        "title": "Programming Foundations (Python, TypeScript & Git)",
        "category": "Programming",
        "description": "Test core programming principles, type safety, OOP design, and Git version control.",
        "duration_minutes": 15,
        "questions": [
            ("Python", "What does a Python list comprehension `[x*2 for x in nums if x > 0]` return?", ["A generator object", "A new filtered and transformed list", "A dictionary", "A tuple"], 1, "Beginner"),
            ("TypeScript", "Which TypeScript keyword defines a reusable object shape contract?", ["interface", "module", "package", "macro"], 0, "Beginner"),
            ("Java & OOP", "Which OOP principle allows a subclass to provide a specific implementation of a parent method?", ["Encapsulation", "Polymorphism (Overriding)", "Compilation", "Serialization"], 1, "Intermediate"),
            ("Git & GitHub", "Which Git command creates and switches to a new branch in one step?", ["git checkout -b feature", "git merge feature", "git clone feature", "git status -b"], 0, "Beginner"),
            ("Problem Solving", "Which data structure follows Last-In, First-Out (LIFO) order?", ["Queue", "Stack", "Hash Table", "Binary Tree"], 1, "Beginner"),
        ],
    },
    {
        "title": "Database Engineering & PostgreSQL Assessment",
        "category": "Database",
        "description": "Assess relational modeling, SQL joins, indexing, constraints, and NoSQL concepts.",
        "duration_minutes": 12,
        "questions": [
            ("SQL & PostgreSQL", "Which constraint guarantees every row in a column references a valid row in another table?", ["CHECK", "FOREIGN KEY", "DEFAULT", "INDEX"], 1, "Beginner"),
            ("SQL & PostgreSQL", "What is the primary benefit of a B-Tree index on a frequently queried column?", ["Compresses images", "Speeds up SELECT lookups and range queries", "Deletes duplicate rows automatically", "Encrypts passwords"], 1, "Intermediate"),
            ("SQL & PostgreSQL", "Which JOIN returns all rows from the left table and matched rows from the right table?", ["INNER JOIN", "LEFT JOIN", "CROSS JOIN", "SELF JOIN"], 1, "Beginner"),
            ("MongoDB & NoSQL", "In MongoDB, records are stored in which format?", ["Fixed CSV rows", "BSON / JSON-like documents", "XML spreadsheets", "Binary flat arrays"], 1, "Beginner"),
        ],
    },
    {
        "title": "Cloud Computing, Docker & AWS Readiness Quiz",
        "category": "Cloud Computing",
        "description": "Measure containerization, IAM security, managed databases, and cloud deployment skills.",
        "duration_minutes": 12,
        "questions": [
            ("Cloud & Docker", "What is the difference between a Docker image and a Docker container?", ["They are identical", "An image is a read-only template; a container is a running instance", "A container is stored on GitHub; an image runs in Chrome", "Images only work on Windows"], 1, "Beginner"),
            ("AWS Cloud Fundamentals", "Which AWS service manages user permissions, roles, and access policies?", ["Amazon S3", "AWS IAM", "Amazon EC2", "Amazon Route 53"], 1, "Beginner"),
            ("AWS Cloud Fundamentals", "Which AWS service is designed for durable object storage?", ["Amazon S3", "AWS Lambda", "Amazon VPC", "CloudWatch"], 0, "Beginner"),
            ("Cloud & Docker", "Why use healthchecks in docker-compose.yml for PostgreSQL?", ["To style containers", "To ensure dependent backend services wait until Postgres is ready", "To increase image size", "To disable authentication"], 1, "Intermediate"),
        ],
    },
    {
        "title": "Communication, Teamwork & Problem Solving Assessment",
        "category": "Communication",
        "description": "Evaluate technical communication, agile collaboration, and structured analytical reasoning.",
        "duration_minutes": 10,
        "questions": [
            ("Communication", "What makes a technical architecture explanation effective for stakeholders?", ["Using unexplained acronyms", "Connecting technical decisions to clear outcomes and trade-offs", "Skipping diagrams", "Hiding limitations"], 1, "Beginner"),
            ("Teamwork & Collaboration", "What is the primary goal of a constructive code review?", ["Criticizing authors", "Improving code quality, correctness, and shared team knowledge", "Delaying releases", "Rewriting unrelated files"], 1, "Beginner"),
            ("Critical Thinking", "When debugging an unexpected API 500 error, what is the best first step?", ["Guess and edit random UI files", "Check server logs, network response, and reproduce with minimal input", "Delete the database", "Ignore the error"], 1, "Beginner"),
            ("Problem Solving", "Why break a complex software feature into small, testable modules?", ["To increase file count", "To isolate responsibilities, reduce bugs, and simplify testing", "To slow down compilation", "To avoid documentation"], 1, "Beginner"),
        ],
    },
]


def seed_database(db: Session) -> None:
    """Populate initial skills, career roles, learning resources, assessments, and demo users."""
    skill_map: dict[str, Skill] = {}
    for name, s_type, cat, desc in DEFAULT_SKILLS:
        skill = db.execute(select(Skill).where(Skill.name == name)).scalar_one_or_none()
        if skill is None:
            skill = Skill(name=name, skill_type=s_type, category=cat, description=desc)
            db.add(skill)
            db.flush()
        else:
            skill.category = cat
            skill.skill_type = s_type
        skill_map[name] = skill

    for role_data in DEFAULT_CAREER_ROLES:
        role = db.execute(select(CareerRole).where(CareerRole.title == role_data["title"])).scalar_one_or_none()
        if role is None:
            role = CareerRole(
                title=role_data["title"],
                description=role_data["description"],
                industry=role_data["industry"],
                avg_salary_range=role_data["avg_salary_range"],
                demand_level=role_data["demand_level"],
                tags=role_data["tags"],
            )
            db.add(role)
            db.flush()
            for skill_name, req_lvl in role_data["requirements"].items():
                db.add(
                    CareerRequiredSkill(
                        career_role_id=role.id,
                        skill_id=skill_map[skill_name].id,
                        required_level=req_lvl,
                        importance_weight=1.2 if req_lvl >= 85 else 1.0,
                    )
                )

    for title, provider, s_name, r_type, diff, hrs, url in DEFAULT_RESOURCES:
        existing_res = db.execute(select(LearningResource).where(LearningResource.title == title)).scalar_one_or_none()
        if existing_res is None:
            db.add(
                LearningResource(
                    title=title,
                    provider=provider,
                    skill_id=skill_map[s_name].id if s_name in skill_map else None,
                    skill_name=s_name,
                    resource_type=r_type,
                    difficulty=diff,
                    estimated_hours=hrs,
                    url=url,
                )
            )

    for ass_data in DEFAULT_ASSESSMENTS:
        ass = db.execute(select(Assessment).where(Assessment.title == ass_data["title"])).scalar_one_or_none()
        if ass is None:
            ass = Assessment(
                title=ass_data["title"],
                category=ass_data["category"],
                description=ass_data["description"],
                duration_minutes=ass_data["duration_minutes"],
            )
            db.add(ass)
            db.flush()
            for s_name, q_text, opts, correct_idx, diff in ass_data["questions"]:
                db.add(
                    AssessmentQuestion(
                        assessment_id=ass.id,
                        skill_id=skill_map[s_name].id if s_name in skill_map else None,
                        question_text=q_text,
                        options=opts,
                        correct_option_index=correct_idx,
                        difficulty=diff,
                        weight=20,
                    )
                )
    db.flush()

    # Demo Admin
    admin = db.execute(select(User).where(User.email == "admin@skillsync.ai")).scalar_one_or_none()
    if admin is None:
        db.add(
            User(
                full_name="Dr. Elena Vance",
                email="admin@skillsync.ai",
                password_hash=hash_password("Admin@123"),
                role="admin",
            )
        )
        db.flush()

    # Demo Students
    demo_students = [
        {
            "full_name": "Priya Sharma",
            "email": "priya@skillsync.ai",
            "university": "National Institute of Technology",
            "degree": "B.Tech Computer Science & Engineering",
            "semester": "8th Semester",
            "cgpa": 8.9,
            "location": "Bengaluru, India",
            "phone": "+91 98765 43210",
            "bio": "Final-year B.Tech student building multi-agent AI platforms and predictive ML pipelines.",
            "certifications": ["AWS Cloud Practitioner", "DeepLearning.AI Machine Learning Specialization"],
            "projects": [
                {"title": "AI Student Skill Management Platform", "description": "LangGraph + FastAPI + React system", "tech_stack": ["Python", "FastAPI", "React", "PostgreSQL"]},
                {"title": "Customer Churn Predictor", "description": "Scikit-learn ensemble pipeline", "tech_stack": ["Python", "Pandas", "Scikit-learn"]},
            ],
            "interests": ["Data Science", "Machine Learning", "Python", "GenAI"],
            "target_career_role": "Data Scientist",
            "skills": {
                "Python": 88,
                "Data Science": 82,
                "Machine Learning": 78,
                "Deep Learning & GenAI": 68,
                "SQL & PostgreSQL": 74,
                "FastAPI & REST APIs": 84,
                "React.js & Tailwind": 72,
                "Cloud & Docker": 55,
                "Communication": 76,
                "Problem Solving": 84,
            },
        },
        {
            "full_name": "Aarav Patel",
            "email": "aarav@skillsync.ai",
            "university": "IIT Hyderabad",
            "degree": "B.Tech Artificial Intelligence",
            "semester": "8th Semester",
            "cgpa": 9.1,
            "location": "Hyderabad, India",
            "phone": "+91 98111 22334",
            "bio": "ML engineer focused on LLM orchestration and scalable backend inference.",
            "certifications": ["TensorFlow Developer Certificate"],
            "projects": [{"title": "Multi-Agent RAG Assistant", "description": "LangGraph workflow", "tech_stack": ["Python", "LangGraph"]}],
            "interests": ["AI", "Machine Learning", "Deep Learning", "GenAI"],
            "target_career_role": "AI/ML Engineer",
            "skills": {
                "Python": 90,
                "Data Science": 82,
                "Machine Learning": 88,
                "Deep Learning & GenAI": 84,
                "FastAPI & REST APIs": 80,
                "Cloud & Docker": 78,
                "Communication": 75,
                "Problem Solving": 86,
            },
        },
        {
            "full_name": "Maya Chen",
            "email": "maya@skillsync.ai",
            "university": "VIT Vellore",
            "degree": "B.Tech Software Engineering",
            "semester": "7th Semester",
            "cgpa": 8.6,
            "location": "Chennai, India",
            "phone": "+91 98222 33445",
            "bio": "Full-stack developer exploring React dashboards and FastAPI microservices.",
            "certifications": ["Meta Front-End Developer"],
            "projects": [{"title": "Campus Career Portal", "description": "React + FastAPI portal", "tech_stack": ["React", "FastAPI"]}],
            "interests": ["React", "FastAPI", "Full-Stack", "Web Development"],
            "target_career_role": "Full-Stack AI Developer",
            "skills": {
                "Python": 78,
                "FastAPI & REST APIs": 84,
                "React.js & Tailwind": 90,
                "SQL & PostgreSQL": 76,
                "Deep Learning & GenAI": 62,
                "Communication": 82,
                "Problem Solving": 80,
            },
        },
    ]

    first_assessment = db.execute(select(Assessment)).scalars().first()
    for stu_data in demo_students:
        user = db.execute(select(User).where(User.email == stu_data["email"])).scalar_one_or_none()
        if user is not None:
            continue
        user = User(
            full_name=stu_data["full_name"],
            email=stu_data["email"],
            password_hash=hash_password("Student@123"),
            role="student",
        )
        db.add(user)
        db.flush()

        db.add(
            StudentProfile(
                user_id=user.id,
                phone=stu_data["phone"],
                location=stu_data["location"],
                university=stu_data["university"],
                degree=stu_data["degree"],
                semester=stu_data["semester"],
                cgpa=stu_data["cgpa"],
                bio=stu_data["bio"],
                certifications=stu_data["certifications"],
                projects=stu_data["projects"],
                interests=stu_data["interests"],
                target_career_role=stu_data["target_career_role"],
            )
        )
        for s_name, lvl in stu_data["skills"].items():
            if s_name in skill_map:
                db.add(
                    StudentSkill(
                        user_id=user.id,
                        skill_id=skill_map[s_name].id,
                        proficiency_level=lvl,
                        years_experience=1.5,
                        source="verified",
                    )
                )

        if first_assessment and stu_data["email"] == "priya@skillsync.ai":
            attempt = AssessmentAttempt(
                user_id=user.id,
                assessment_id=first_assessment.id,
                answers={"1": 1, "2": 1, "3": 1, "4": 1, "5": 1},
                score_percentage=100.0,
            )
            db.add(attempt)
            db.flush()
            db.add(
                AssessmentResult(
                    attempt_id=attempt.id,
                    user_id=user.id,
                    total_questions=5,
                    correct_answers=5,
                    score_percentage=100.0,
                    skill_breakdown={"Python": 100, "Data Science": 100, "Machine Learning": 100, "SQL & PostgreSQL": 100},
                    strengths=["Python", "Data Science", "Machine Learning", "SQL & PostgreSQL"],
                    weaknesses=[],
                    ai_explanation="Strong conceptual mastery across Python, Pandas, ML evaluation, and SQL aggregation.",
                )
            )

        db.flush()
        state = run_multi_agent_pipeline(db, user_id=user.id, target_career_role=stu_data["target_career_role"])

        if stu_data["email"] == "priya@skillsync.ai" and state.get("roadmap_id"):
            tasks = db.execute(
                select(RoadmapTask).where(RoadmapTask.roadmap_id == state["roadmap_id"])
            ).scalars().all()
            presets = [85, 65, 45]
            for idx, task in enumerate(tasks[:3]):
                pct = presets[idx]
                task.progress_percentage = pct
                task.status = "completed" if pct >= 100 else "in_progress"
            db.flush()

    db.commit()
