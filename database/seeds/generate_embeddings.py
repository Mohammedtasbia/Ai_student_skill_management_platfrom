"""Populate pgvector embeddings for all active skills, careers, and learning resources."""

import asyncio
import sys
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.orm import selectinload

ROOT_DIR = Path(__file__).resolve().parents[2]
BACKEND_DIR = ROOT_DIR / "backend"
for path in (str(ROOT_DIR), str(BACKEND_DIR)):
    if path not in sys.path:
        sys.path.insert(0, path)

from app.core.database import AsyncSessionLocal  # noqa: E402
from app.models import Career, LearningResource, Skill  # noqa: E402

from ai_engine.embeddings import get_embedding_service  # noqa: E402


async def generate_all_embeddings() -> None:
    embedder = get_embedding_service()
    async with AsyncSessionLocal() as session:
        skills = (await session.execute(select(Skill))).scalars().all()
        for s in skills:
            text = f"{s.name} ({s.category}): {s.description or ''}"
            s.embedding = embedder.embed_text(text)

        careers = (
            await session.execute(
                select(Career).options(selectinload(Career.skill_requirements))
            )
        ).scalars().all()
        for c in careers:
            text = f"{c.title} in {c.domain}: {c.description}"
            c.embedding = embedder.embed_text(text)

        resources = (await session.execute(select(LearningResource))).scalars().all()
        for r in resources:
            text = f"{r.title} [{r.resource_type}, {r.difficulty}]: {r.description}"
            r.embedding = embedder.embed_text(text)

        await session.commit()
        print(
            f"Generated embeddings for {len(skills)} skills, "
            f"{len(careers)} careers, and {len(resources)} resources."
        )


if __name__ == "__main__":
    asyncio.run(generate_all_embeddings())
