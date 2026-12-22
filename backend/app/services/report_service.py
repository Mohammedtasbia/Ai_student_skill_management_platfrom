"""Student report generation and export formatting service."""

import csv
import io

from app.models import Assessment, AssessmentAttempt, LearningRoadmap, StudentProfile, User
from app.schemas.report import StudentReportSummary
from app.services.gap_calculator_service import rank_careers_for_student
from app.services.student_service import get_student_profile_detail
from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload


async def generate_student_report(
    db: AsyncSession, user: User, profile: StudentProfile
) -> StudentReportSummary:
    detail = await get_student_profile_detail(db, user, profile)
    skills = detail.skills
    overall_score = (
        round(sum(s.combined_score for s in skills) / len(skills), 1) if skills else 0.0
    )

    attempts_res = await db.execute(
        select(AssessmentAttempt)
        .options(selectinload(AssessmentAttempt.assessment).selectinload(Assessment.skill))
        .where(AssessmentAttempt.student_id == profile.id)
        .order_by(desc(AssessmentAttempt.completed_at))
    )
    attempts = attempts_res.scalars().all()
    passed_count = sum(1 for a in attempts if a.passed)

    rm_res = await db.execute(
        select(LearningRoadmap)
        .options(selectinload(LearningRoadmap.items))
        .where(LearningRoadmap.student_id == profile.id)
        .order_by(desc(LearningRoadmap.created_at))
        .limit(1)
    )
    latest_rm = rm_res.scalar_one_or_none()
    rm_completion = 0.0
    if latest_rm and latest_rm.items:
        rm_completion = round(
            sum(i.progress_percent for i in latest_rm.items) / len(latest_rm.items), 1
        )

    matches = await rank_careers_for_student(db, profile, limit=5)

    return StudentReportSummary(
        student_name=profile.full_name,
        email=user.email,
        is_demo=user.is_demo,
        cgpa=profile.cgpa,
        overall_skill_score=overall_score,
        assessments_completed=len(attempts),
        assessments_passed=passed_count,
        roadmap_completion_percent=rm_completion,
        skills=[s.model_dump(mode="json") for s in skills],
        assessment_history=[
            {
                "assessment_title": a.assessment.title if a.assessment else "Assessment",
                "skill": a.assessment.skill.name if a.assessment and a.assessment.skill else "",
                "score_percent": a.score_percent,
                "passed": a.passed,
                "completed_at": a.completed_at.isoformat(),
            }
            for a in attempts
        ],
        top_career_matches=[
            {
                "career_title": m.career_title,
                "domain": m.domain,
                "match_percent": m.combined_match_score,
                "readiness_score": m.readiness_score,
            }
            for m in matches
        ],
    )


def student_report_to_csv(report: StudentReportSummary) -> str:
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["Section", "Name / Title", "Category / Info", "Score / Value", "Status"])
    writer.writerow(["Profile", report.student_name, report.email, report.overall_skill_score, "Demo" if report.is_demo else "Verified"])
    for sk in report.skills:
        writer.writerow(["Skill", sk["skill_name"], sk["category"], sk["combined_score"], sk["source"]])
    for att in report.assessment_history:
        writer.writerow(["Assessment", att["assessment_title"], att["skill"], att["score_percent"], "Passed" if att["passed"] else "Needs Retry"])
    for car in report.top_career_matches:
        writer.writerow(["Career Match", car["career_title"], car["domain"], car["match_percent"], f"Readiness {car['readiness_score']}%"])
    return output.getvalue()
