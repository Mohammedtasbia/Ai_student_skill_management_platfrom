"""Module 2 & 6: Student Profile Management and Student Dashboard APIs."""

from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.app.core.database import get_db
from backend.app.core.security import get_current_user
from backend.app.models.entities import (
    AssessmentAttempt,
    CareerRecommendation,
    LearningRoadmap,
    ProgressTracking,
    SkillGapResult,
    StudentSkill,
    User,
)
from backend.app.repositories.student_repo import (
    get_or_create_profile,
    refresh_profile_metrics,
)
from backend.app.schemas.schemas import (
    StudentProfileOut,
    StudentProfileUpdate,
    StudentSkillOut,
    UserOut,
)

router = APIRouter(prefix="/api/student", tags=["Module 2 & 6: Profile & Dashboard"])


def _serialize_profile(db: Session, user: User) -> StudentProfileOut:
    profile = get_or_create_profile(db, user)
    completion, avg_score = refresh_profile_metrics(db, user.id)
    db.commit()
    db.refresh(profile)

    skill_rows = db.execute(
        select(StudentSkill).where(StudentSkill.user_id == user.id).order_by(StudentSkill.proficiency_level.desc())
    ).scalars().all()
    skills_out = [
        StudentSkillOut(
            id=s.id,
            skill_id=s.skill_id,
            name=s.skill.name,
            skill_type=s.skill.skill_type,
            category=s.skill.category,
            proficiency_level=s.proficiency_level,
            years_experience=s.years_experience,
            source=s.source,
        )
        for s in skill_rows
    ]

    return StudentProfileOut(
        user=UserOut.model_validate(user),
        phone=profile.phone,
        location=profile.location,
        university=profile.university,
        degree=profile.degree,
        semester=profile.semester,
        cgpa=profile.cgpa,
        bio=profile.bio,
        certifications=profile.certifications or [],
        projects=profile.projects or [],
        interests=profile.interests or [],
        target_career_role=profile.target_career_role,
        completion_percentage=completion,
        overall_skill_score=avg_score,
        skills=skills_out,
    )


@router.get("/profile", response_model=StudentProfileOut)
def get_profile(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> StudentProfileOut:
    return _serialize_profile(db, current_user)


@router.put("/profile", response_model=StudentProfileOut)
def update_profile(
    payload: StudentProfileUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> StudentProfileOut:
    profile = get_or_create_profile(db, current_user)

    if payload.full_name is not None:
        current_user.full_name = payload.full_name.strip()
    if payload.phone is not None:
        profile.phone = payload.phone
    if payload.location is not None:
        profile.location = payload.location
    if payload.university is not None:
        profile.university = payload.university
    if payload.degree is not None:
        profile.degree = payload.degree
    if payload.semester is not None:
        profile.semester = payload.semester
    if payload.cgpa is not None:
        profile.cgpa = payload.cgpa
    if payload.bio is not None:
        profile.bio = payload.bio
    if payload.certifications is not None:
        profile.certifications = payload.certifications
    if payload.projects is not None:
        profile.projects = [p.model_dump() for p in payload.projects]
    if payload.interests is not None:
        profile.interests = payload.interests
    if payload.target_career_role is not None:
        profile.target_career_role = payload.target_career_role

    refresh_profile_metrics(db, current_user.id)
    db.commit()
    db.refresh(current_user)
    return _serialize_profile(db, current_user)


@router.get("/dashboard")
def get_dashboard(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    profile = get_or_create_profile(db, current_user)
    skills = db.execute(
        select(StudentSkill).where(StudentSkill.user_id == current_user.id)
    ).scalars().all()
    attempts = db.execute(
        select(AssessmentAttempt)
        .where(AssessmentAttempt.user_id == current_user.id)
        .order_by(AssessmentAttempt.submitted_at.desc())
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
    progress_history = db.execute(
        select(ProgressTracking)
        .where(ProgressTracking.user_id == current_user.id)
        .order_by(ProgressTracking.recorded_at.asc())
        .limit(10)
    ).scalars().all()

    technical_count = sum(1 for s in skills if s.skill.skill_type == "technical")
    soft_count = sum(1 for s in skills if s.skill.skill_type == "soft")

    recent_activities = [
        {
            "type": "assessment",
            "title": f"Completed {a.assessment.title} ({a.score_percentage}%)",
            "timestamp": a.submitted_at.isoformat(),
        }
        for a in attempts[:3]
    ]
    for p in reversed(progress_history[-3:]):
        recent_activities.append(
            {
                "type": "progress",
                "title": p.note,
                "timestamp": p.recorded_at.isoformat(),
            }
        )

    return {
        "full_name": current_user.full_name,
        "first_name": current_user.full_name.split(" ")[0],
        "target_career_role": profile.target_career_role,
        "profile_completion": profile.completion_percentage,
        "total_skills": len(skills),
        "technical_skills_count": technical_count,
        "soft_skills_count": soft_count,
        "completed_assessments": len(attempts),
        "overall_skill_score": round(profile.overall_skill_score, 1),
        "roadmap_completion": round(roadmap.completion_percentage, 1) if roadmap else 0.0,
        "roadmap_task_count": len(roadmap.tasks) if roadmap else 0,
        "gap_count": sum(1 for g in gaps if g.gap_score < 0),
        "skill_chart_data": [
            {"name": s.skill.name, "level": s.proficiency_level, "type": s.skill.skill_type}
            for s in skills
        ],
        "top_careers": [
            {"title": c.career_role.title, "match_score": c.match_score}
            for c in careers[:3]
        ],
        "skill_gaps_preview": [
            {
                "skill_name": g.skill_name,
                "current_level": g.current_level,
                "required_level": g.required_level,
                "gap_score": g.gap_score,
                "priority": g.priority,
            }
            for g in sorted(gaps, key=lambda x: x.gap_score)[:4]
        ],
        "progress_history": [
            {
                "date": p.recorded_at.strftime("%b %d"),
                "skill_score": p.overall_skill_score,
                "roadmap_completion": p.roadmap_completion,
            }
            for p in progress_history
        ],
        "recent_activities": recent_activities[:5],
    }
