"""Student reports & export router."""

from app.core.database import get_db
from app.core.dependencies import get_current_student_profile, require_student
from app.models import StudentProfile, User
from app.schemas.report import StudentReportSummary
from app.services.report_service import generate_student_report, student_report_to_csv
from fastapi import APIRouter, Depends, Query
from fastapi.responses import Response
from sqlalchemy.ext.asyncio import AsyncSession

router = APIRouter(prefix="/reports", tags=["Reports"])


@router.get("/student/summary", response_model=StudentReportSummary)
async def get_student_summary_report(
    user: User = Depends(require_student),
    profile: StudentProfile = Depends(get_current_student_profile),
    db: AsyncSession = Depends(get_db),
) -> StudentReportSummary:
    return await generate_student_report(db, user, profile)


@router.get("/student/export")
async def export_student_report(
    format: str = Query(default="csv", pattern="^(csv|json)$"),
    user: User = Depends(require_student),
    profile: StudentProfile = Depends(get_current_student_profile),
    db: AsyncSession = Depends(get_db),
) -> Response:
    report = await generate_student_report(db, user, profile)
    if format == "json":
        return Response(
            content=report.model_dump_json(indent=2),
            media_type="application/json",
            headers={"Content-Disposition": 'attachment; filename="skillvista_student_report.json"'},
        )
    csv_body = student_report_to_csv(report)
    return Response(
        content=csv_body,
        media_type="text/csv",
        headers={"Content-Disposition": 'attachment; filename="skillvista_student_report.csv"'},
    )
