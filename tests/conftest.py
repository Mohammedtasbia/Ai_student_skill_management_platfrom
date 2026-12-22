"""Pytest fixtures for isolated backend & AI integration testing."""

import asyncio
import os
import sys
from pathlib import Path

os.environ.setdefault("DISABLE_RUNTIME_EMBEDDINGS", "true")
os.environ.setdefault("ENABLE_BACKGROUND_SCHEDULER", "false")
from typing import AsyncGenerator

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

ROOT_DIR = Path(__file__).resolve().parents[1]
BACKEND_DIR = ROOT_DIR / "backend"
for p in (str(ROOT_DIR), str(BACKEND_DIR)):
    if p not in sys.path:
        sys.path.insert(0, p)

from app.core.database import Base, get_db  # noqa: E402
from app.core.security import hash_password  # noqa: E402
from app.main import app  # noqa: E402
from app.models import (  # noqa: E402
    Assessment,
    AssessmentQuestion,
    Career,
    CareerSkillRequirement,
    LearningResource,
    ResourceSkill,
    Skill,
    User,
)

TEST_DB_URL = "sqlite+aiosqlite:///:memory:"


@pytest.fixture(scope="session")
def event_loop():
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()


@pytest_asyncio.fixture
async def db_session() -> AsyncGenerator[AsyncSession, None]:
    engine = create_async_engine(TEST_DB_URL, echo=False)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    session_factory = async_sessionmaker(bind=engine, class_=AsyncSession, expire_on_commit=False)
    async with session_factory() as session:
        # Seed minimal deterministic catalog for tests
        py_skill = Skill(name="Python", category="Programming", description="Python core")
        sql_skill = Skill(name="SQL", category="Data", description="Relational databases")
        session.add_all([py_skill, sql_skill])
        await session.flush()

        career = Career(
            title="Python Backend Developer",
            domain="Software Engineering",
            description="Build scalable APIs in Python and SQL.",
        )
        session.add(career)
        await session.flush()
        session.add_all([
            CareerSkillRequirement(career_id=career.id, skill_id=py_skill.id, required_score=80.0, importance_weight=1.5),
            CareerSkillRequirement(career_id=career.id, skill_id=sql_skill.id, required_score=75.0, importance_weight=1.0),
        ])

        assessment = Assessment(
            skill_id=py_skill.id,
            title="Python Test Assessment",
            difficulty="intermediate",
            duration_minutes=15,
            passing_score=60.0,
            is_published=True,
        )
        session.add(assessment)
        await session.flush()
        session.add_all([
            AssessmentQuestion(
                assessment_id=assessment.id,
                question_text="2 + 2 in Python?",
                options=["3", "4", "5"],
                correct_answer="4",
                weight=1.0,
            ),
            AssessmentQuestion(
                assessment_id=assessment.id,
                question_text="Keyword to define a function?",
                options=["func", "def", "lambda"],
                correct_answer="def",
                weight=1.0,
            ),
        ])

        resource = LearningResource(
            title="FastAPI Production Guide",
            resource_type="course",
            provider="FastAPI",
            url="https://fastapi.tiangolo.com/",
            youtube_url="https://www.youtube.com/watch?v=iukOehU5aF4",
            difficulty="intermediate",
            duration_hours=10,
            description="Master async FastAPI and SQLAlchemy.",
        )
        session.add(resource)
        await session.flush()
        session.add(ResourceSkill(resource_id=resource.id, skill_id=py_skill.id, target_gain=20.0))

        admin = User(
            email="admin@example.com",
            password_hash=hash_password("AdminPass123!"),
            role="admin",
            is_active=True,
            is_demo=False,
        )
        session.add(admin)
        await session.commit()

        yield session

    await engine.dispose()


@pytest_asyncio.fixture
async def client(db_session: AsyncSession) -> AsyncGenerator[AsyncClient, None]:
    async def override_get_db() -> AsyncGenerator[AsyncSession, None]:
        yield db_session

    app.dependency_overrides[get_db] = override_get_db
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://testserver") as ac:
        yield ac
    app.dependency_overrides.clear()
