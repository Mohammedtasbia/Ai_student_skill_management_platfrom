"""Skill assessments router for students."""

import uuid

from app.core.database import get_db
from app.core.dependencies import get_current_student_profile, get_current_user, require_student
from app.models import StudentProfile, User
from app.schemas.assessment import (
    AssessmentAttemptResponse,
    AssessmentDetailResponse,
    AssessmentSubmitRequest,
    AssessmentSummaryResponse,
)
from app.services.assessment_service import (
    get_assessment_for_taking,
    get_or_issue_assessment_certificate_file,
    list_published_assessments,
    list_student_attempts,
    submit_assessment_attempt,
)
from fastapi import APIRouter, Depends, Query
from fastapi.responses import FileResponse
from sqlalchemy.ext.asyncio import AsyncSession

router = APIRouter(prefix="/assessments", tags=["Assessments"])


@router.get("", response_model=list[AssessmentSummaryResponse])
async def list_assessments(
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> list[AssessmentSummaryResponse]:
    return await list_published_assessments(db, user=user)


@router.get("/attempts/me", response_model=list[AssessmentAttemptResponse])
async def get_my_attempts(
    profile: StudentProfile = Depends(get_current_student_profile),
    db: AsyncSession = Depends(get_db),
) -> list[AssessmentAttemptResponse]:
    return await list_student_attempts(db, profile)


@router.get("/{assessment_id}", response_model=AssessmentDetailResponse)
async def get_assessment_detail(
    assessment_id: uuid.UUID,
    module_number: int = Query(default=1, ge=1, le=2),
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> AssessmentDetailResponse:
    return await get_assessment_for_taking(db, assessment_id, module_number=module_number, user=user)


@router.post("/{assessment_id}/submit", response_model=AssessmentAttemptResponse)
async def submit_assessment(
    assessment_id: uuid.UUID,
    payload: AssessmentSubmitRequest,
    user: User = Depends(require_student),
    profile: StudentProfile = Depends(get_current_student_profile),
    db: AsyncSession = Depends(get_db),
) -> AssessmentAttemptResponse:
    return await submit_assessment_attempt(db, user, profile, assessment_id, payload)


@router.get("/{assessment_id}/certificate")
async def download_assessment_certificate(
    assessment_id: uuid.UUID,
    user: User = Depends(require_student),
    profile: StudentProfile = Depends(get_current_student_profile),
    db: AsyncSession = Depends(get_db),
) -> FileResponse:
    file_path, file_name = await get_or_issue_assessment_certificate_file(
        db, user, profile, assessment_id
    )
    return FileResponse(path=file_path, filename=file_name, media_type="application/pdf")
