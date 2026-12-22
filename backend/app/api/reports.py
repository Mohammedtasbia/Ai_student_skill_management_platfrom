"""Module 8: Report Generation and Downloadable ReportLab PDF APIs."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.app.core.database import get_db
from backend.app.core.security import get_current_user
from backend.app.models.entities import (
    AssessmentAttempt,
    CareerRecommendation,
    LearningRoadmap,
    Report,
    SkillGapResult,
    StudentProfile,
    StudentSkill,
    User,
)
from backend.app.schemas.schemas import ReportGenerateRequest, ReportOut
from backend.app.services.pdf_service import build_report_pdf

router = APIRouter(prefix="/api/reports", tags=["Module 8: Reports & PDF"])


@router.get("", response_model=list[ReportOut])
def list_my_reports(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[ReportOut]:
    rows = db.execute(
        select(Report).where(Report.user_id == current_user.id).order_by(Report.id.desc())
    ).scalars().all()
    return [ReportOut.model_validate(r) for r in rows]


@router.post("/generate", response_model=ReportOut, status_code=status.HTTP_201_CREATED)
def generate_report(
    payload: ReportGenerateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ReportOut:
    profile = db.execute(
        select(StudentProfile).where(StudentProfile.user_id == current_user.id)
    ).scalar_one_or_none()
    skills = db.execute(
        select(StudentSkill).where(StudentSkill.user_id == current_user.id)
    ).scalars().all()
    gaps = db.execute(
        select(SkillGapResult).where(SkillGapResult.user_id == current_user.id)
    ).scalars().all()
    careers = db.execute(
        select(CareerRecommendation)
        .where(CareerRecommendation.user_id == current_user.id)
        .order_by(CareerRecommendation.match_score.desc())
    ).scalars().all()
    roadmap = db.execute(
        select(LearningRoadmap).where(LearningRoadmap.user_id == current_user.id)
    ).scalars().first()
    attempts = db.execute(
        select(AssessmentAttempt).where(AssessmentAttempt.user_id == current_user.id)
    ).scalars().all()

    r_type = payload.report_type
    title_map = {
        "comprehensive": "Comprehensive Skill & Career Report",
        "student_performance": "Student Performance Report",
        "skill_analysis": "AI Skill Analysis Report",
        "skill_gap": "Skill Gap Analysis Report",
        "career_recommendation": "Career Recommendation Report",
        "learning_progress": "Learning Progress Report",
    }

    lines = [f"# {title_map[r_type]} — {current_user.full_name}", ""]
    if r_type in ("comprehensive", "student_performance", "skill_analysis"):
        lines.append("## Skill Proficiency Summary")
        for s in skills:
            lines.append(f"- **{s.skill.name}** ({s.skill.skill_type}): {s.proficiency_level}%")
        lines.append("")

    if r_type in ("comprehensive", "skill_gap"):
        lines.append("## Target Role Skill Gaps")
        for g in sorted(gaps, key=lambda x: x.gap_score):
            lines.append(f"- **{g.skill_name}**: Current {g.current_level}% vs Required {g.required_level}% (Gap {g.gap_score}%, {g.priority})")
        lines.append("")

    if r_type in ("comprehensive", "career_recommendation"):
        lines.append("## Career Recommendations")
        for c in careers:
            lines.append(f"- **{c.career_role.title}** — {c.match_score}% match ({c.rationale})")
        lines.append("")

    if r_type in ("comprehensive", "learning_progress", "student_performance") and roadmap:
        lines.append("## Learning Roadmap Progress")
        lines.append(f"- Overall Roadmap Completion: {roadmap.completion_percentage}%")
        for t in roadmap.tasks:
            lines.append(f"- **{t.title}** ({t.skill_name}): {t.progress_percentage}% [{t.status}]")
        lines.append("")

    report = Report(
        user_id=current_user.id,
        report_type=r_type,
        title=f"{title_map[r_type]} — {profile.target_career_role if profile else 'Student'}",
        content_markdown="\n".join(lines),
        metrics={
            "overall_skill_score": round(profile.overall_skill_score, 1) if profile else 0.0,
            "profile_completion": profile.completion_percentage if profile else 0,
            "completed_assessments": len(attempts),
            "roadmap_completion": roadmap.completion_percentage if roadmap else 0.0,
            "top_career": careers[0].career_role.title if careers else "N/A",
        },
    )
    db.add(report)
    db.commit()
    db.refresh(report)
    return ReportOut.model_validate(report)


@router.get("/{report_id}/pdf")
def download_report_pdf(
    report_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Response:
    report = db.execute(select(Report).where(Report.id == report_id)).scalar_one_or_none()
    if report is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Report not found")
    if report.user_id != current_user.id and current_user.role not in ("admin", "professor"):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not authorized to download this report")

    owner = db.execute(select(User).where(User.id == report.user_id)).scalar_one()
    pdf_bytes = build_report_pdf(report, owner)
    filename = f"skillsync_report_{report.id}.pdf"
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )
