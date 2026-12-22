"""Student profile, academic records, skills, and dashboard router."""

import uuid

from app.core.database import get_db
from app.core.dependencies import get_current_student_profile, require_student
from app.models import StudentProfile, User
from app.schemas.student import (
    AcademicNoVerifyRequest,
    AcademicNoVerifyResponse,
    AcademicRecordCreate,
    AcademicRecordResponse,
    ResumeInsightsResponse,
    ResumeSyncRequest,
    StudentDashboardResponse,
    StudentProfileResponse,
    StudentProfileUpdate,
    StudentSkillItem,
    StudentSkillsBulkUpdate,
)
from app.services.resume_service import (
    delete_student_resume,
    refresh_resume_recommendations,
    resolve_student_resume_path,
    sync_resume_to_profile,
    upload_and_analyze_resume,
)
from app.services.student_service import (
    add_academic_record,
    delete_academic_record,
    get_student_dashboard_data,
    get_student_profile_detail,
    resolve_student_certificate_path,
    update_student_profile,
    upload_student_certificate,
    verify_student_academic_no,
)
from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from fastapi.responses import FileResponse
from sqlalchemy.ext.asyncio import AsyncSession

router = APIRouter(prefix="/students", tags=["Students"])


@router.get("/me/profile", response_model=StudentProfileResponse)
async def get_my_profile(
    user: User = Depends(require_student),
    profile: StudentProfile = Depends(get_current_student_profile),
    db: AsyncSession = Depends(get_db),
) -> StudentProfileResponse:
    return await get_student_profile_detail(db, user, profile)


@router.put("/me/profile", response_model=StudentProfileResponse)
async def update_my_profile(
    payload: StudentProfileUpdate,
    user: User = Depends(require_student),
    profile: StudentProfile = Depends(get_current_student_profile),
    db: AsyncSession = Depends(get_db),
) -> StudentProfileResponse:
    return await update_student_profile(db, user, profile, payload)


@router.post("/me/verify-academic-no", response_model=AcademicNoVerifyResponse)
async def verify_my_academic_no(
    payload: AcademicNoVerifyRequest,
    user: User = Depends(require_student),
    profile: StudentProfile = Depends(get_current_student_profile),
    db: AsyncSession = Depends(get_db),
) -> AcademicNoVerifyResponse:
    return await verify_student_academic_no(db, user, profile, payload.academic_no)


@router.post("/me/certifications/upload", response_model=StudentProfileResponse, status_code=201)
async def upload_my_certificate(
    file: UploadFile = File(...),
    title: str = Form(""),
    issuer: str = Form(""),
    credential_url: str = Form(""),
    user: User = Depends(require_student),
    profile: StudentProfile = Depends(get_current_student_profile),
    db: AsyncSession = Depends(get_db),
) -> StudentProfileResponse:
    return await upload_student_certificate(
        db, user, profile, file, title=title, issuer=issuer, credential_url=credential_url
    )


@router.get("/me/certifications/files/{stored_file}")
async def get_my_certificate_file(
    stored_file: str,
    profile: StudentProfile = Depends(get_current_student_profile),
) -> FileResponse:
    file_path = resolve_student_certificate_path(profile, stored_file)
    return FileResponse(path=file_path, filename=stored_file)


@router.post("/me/resume/upload", response_model=StudentProfileResponse, status_code=201)
async def upload_my_resume(
    file: UploadFile = File(...),
    apply_to_profile: bool = Form(True),
    user: User = Depends(require_student),
    profile: StudentProfile = Depends(get_current_student_profile),
    db: AsyncSession = Depends(get_db),
) -> StudentProfileResponse:
    await upload_and_analyze_resume(db, user, profile, file, apply_to_profile=apply_to_profile)
    return await get_student_profile_detail(db, user, profile)


@router.get("/me/resume/file")
async def get_my_resume_file(
    profile: StudentProfile = Depends(get_current_student_profile),
) -> FileResponse:
    file_path = resolve_student_resume_path(profile)
    return FileResponse(path=file_path, filename=profile.resume_file_name or file_path.name)


@router.get("/me/resume/recommendations", response_model=ResumeInsightsResponse)
async def get_my_resume_recommendations(
    profile: StudentProfile = Depends(get_current_student_profile),
    db: AsyncSession = Depends(get_db),
) -> ResumeInsightsResponse:
    return await refresh_resume_recommendations(db, profile)


@router.post("/me/resume/sync", response_model=StudentProfileResponse)
async def sync_my_resume_to_profile(
    payload: ResumeSyncRequest,
    user: User = Depends(require_student),
    profile: StudentProfile = Depends(get_current_student_profile),
    db: AsyncSession = Depends(get_db),
) -> StudentProfileResponse:
    await sync_resume_to_profile(db, user, profile, payload)
    return await get_student_profile_detail(db, user, profile)


@router.delete("/me/resume", response_model=StudentProfileResponse)
async def remove_my_resume(
    user: User = Depends(require_student),
    profile: StudentProfile = Depends(get_current_student_profile),
    db: AsyncSession = Depends(get_db),
) -> StudentProfileResponse:
    await delete_student_resume(db, user, profile)
    return await get_student_profile_detail(db, user, profile)


@router.post("/me/academics", response_model=AcademicRecordResponse, status_code=201)
async def create_my_academic_record(
    payload: AcademicRecordCreate,
    user: User = Depends(require_student),
    profile: StudentProfile = Depends(get_current_student_profile),
    db: AsyncSession = Depends(get_db),
) -> AcademicRecordResponse:
    return await add_academic_record(db, user, profile, payload)


@router.delete("/me/academics/{record_id}", status_code=204)
async def remove_my_academic_record(
    record_id: uuid.UUID,
    profile: StudentProfile = Depends(get_current_student_profile),
    db: AsyncSession = Depends(get_db),
) -> None:
    await delete_academic_record(db, profile, record_id)


@router.put("/me/skills", response_model=list[StudentSkillItem])
async def update_my_skills(
    payload: StudentSkillsBulkUpdate,
    user: User = Depends(require_student),
    profile: StudentProfile = Depends(get_current_student_profile),
    db: AsyncSession = Depends(get_db),
) -> list[StudentSkillItem]:
    raise HTTPException(
        status_code=status.HTTP_403_FORBIDDEN,
        detail="Manual skill percentage editing is disabled. Skill scores are generated automatically from completed skill assessments.",
    )


@router.get("/me/dashboard", response_model=StudentDashboardResponse)
async def get_my_dashboard(
    user: User = Depends(require_student),
    profile: StudentProfile = Depends(get_current_student_profile),
    db: AsyncSession = Depends(get_db),
) -> StudentDashboardResponse:
    return await get_student_dashboard_data(db, user, profile)
