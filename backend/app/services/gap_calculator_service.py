"""Deterministic skill gap calculation and career readiness scoring service."""

import math
import uuid

from app.models import Career, CareerSkillRequirement, StudentProfile, StudentSkill
from app.schemas.career import CareerGapResponse, SkillGapItemResponse
from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload


def classify_gap_severity(gap_points: float) -> str:
    if gap_points <= 0:
        return "met"
    if gap_points < 15:
        return "minor"
    if gap_points < 30:
        return "moderate"
    return "critical"


def cosine_similarity(vec_a: list[float] | None, vec_b: list[float] | None) -> float:
    """Compute normalized cosine similarity in [0, 100]. Returns 50.0 if embeddings unavailable."""
    if not vec_a or not vec_b or len(vec_a) != len(vec_b):
        return 50.0
    dot = sum(a * b for a, b in zip(vec_a, vec_b))
    norm_a = math.sqrt(sum(a * a for a in vec_a))
    norm_b = math.sqrt(sum(b * b for b in vec_b))
    if norm_a == 0 or norm_b == 0:
        return 50.0
    cos = max(0.0, min(1.0, dot / (norm_a * norm_b)))
    return round(cos * 100.0, 1)


def compute_career_gap_from_records(
    career: Career,
    student_skill_map: dict[uuid.UUID, float],
    semantic_fit_score: float = 50.0,
) -> CareerGapResponse:
    """Pure deterministic gap math for one career against a student's skill scores."""
    gaps: list[SkillGapItemResponse] = []
    weighted_attainment = 0.0
    total_weight = 0.0

    for req in career.skill_requirements:
        if not req.skill:
            continue
        current = float(student_skill_map.get(req.skill_id, 0.0))
        required = float(req.required_score)
        gap_points = round(max(0.0, required - current), 1)
        attainment = min(1.0, current / required) if required > 0 else 1.0
        weighted_attainment += attainment * req.importance_weight
        total_weight += req.importance_weight

        gaps.append(
            SkillGapItemResponse(
                skill_id=req.skill_id,
                skill_name=req.skill.name,
                category=req.skill.category,
                current_score=round(current, 1),
                required_score=round(required, 1),
                gap_points=gap_points,
                severity=classify_gap_severity(gap_points),
                importance_weight=req.importance_weight,
            )
        )

    gaps.sort(key=lambda g: (g.gap_points * g.importance_weight), reverse=True)
    readiness_score = round((weighted_attainment / total_weight) * 100.0, 1) if total_weight > 0 else 0.0
    combined_match = round(0.75 * readiness_score + 0.25 * semantic_fit_score, 1)

    return CareerGapResponse(
        career_id=career.id,
        career_title=career.title,
        domain=career.domain,
        readiness_score=readiness_score,
        semantic_fit_score=semantic_fit_score,
        combined_match_score=combined_match,
        gaps=gaps,
    )


async def get_student_skill_score_map(
    db: AsyncSession, student_id: uuid.UUID
) -> dict[uuid.UUID, float]:
    res = await db.execute(
        select(StudentSkill).where(StudentSkill.student_id == student_id)
    )
    return {ss.skill_id: ss.combined_score for ss in res.scalars().all()}


def _compute_interest_text_overlap(profile: StudentProfile, career: Career) -> float:
    """Fallback deterministic text alignment when vector embeddings are not yet generated."""
    terms = set()
    for interest in profile.interests or []:
        terms.update(w.lower() for w in interest.split() if len(w) > 2)
    if profile.career_goal:
        terms.update(w.lower() for w in profile.career_goal.split() if len(w) > 2)
    if profile.major:
        terms.update(w.lower() for w in profile.major.split() if len(w) > 2)
    resume_data = profile.resume_data or {}
    for item in resume_data.get("detected_interests", []):
        terms.update(w.lower() for w in str(item).split() if len(w) > 2)
    for sk in resume_data.get("detected_skills", []):
        name = sk.get("skill_name", "") if isinstance(sk, dict) else str(sk)
        terms.update(w.lower() for w in name.split() if len(w) > 2)
    if not terms:
        return 55.0

    career_text = f"{career.title} {career.domain} {career.description}".lower()
    hits = sum(1 for t in terms if t in career_text)
    ratio = min(1.0, hits / max(2, min(len(terms), 5)))
    return round(45.0 + ratio * 55.0, 1)


async def calculate_career_gap(
    db: AsyncSession,
    profile: StudentProfile,
    career_id: uuid.UUID,
    student_embedding: list[float] | None = None,
) -> CareerGapResponse:
    res = await db.execute(
        select(Career)
        .options(
            selectinload(Career.skill_requirements).selectinload(CareerSkillRequirement.skill)
        )
        .where(Career.id == career_id, Career.is_active.is_(True))
    )
    career = res.scalar_one_or_none()
    if not career:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Career not found.")

    skill_map = await get_student_skill_score_map(db, profile.id)
    if student_embedding and career.embedding:
        semantic_score = cosine_similarity(student_embedding, list(career.embedding))
    else:
        semantic_score = _compute_interest_text_overlap(profile, career)

    return compute_career_gap_from_records(career, skill_map, semantic_score)


async def rank_careers_for_student(
    db: AsyncSession,
    profile: StudentProfile,
    limit: int = 6,
    student_embedding: list[float] | None = None,
) -> list[CareerGapResponse]:
    res = await db.execute(
        select(Career)
        .options(
            selectinload(Career.skill_requirements).selectinload(CareerSkillRequirement.skill)
        )
        .where(Career.is_active.is_(True))
    )
    careers = res.scalars().all()
    skill_map = await get_student_skill_score_map(db, profile.id)

    ranked: list[CareerGapResponse] = []
    for career in careers:
        if student_embedding and career.embedding:
            sem = cosine_similarity(student_embedding, list(career.embedding))
        else:
            sem = _compute_interest_text_overlap(profile, career)
        ranked.append(compute_career_gap_from_records(career, skill_map, sem))

    ranked.sort(key=lambda c: c.combined_match_score, reverse=True)
    return ranked[:limit]
