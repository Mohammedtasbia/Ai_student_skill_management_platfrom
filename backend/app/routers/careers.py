"""Careers catalog and deterministic skill gap router."""

import uuid

from app.core.database import get_db
from app.core.dependencies import get_current_student_profile, get_current_user
from app.models import Career, CareerSkillRequirement, StudentProfile, User
from app.schemas.career import CareerGapResponse, CareerResponse, CareerSkillReqItem
from app.services.gap_calculator_service import calculate_career_gap, rank_careers_for_student
from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

router = APIRouter(prefix="/careers", tags=["Careers"])


@router.get("", response_model=list[CareerResponse])
async def list_careers(
    _: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> list[CareerResponse]:
    res = await db.execute(
        select(Career)
        .options(
            selectinload(Career.skill_requirements).selectinload(CareerSkillRequirement.skill)
        )
        .where(Career.is_active.is_(True))
        .order_by(Career.title)
    )
    careers = res.scalars().all()
    return [
        CareerResponse(
            id=c.id,
            title=c.title,
            domain=c.domain,
            description=c.description,
            salary_range=c.salary_range,
            growth_outlook=c.growth_outlook,
            is_active=c.is_active,
            requirements=[
                CareerSkillReqItem(
                    skill_id=req.skill_id,
                    skill_name=req.skill.name,
                    required_score=req.required_score,
                    importance_weight=req.importance_weight,
                )
                for req in c.skill_requirements
                if req.skill
            ],
        )
        for c in careers
    ]


@router.get("/recommendations/me", response_model=list[CareerGapResponse])
async def get_my_career_recommendations(
    profile: StudentProfile = Depends(get_current_student_profile),
    db: AsyncSession = Depends(get_db),
) -> list[CareerGapResponse]:
    return await rank_careers_for_student(db, profile, limit=6)


@router.get("/{career_id}/gap", response_model=CareerGapResponse)
async def get_career_gap(
    career_id: uuid.UUID,
    profile: StudentProfile = Depends(get_current_student_profile),
    db: AsyncSession = Depends(get_db),
) -> CareerGapResponse:
    return await calculate_career_gap(db, profile, career_id)
