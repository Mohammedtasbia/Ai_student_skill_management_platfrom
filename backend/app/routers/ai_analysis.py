"""AI Multi-Agent (LangGraph) analysis endpoints."""

from app.core.database import get_db
from app.core.dependencies import get_current_student_profile, require_student
from app.models import StudentProfile, User
from app.schemas.career import AIAnalysisRunResponse, AIAnalyzeRequest
from app.services.ai_orchestration_service import (
    execute_ai_student_analysis,
    get_latest_analysis_run,
    list_analysis_history,
)
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

router = APIRouter(prefix="/ai", tags=["AI Multi-Agent Engine"])


@router.post("/analyze", response_model=AIAnalysisRunResponse, status_code=201)
async def run_ai_analysis(
    payload: AIAnalyzeRequest,
    user: User = Depends(require_student),
    profile: StudentProfile = Depends(get_current_student_profile),
    db: AsyncSession = Depends(get_db),
) -> AIAnalysisRunResponse:
    run = await execute_ai_student_analysis(db, user, profile, payload.target_career_id)
    return AIAnalysisRunResponse.model_validate(run)


@router.get("/analysis/latest", response_model=AIAnalysisRunResponse)
async def latest_analysis(
    profile: StudentProfile = Depends(get_current_student_profile),
    db: AsyncSession = Depends(get_db),
) -> AIAnalysisRunResponse:
    run = await get_latest_analysis_run(db, profile)
    if not run:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No AI analysis has been run yet for this student.",
        )
    return AIAnalysisRunResponse.model_validate(run)


@router.get("/analysis/history", response_model=list[AIAnalysisRunResponse])
async def analysis_history(
    profile: StudentProfile = Depends(get_current_student_profile),
    db: AsyncSession = Depends(get_db),
) -> list[AIAnalysisRunResponse]:
    runs = await list_analysis_history(db, profile)
    return [AIAnalysisRunResponse.model_validate(r) for r in runs]
