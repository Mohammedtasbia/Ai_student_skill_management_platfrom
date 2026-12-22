"""Learning roadmaps, curated resources, and progress tracking router."""

import uuid

from app.core.database import get_db
from app.core.dependencies import get_current_student_profile, get_current_user, require_student
from app.models import ActivityLog, LearningResource, ResourceSkill, StudentProfile, User
from app.schemas.career import (
    AIAnalyzeRequest,
    LearningGoalCreate,
    LearningGoalResponse,
    LearningGoalUpdate,
    LearningResourceResponse,
    ProgressOverviewResponse,
    RoadmapItemResponse,
    RoadmapItemUpdate,
    RoadmapResponse,
)
from app.schemas.student import ActivityItemResponse
from app.services.ai_orchestration_service import get_latest_analysis_run
from app.services.roadmap_service import (
    create_learning_goal,
    create_roadmap_from_analysis_or_gaps,
    delete_learning_goal,
    get_student_progress_overview,
    list_learning_goals,
    list_student_roadmaps,
    mark_roadmap_item_opened,
    update_learning_goal,
    update_roadmap_item_progress,
)
from fastapi import APIRouter, Depends, Query
from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

router = APIRouter(tags=["Roadmaps & Progress"])


@router.get("/resources", response_model=list[LearningResourceResponse])
async def list_learning_resources(
    resource_type: str | None = Query(default=None),
    _: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> list[LearningResourceResponse]:
    stmt = (
        select(LearningResource)
        .options(selectinload(LearningResource.skill_links).selectinload(ResourceSkill.skill))
        .where(LearningResource.is_active.is_(True))
        .order_by(LearningResource.title)
    )
    if resource_type:
        stmt = stmt.where(LearningResource.resource_type == resource_type)
    res = await db.execute(stmt)
    return [
        LearningResourceResponse(
            id=r.id,
            title=r.title,
            resource_type=r.resource_type,
            provider=r.provider,
            url=r.url,
            youtube_url=r.youtube_url,
            difficulty=r.difficulty,
            duration_hours=r.duration_hours,
            description=r.description,
            theory_notes=r.theory_notes,
            is_active=r.is_active,
            skill_names=[lk.skill.name for lk in r.skill_links if lk.skill],
        )
        for r in res.scalars().all()
    ]


@router.get("/roadmaps/me", response_model=list[RoadmapResponse])
async def get_my_roadmaps(
    profile: StudentProfile = Depends(get_current_student_profile),
    db: AsyncSession = Depends(get_db),
) -> list[RoadmapResponse]:
    return await list_student_roadmaps(db, profile)


@router.post("/roadmaps/generate", response_model=RoadmapResponse, status_code=201)
async def generate_roadmap(
    payload: AIAnalyzeRequest,
    user: User = Depends(require_student),
    profile: StudentProfile = Depends(get_current_student_profile),
    db: AsyncSession = Depends(get_db),
) -> RoadmapResponse:
    latest_run = await get_latest_analysis_run(db, profile)
    return await create_roadmap_from_analysis_or_gaps(
        db,
        user,
        profile,
        career_id=payload.target_career_id,
        analysis_run=latest_run,
    )


@router.patch("/roadmaps/items/{item_id}", response_model=RoadmapItemResponse)
async def update_roadmap_item(
    item_id: uuid.UUID,
    payload: RoadmapItemUpdate,
    user: User = Depends(require_student),
    profile: StudentProfile = Depends(get_current_student_profile),
    db: AsyncSession = Depends(get_db),
) -> RoadmapItemResponse:
    return await update_roadmap_item_progress(db, user, profile, item_id, payload)


@router.post("/roadmaps/items/{item_id}/open", response_model=RoadmapItemResponse)
async def open_roadmap_item(
    item_id: uuid.UUID,
    user: User = Depends(require_student),
    profile: StudentProfile = Depends(get_current_student_profile),
    db: AsyncSession = Depends(get_db),
) -> RoadmapItemResponse:
    return await mark_roadmap_item_opened(db, user, profile, item_id)


@router.get("/progress/overview", response_model=ProgressOverviewResponse)
async def get_progress_overview(
    profile: StudentProfile = Depends(get_current_student_profile),
    db: AsyncSession = Depends(get_db),
) -> ProgressOverviewResponse:
    return await get_student_progress_overview(db, profile)


@router.get("/progress/goals", response_model=list[LearningGoalResponse])
async def get_goals(
    profile: StudentProfile = Depends(get_current_student_profile),
    db: AsyncSession = Depends(get_db),
) -> list[LearningGoalResponse]:
    return await list_learning_goals(db, profile)


@router.post("/progress/goals", response_model=LearningGoalResponse, status_code=201)
async def add_goal(
    payload: LearningGoalCreate,
    user: User = Depends(require_student),
    profile: StudentProfile = Depends(get_current_student_profile),
    db: AsyncSession = Depends(get_db),
) -> LearningGoalResponse:
    return await create_learning_goal(db, user, profile, payload)


@router.patch("/progress/goals/{goal_id}", response_model=LearningGoalResponse)
async def patch_goal(
    goal_id: uuid.UUID,
    payload: LearningGoalUpdate,
    user: User = Depends(require_student),
    profile: StudentProfile = Depends(get_current_student_profile),
    db: AsyncSession = Depends(get_db),
) -> LearningGoalResponse:
    return await update_learning_goal(db, user, profile, goal_id, payload)


@router.delete("/progress/goals/{goal_id}", status_code=204)
async def remove_goal(
    goal_id: uuid.UUID,
    user: User = Depends(require_student),
    profile: StudentProfile = Depends(get_current_student_profile),
    db: AsyncSession = Depends(get_db),
) -> None:
    await delete_learning_goal(db, user, profile, goal_id)


@router.get("/progress/activity", response_model=list[ActivityItemResponse])
async def get_my_activity(
    user: User = Depends(require_student),
    db: AsyncSession = Depends(get_db),
) -> list[ActivityItemResponse]:
    res = await db.execute(
        select(ActivityLog)
        .where(ActivityLog.user_id == user.id)
        .order_by(desc(ActivityLog.created_at))
        .limit(25)
    )
    return [ActivityItemResponse.model_validate(a) for a in res.scalars().all()]
