"""Skills taxonomy & catalog browsing router."""

from typing import Optional

from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.models import Skill, User
from app.schemas.assessment import SkillResponse
from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

router = APIRouter(prefix="/skills", tags=["Skills"])


@router.get("", response_model=list[SkillResponse])
async def list_skills(
    category: Optional[str] = Query(default=None),
    q: Optional[str] = Query(default=None),
    _: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> list[SkillResponse]:
    stmt = select(Skill).where(Skill.is_active.is_(True)).order_by(Skill.category, Skill.name)
    if category:
        stmt = stmt.where(Skill.category == category)
    res = await db.execute(stmt)
    skills = res.scalars().all()
    if q:
        q_low = q.lower()
        skills = [s for s in skills if q_low in s.name.lower() or q_low in (s.description or "").lower()]
    return [SkillResponse.model_validate(s) for s in skills]
