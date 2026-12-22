"""Administrator RBAC-protected management & analytics router."""

import uuid

from app.core.database import get_db
from app.core.dependencies import require_admin
from app.models import User
from app.schemas.assessment import (
    AssessmentAdminCreate,
    AssessmentSummaryResponse,
    SkillCreate,
    SkillResponse,
    SkillUpdate,
)
from app.schemas.career import (
    CareerCreate,
    CareerResponse,
    LearningResourceInput,
    LearningResourceResponse,
)
from app.schemas.certificate import (
    CertificateAuditLogResponse,
    CertificateRevokeRequest,
    IssuedCertificateResponse,
)
from app.schemas.report import AdminAnalyticsResponse, AdminOverviewResponse, AdminStudentListItem
from app.services.admin_service import (
    add_roll_registry_entry,
    admin_analytics_to_csv,
    assign_student_academic_no,
    compute_admin_analytics,
    create_assessment,
    create_career,
    create_learning_resource,
    create_skill,
    delete_assessment,
    delete_career,
    delete_learning_resource,
    delete_roll_registry_entry,
    delete_skill,
    get_admin_overview,
    list_all_students,
    list_roll_registry,
    toggle_student_active_status,
    update_career,
    update_learning_resource,
    update_skill,
)
from app.services.certificate_service import (
    get_certificate_audit_logs,
    list_all_certificates_admin,
    revoke_certificate_by_id,
)
from fastapi import APIRouter, Depends, Query
from fastapi.responses import Response
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

router = APIRouter(prefix="/admin", tags=["Admin"], dependencies=[Depends(require_admin)])


class StudentStatusPatch(BaseModel):
    is_active: bool


class StudentAcademicNoUpdate(BaseModel):
    expected_academic_no: str | None = None
    lock: bool = True
    sync_to_profile: bool = False


class RollRegistryCreate(BaseModel):
    roll_no: str
    student_email: str | None = None
    student_name: str | None = None


@router.get("/overview", response_model=AdminOverviewResponse)
async def admin_overview(
    _: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
) -> AdminOverviewResponse:
    return await get_admin_overview(db)


@router.get("/students", response_model=list[AdminStudentListItem])
async def admin_list_students(db: AsyncSession = Depends(get_db)) -> list[AdminStudentListItem]:
    return await list_all_students(db)


@router.patch("/students/{user_id}/status")
async def admin_toggle_student_status(
    user_id: uuid.UUID,
    payload: StudentStatusPatch,
    db: AsyncSession = Depends(get_db),
) -> dict:
    return await toggle_student_active_status(db, user_id, payload.is_active)


@router.put("/students/{user_id}/academic-no")
async def admin_set_student_academic_no(
    user_id: uuid.UUID,
    payload: StudentAcademicNoUpdate,
    db: AsyncSession = Depends(get_db),
) -> dict:
    return await assign_student_academic_no(
        db,
        user_id,
        expected_academic_no=payload.expected_academic_no,
        lock=payload.lock,
        sync_to_profile=payload.sync_to_profile,
    )


@router.get("/roll-registry")
async def admin_list_roll_registry(db: AsyncSession = Depends(get_db)) -> list[dict]:
    return await list_roll_registry(db)


@router.post("/roll-registry", status_code=201)
async def admin_add_roll_registry(
    payload: RollRegistryCreate,
    admin: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
) -> dict:
    return await add_roll_registry_entry(
        db,
        admin.id,
        roll_no=payload.roll_no,
        student_email=payload.student_email,
        student_name=payload.student_name,
    )


@router.delete("/roll-registry/{entry_id}", status_code=204)
async def admin_delete_roll_registry(
    entry_id: uuid.UUID, db: AsyncSession = Depends(get_db)
) -> None:
    await delete_roll_registry_entry(db, entry_id)


@router.post("/skills", response_model=SkillResponse, status_code=201)
async def admin_create_skill(
    payload: SkillCreate, db: AsyncSession = Depends(get_db)
) -> SkillResponse:
    skill = await create_skill(db, payload)
    return SkillResponse.model_validate(skill)


@router.put("/skills/{skill_id}", response_model=SkillResponse)
async def admin_update_skill(
    skill_id: uuid.UUID, payload: SkillUpdate, db: AsyncSession = Depends(get_db)
) -> SkillResponse:
    skill = await update_skill(db, skill_id, payload)
    return SkillResponse.model_validate(skill)


@router.delete("/skills/{skill_id}", status_code=204)
async def admin_delete_skill(skill_id: uuid.UUID, db: AsyncSession = Depends(get_db)) -> None:
    await delete_skill(db, skill_id)


@router.post("/assessments", response_model=AssessmentSummaryResponse, status_code=201)
async def admin_create_assessment(
    payload: AssessmentAdminCreate, db: AsyncSession = Depends(get_db)
) -> AssessmentSummaryResponse:
    a = await create_assessment(db, payload)
    return AssessmentSummaryResponse(
        id=a.id,
        skill_id=a.skill_id,
        skill_name="",
        title=a.title,
        description=a.description,
        difficulty=a.difficulty,
        duration_minutes=a.duration_minutes,
        passing_score=a.passing_score,
        question_count=len(payload.questions),
        is_published=a.is_published,
    )


@router.delete("/assessments/{assessment_id}", status_code=204)
async def admin_delete_assessment(
    assessment_id: uuid.UUID, db: AsyncSession = Depends(get_db)
) -> None:
    await delete_assessment(db, assessment_id)


@router.post("/careers", response_model=CareerResponse, status_code=201)
async def admin_create_career(
    payload: CareerCreate, db: AsyncSession = Depends(get_db)
) -> CareerResponse:
    c = await create_career(db, payload)
    return CareerResponse(
        id=c.id,
        title=c.title,
        domain=c.domain,
        description=c.description,
        salary_range=c.salary_range,
        growth_outlook=c.growth_outlook,
        is_active=c.is_active,
        requirements=[],
    )


@router.put("/careers/{career_id}", response_model=CareerResponse)
async def admin_update_career(
    career_id: uuid.UUID, payload: CareerCreate, db: AsyncSession = Depends(get_db)
) -> CareerResponse:
    c = await update_career(db, career_id, payload)
    return CareerResponse(
        id=c.id,
        title=c.title,
        domain=c.domain,
        description=c.description,
        salary_range=c.salary_range,
        growth_outlook=c.growth_outlook,
        is_active=c.is_active,
        requirements=[],
    )


@router.delete("/careers/{career_id}", status_code=204)
async def admin_delete_career(career_id: uuid.UUID, db: AsyncSession = Depends(get_db)) -> None:
    await delete_career(db, career_id)


@router.post("/resources", response_model=LearningResourceResponse, status_code=201)
async def admin_create_resource(
    payload: LearningResourceInput, db: AsyncSession = Depends(get_db)
) -> LearningResourceResponse:
    r = await create_learning_resource(db, payload)
    return LearningResourceResponse(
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
        skill_names=[],
    )


@router.put("/resources/{resource_id}", response_model=LearningResourceResponse)
async def admin_update_resource(
    resource_id: uuid.UUID, payload: LearningResourceInput, db: AsyncSession = Depends(get_db)
) -> LearningResourceResponse:
    r = await update_learning_resource(db, resource_id, payload)
    return LearningResourceResponse(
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
        skill_names=[],
    )


@router.delete("/resources/{resource_id}", status_code=204)
async def admin_delete_resource(
    resource_id: uuid.UUID, db: AsyncSession = Depends(get_db)
) -> None:
    await delete_learning_resource(db, resource_id)


@router.get("/analytics", response_model=AdminAnalyticsResponse)
async def admin_analytics(db: AsyncSession = Depends(get_db)) -> AdminAnalyticsResponse:
    return await compute_admin_analytics(db)


@router.get("/analytics/export")
async def admin_export_analytics(
    format: str = Query(default="csv", pattern="^(csv|json)$"),
    db: AsyncSession = Depends(get_db),
) -> Response:
    analytics = await compute_admin_analytics(db)
    if format == "json":
        return Response(
            content=analytics.model_dump_json(indent=2),
            media_type="application/json",
            headers={"Content-Disposition": 'attachment; filename="skillvista_admin_analytics.json"'},
        )
    return Response(
        content=admin_analytics_to_csv(analytics),
        media_type="text/csv",
        headers={"Content-Disposition": 'attachment; filename="skillvista_admin_analytics.csv"'},
    )


@router.get("/certificates", response_model=list[IssuedCertificateResponse])
async def admin_list_certificates(
    db: AsyncSession = Depends(get_db),
) -> list[IssuedCertificateResponse]:
    return await list_all_certificates_admin(db)


@router.post("/certificates/{certificate_id}/revoke", response_model=IssuedCertificateResponse)
async def admin_revoke_certificate(
    certificate_id: str,
    payload: CertificateRevokeRequest,
    admin_user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
) -> IssuedCertificateResponse:
    return await revoke_certificate_by_id(db, certificate_id, admin_user, payload.reason)


@router.get("/certificates/{certificate_id}/audit", response_model=list[CertificateAuditLogResponse])
async def admin_certificate_audit(
    certificate_id: str,
    db: AsyncSession = Depends(get_db),
) -> list[CertificateAuditLogResponse]:
    return await get_certificate_audit_logs(db, certificate_id)
