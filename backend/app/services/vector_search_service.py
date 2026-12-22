"""Semantic search service using Sentence Transformers and pgvector."""

import uuid
from typing import List

from app.models import LearningResource, ResourceSkill
from app.services.gap_calculator_service import cosine_similarity
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload


async def find_relevant_resources_for_gaps(
    db: AsyncSession,
    gap_skill_ids: List[uuid.UUID],
    query_embedding: List[float] | None = None,
    limit: int = 10,
) -> List[LearningResource]:
    """Retrieve curated learning resources matching gap skills and optional semantic query."""
    res = await db.execute(
        select(LearningResource)
        .options(selectinload(LearningResource.skill_links).selectinload(ResourceSkill.skill))
        .where(LearningResource.is_active.is_(True))
    )
    resources = res.scalars().all()
    gap_set = set(gap_skill_ids)

    scored: list[tuple[float, LearningResource]] = []
    for r in resources:
        linked_ids = {link.skill_id for link in r.skill_links}
        overlap_count = len(linked_ids & gap_set)
        if overlap_count == 0 and gap_set:
            # Allow semantic-only hits if embedding similarity is strong
            sim = cosine_similarity(query_embedding, list(r.embedding) if r.embedding else None)
            if sim < 62.0:
                continue
            score = sim * 0.5
        else:
            sim = (
                cosine_similarity(query_embedding, list(r.embedding) if r.embedding else None)
                if query_embedding and r.embedding
                else 65.0
            )
            score = overlap_count * 40.0 + sim * 0.6
        scored.append((score, r))

    scored.sort(key=lambda item: item[0], reverse=True)
    return [r for _, r in scored[:limit]]
