"""Initialize local SQLite dev preview database and run idempotent seeder."""

import asyncio
import sys
from pathlib import Path

from sqlalchemy import text

ROOT_DIR = Path(__file__).resolve().parents[1]
BACKEND_DIR = ROOT_DIR / "backend"
for path in (str(ROOT_DIR), str(BACKEND_DIR)):
    if path not in sys.path:
        sys.path.insert(0, path)

import app.models  # noqa: F401, E402
from app.core.database import AsyncSessionLocal, Base, engine  # noqa: E402
from app.models import IssuedCertificate, StudentProfile  # noqa: E402
from app.services.certificate_service import backfill_legacy_certificate_if_needed  # noqa: E402
from sqlalchemy import select  # noqa: E402

from database.seeds.seed_data import seed_database  # noqa: E402


async def _ensure_sqlite_columns() -> None:
    if engine.dialect.name != "sqlite":
        return
    async with engine.begin() as conn:
        cols_res = await conn.execute(text("PRAGMA table_info(student_profiles)"))
        existing_cols = {row[1] for row in cols_res.fetchall()}
        if "certifications" not in existing_cols:
            await conn.execute(
                text("ALTER TABLE student_profiles ADD COLUMN certifications JSON NOT NULL DEFAULT '[]'")
            )
        if "projects" not in existing_cols:
            await conn.execute(
                text("ALTER TABLE student_profiles ADD COLUMN projects JSON NOT NULL DEFAULT '[]'")
            )
        if "resume_file_name" not in existing_cols:
            await conn.execute(
                text("ALTER TABLE student_profiles ADD COLUMN resume_file_name VARCHAR(255)")
            )
        if "resume_stored_file" not in existing_cols:
            await conn.execute(
                text("ALTER TABLE student_profiles ADD COLUMN resume_stored_file VARCHAR(255)")
            )
        if "resume_uploaded_at" not in existing_cols:
            await conn.execute(
                text("ALTER TABLE student_profiles ADD COLUMN resume_uploaded_at DATETIME")
            )
        if "resume_data" not in existing_cols:
            await conn.execute(
                text("ALTER TABLE student_profiles ADD COLUMN resume_data JSON")
            )
        if "academic_no" not in existing_cols:
            await conn.execute(
                text("ALTER TABLE student_profiles ADD COLUMN academic_no VARCHAR(40)")
            )
            await conn.execute(
                text(
                    "CREATE UNIQUE INDEX IF NOT EXISTS ix_student_profiles_academic_no ON student_profiles (academic_no)"
                )
            )
        if "expected_academic_no" not in existing_cols:
            await conn.execute(
                text("ALTER TABLE student_profiles ADD COLUMN expected_academic_no VARCHAR(40)")
            )
        if "academic_no_verified" not in existing_cols:
            await conn.execute(
                text(
                    "ALTER TABLE student_profiles ADD COLUMN academic_no_verified BOOLEAN NOT NULL DEFAULT 0"
                )
            )
        if "academic_no_locked" not in existing_cols:
            await conn.execute(
                text(
                    "ALTER TABLE student_profiles ADD COLUMN academic_no_locked BOOLEAN NOT NULL DEFAULT 0"
                )
            )
        res_cols_res = await conn.execute(text("PRAGMA table_info(learning_resources)"))
        existing_res_cols = {row[1] for row in res_cols_res.fetchall()}
        if "youtube_url" not in existing_res_cols:
            await conn.execute(
                text("ALTER TABLE learning_resources ADD COLUMN youtube_url VARCHAR(500)")
            )
        if "theory_notes" not in existing_res_cols:
            await conn.execute(
                text("ALTER TABLE learning_resources ADD COLUMN theory_notes TEXT")
            )
        goal_cols_res = await conn.execute(text("PRAGMA table_info(learning_goals)"))
        existing_goal_cols = {row[1] for row in goal_cols_res.fetchall()}
        if "priority" not in existing_goal_cols:
            await conn.execute(
                text("ALTER TABLE learning_goals ADD COLUMN priority VARCHAR(20) NOT NULL DEFAULT 'medium'")
            )
        if "updated_at" not in existing_goal_cols:
            await conn.execute(
                text("ALTER TABLE learning_goals ADD COLUMN updated_at DATETIME")
            )
        aq_cols_res = await conn.execute(text("PRAGMA table_info(assessment_questions)"))
        existing_aq_cols = {row[1] for row in aq_cols_res.fetchall()}
        if "module_number" not in existing_aq_cols:
            await conn.execute(
                text("ALTER TABLE assessment_questions ADD COLUMN module_number INTEGER NOT NULL DEFAULT 1")
            )
        att_cols_res = await conn.execute(text("PRAGMA table_info(assessment_attempts)"))
        existing_att_cols = {row[1] for row in att_cols_res.fetchall()}
        if "module_number" not in existing_att_cols:
            await conn.execute(
                text("ALTER TABLE assessment_attempts ADD COLUMN module_number INTEGER NOT NULL DEFAULT 1")
            )
        if "integrity_status" not in existing_att_cols:
            await conn.execute(
                text("ALTER TABLE assessment_attempts ADD COLUMN integrity_status VARCHAR(40) NOT NULL DEFAULT 'clean'")
            )
        if "proctor_violations" not in existing_att_cols:
            await conn.execute(
                text("ALTER TABLE assessment_attempts ADD COLUMN proctor_violations INTEGER NOT NULL DEFAULT 0")
            )
        if "proctor_events" not in existing_att_cols:
            await conn.execute(
                text("ALTER TABLE assessment_attempts ADD COLUMN proctor_events JSON NOT NULL DEFAULT '[]'")
            )


async def _backfill_legacy_certificates() -> None:
    async with AsyncSessionLocal() as session:
        existing_ids = set(
            (await session.execute(select(IssuedCertificate.certificate_id))).scalars().all()
        )
        profiles = (await session.execute(select(StudentProfile))).scalars().all()
        for prof in profiles:
            for item in prof.certifications or []:
                if isinstance(item, dict) and item.get("certificate_id"):
                    cid = str(item["certificate_id"]).strip().upper()
                    if cid not in existing_ids:
                        rec = await backfill_legacy_certificate_if_needed(session, cid)
                        if rec:
                            existing_ids.add(rec.certificate_id)


async def init_and_seed() -> None:
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    await _ensure_sqlite_columns()
    await seed_database()
    await _backfill_legacy_certificates()


if __name__ == "__main__":
    asyncio.run(init_and_seed())
