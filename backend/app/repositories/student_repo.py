"""Reusable repository queries and profile completion calculations."""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.app.models.entities import StudentProfile, StudentSkill, User


def compute_profile_completion(profile: StudentProfile, skill_count: int) -> int:
    """Calculate profile completion percentage (0-100) from real saved fields."""
    checks = [
        bool(profile.phone.strip()),
        bool(profile.location.strip()),
        bool(profile.university.strip()),
        bool(profile.degree.strip()),
        bool(profile.bio.strip()),
        len(profile.certifications or []) > 0,
        len(profile.projects or []) > 0,
        len(profile.interests or []) > 0,
        bool(profile.target_career_role.strip()),
        skill_count >= 3,
    ]
    return round((sum(1 for c in checks if c) / len(checks)) * 100)


def get_or_create_profile(db: Session, user: User) -> StudentProfile:
    profile = db.execute(
        select(StudentProfile).where(StudentProfile.user_id == user.id)
    ).scalar_one_or_none()
    if profile is None:
        profile = StudentProfile(user_id=user.id)
        db.add(profile)
        db.flush()
    return profile


def refresh_profile_metrics(db: Session, user_id: int) -> tuple[int, float]:
    profile = db.execute(
        select(StudentProfile).where(StudentProfile.user_id == user_id)
    ).scalar_one_or_none()
    if profile is None:
        return 0, 0.0

    skills = db.execute(
        select(StudentSkill).where(StudentSkill.user_id == user_id)
    ).scalars().all()
    completion = compute_profile_completion(profile, len(skills))
    avg_score = round(sum(s.proficiency_level for s in skills) / len(skills), 1) if skills else 0.0

    profile.completion_percentage = completion
    profile.overall_skill_score = avg_score
    db.flush()
    return completion, avg_score
