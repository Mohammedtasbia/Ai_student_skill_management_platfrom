"""Student profile, academic records, self-ratings, and dashboard aggregation service."""

import re
import uuid
from pathlib import Path

from app.models import (
    AcademicRecord,
    AcademicRollRegistry,
    ActivityLog,
    AIAnalysisRun,
    AssessmentAttempt,
    LearningGoal,
    LearningRoadmap,
    Skill,
    StudentProfile,
    StudentSkill,
    User,
)
from app.schemas.student import (
    AcademicNoVerifyResponse,
    AcademicRecordCreate,
    AcademicRecordResponse,
    ActivityItemResponse,
    StudentDashboardResponse,
    StudentProfileResponse,
    StudentProfileUpdate,
    StudentSkillItem,
    StudentSkillsBulkUpdate,
)
from app.services.gap_calculator_service import rank_careers_for_student
from app.services.resume_service import serialize_resume_insights
from fastapi import HTTPException, UploadFile, status
from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

_DUMMY_ROLLS = {
    "01234",
    "12345",
    "012345",
    "123456",
    "1234567",
    "12345678",
    "123456789",
    "987654",
    "9876543",
    "98765432",
    "000000",
    "111111",
}


def normalize_and_validate_academic_no_format(raw_roll_no: str) -> str:
    """Validate and normalize an Academic / Roll Number string."""
    cleaned = (raw_roll_no or "").strip().upper()
    if not cleaned:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Wrong Roll Number! Academic / Roll Number cannot be empty.",
        )
    if any(ch.isspace() for ch in cleaned):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Wrong Roll Number! Spaces are not allowed in an Academic / Roll Number.",
        )
    if len(cleaned) < 5 or len(cleaned) > 20:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Wrong Roll Number! Academic / Roll Number must be 5 to 20 characters (e.g., 22281A0501).",
        )
    if not re.fullmatch(r"[A-Z0-9][A-Z0-9-]{3,18}[A-Z0-9]", cleaned) or "--" in cleaned:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Wrong Roll Number! Only letters (A-Z), numbers (0-9), and hyphens (-) are allowed.",
        )
    digit_count = sum(ch.isdigit() for ch in cleaned)
    if digit_count < 3:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Wrong Roll Number! Must include at least 3 numeric digits (e.g., 22281A0501 or 20240012).",
        )
    compact = cleaned.replace("-", "")
    if len(set(compact)) <= 1 or compact in _DUMMY_ROLLS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Wrong Roll Number! That looks like a placeholder or invalid Roll Number.",
        )
    return cleaned


async def verify_academic_no_for_student(
    db: AsyncSession,
    raw_roll_no: str,
    *,
    profile: StudentProfile | None = None,
    user_email: str | None = None,
) -> tuple[str, bool]:
    """Validate format, uniqueness, and Admin/Registry match for a student's Roll No."""
    normalized = normalize_and_validate_academic_no_format(raw_roll_no)
    email_lower = (user_email or "").strip().lower()

    # Check if another student already holds this academic_no
    dup_stmt = select(StudentProfile).where(StudentProfile.academic_no == normalized)
    if profile is not None:
        dup_stmt = dup_stmt.where(StudentProfile.id != profile.id)
    if (await db.execute(dup_stmt)).scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Wrong Roll Number! Academic Roll Number '{normalized}' is already registered to another student.",
        )

    # Check if another student has this roll number officially assigned
    exp_stmt = select(StudentProfile).where(StudentProfile.expected_academic_no == normalized)
    if profile is not None:
        exp_stmt = exp_stmt.where(StudentProfile.id != profile.id)
    if (await db.execute(exp_stmt)).scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Wrong Roll Number! Academic Roll Number '{normalized}' is officially assigned to another student.",
        )

    # Check email-bound entry in Official Roll Registry
    email_reg = None
    if email_lower:
        email_reg = (
            await db.execute(
                select(AcademicRollRegistry).where(
                    AcademicRollRegistry.student_email == email_lower,
                    AcademicRollRegistry.is_active.is_(True),
                )
            )
        ).scalar_one_or_none()

    official_roll = (
        (profile.expected_academic_no if profile and profile.expected_academic_no else None)
        or (email_reg.roll_no if email_reg else None)
    )
    if official_roll and normalized != official_roll:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Wrong Roll Number! '{normalized}' does not match your official assigned Academic Roll Number.",
        )

    if profile and profile.academic_no and normalized != profile.academic_no:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=(
                f"Wrong Roll Number! '{normalized}' does not match your registered "
                f"Academic Roll Number ({profile.academic_no}). Contact Admin to update it."
            ),
        )

    roll_reg = (
        await db.execute(
            select(AcademicRollRegistry).where(
                AcademicRollRegistry.roll_no == normalized,
                AcademicRollRegistry.is_active.is_(True),
            )
        )
    ).scalar_one_or_none()
    if roll_reg and roll_reg.student_email and email_lower and roll_reg.student_email.lower() != email_lower:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Wrong Roll Number! '{normalized}' belongs to another student in the official Roll Registry.",
        )

    is_verified = bool(
        (official_roll and normalized == official_roll)
        or (roll_reg is not None)
    )
    return normalized, is_verified


def compute_combined_skill_score(
    self_rating: float | None,
    assessed_score: float | None,
) -> tuple[float, str]:
    """Deterministically blend self-rating and verified assessment score.

    Verified assessments carry 75% weight when both exist; assessment-only is 100%.
    """
    if assessed_score is not None and self_rating is not None:
        return round(0.75 * assessed_score + 0.25 * self_rating, 1), "assessment"
    if assessed_score is not None:
        return round(assessed_score, 1), "assessment"
    if self_rating is not None:
        return round(self_rating, 1), "self"
    return 0.0, "none"


async def get_student_profile_detail(
    db: AsyncSession, user: User, profile: StudentProfile
) -> StudentProfileResponse:
    skills_res = await db.execute(
        select(StudentSkill)
        .options(selectinload(StudentSkill.skill))
        .where(StudentSkill.student_id == profile.id)
    )
    student_skills = skills_res.scalars().all()

    academics_res = await db.execute(
        select(AcademicRecord)
        .where(AcademicRecord.student_id == profile.id)
        .order_by(desc(AcademicRecord.created_at))
    )
    academics = academics_res.scalars().all()

    return StudentProfileResponse(
        id=profile.id,
        user_id=profile.user_id,
        email=user.email,
        is_demo=user.is_demo,
        full_name=profile.full_name,
        academic_no=profile.academic_no,
        academic_no_verified=bool(profile.academic_no_verified),
        academic_no_locked=bool(profile.academic_no_locked),
        expected_academic_no_set=bool(profile.expected_academic_no),
        university=profile.university,
        degree=profile.degree,
        major=profile.major,
        graduation_year=profile.graduation_year,
        cgpa=profile.cgpa,
        interests=profile.interests or [],
        certifications=profile.certifications or [],
        projects=profile.projects or [],
        career_goal=profile.career_goal,
        bio=profile.bio,
        avatar_url=profile.avatar_url,
        resume=serialize_resume_insights(profile),
        updated_at=profile.updated_at,
        skills=[
            StudentSkillItem(
                skill_id=ss.skill_id,
                skill_name=ss.skill.name,
                category=ss.skill.category,
                self_rating=ss.self_rating,
                assessed_score=ss.assessed_score,
                combined_score=ss.combined_score,
                source=ss.source,
            )
            for ss in student_skills
            if ss.skill
        ],
        academic_records=[AcademicRecordResponse.model_validate(a) for a in academics],
    )


async def update_student_profile(
    db: AsyncSession,
    user: User,
    profile: StudentProfile,
    payload: StudentProfileUpdate,
) -> StudentProfileResponse:
    updates = payload.model_dump(exclude_unset=True)
    if "academic_no" in updates:
        raw_roll = updates.pop("academic_no")
        if raw_roll is None or not str(raw_roll).strip():
            if profile.academic_no or profile.academic_no_locked or profile.expected_academic_no:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Wrong Roll Number! Your registered Academic Roll Number cannot be removed once saved.",
                )
            profile.academic_no = None
            profile.academic_no_verified = False
        else:
            normalized_roll, is_verified = await verify_academic_no_for_student(
                db,
                str(raw_roll),
                profile=profile,
                user_email=user.email,
            )
            profile.academic_no = normalized_roll
            profile.academic_no_verified = is_verified
            profile.academic_no_locked = True

    for field, value in updates.items():
        setattr(profile, field, value)

    db.add(
        ActivityLog(
            user_id=user.id,
            action_type="profile_updated",
            description="Updated student profile and career preferences",
            metadata_json={"fields": list(payload.model_dump(exclude_unset=True).keys())},
        )
    )
    await db.commit()
    await db.refresh(profile)
    return await get_student_profile_detail(db, user, profile)


async def verify_student_academic_no(
    db: AsyncSession,
    user: User,
    profile: StudentProfile,
    raw_roll_no: str,
) -> AcademicNoVerifyResponse:
    """Verify an entered Academic Roll Number against official/saved student records."""
    normalized, is_verified = await verify_academic_no_for_student(
        db,
        raw_roll_no,
        profile=profile,
        user_email=user.email,
    )
    if profile.academic_no and normalized != profile.academic_no:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Wrong Roll Number! '{normalized}' does not match your saved Academic Roll Number ({profile.academic_no}).",
        )
    msg = (
        f"Roll Number '{normalized}' matches your official verified Academic Record."
        if is_verified
        else (
            f"Roll Number '{normalized}' matches your saved Academic Roll Number."
            if profile.academic_no == normalized
            else f"Roll Number '{normalized}' has a valid format and is available."
        )
    )
    return AcademicNoVerifyResponse(
        valid=True,
        verified=is_verified or (profile.academic_no == normalized),
        academic_no=normalized,
        message=msg,
    )


ALLOWED_CERT_EXTENSIONS = {".pdf", ".png", ".jpg", ".jpeg", ".webp"}
MAX_CERT_BYTES = 5 * 1024 * 1024
CERT_UPLOAD_ROOT = Path(__file__).resolve().parents[2] / "uploads" / "certifications"


def _sanitize_filename(name: str) -> str:
    base = Path(name or "certificate").name
    cleaned = re.sub(r"[^A-Za-z0-9._-]", "_", base)
    return cleaned[:100] or "certificate"


async def upload_student_certificate(
    db: AsyncSession,
    user: User,
    profile: StudentProfile,
    file: UploadFile,
    title: str,
    issuer: str = "",
    credential_url: str = "",
) -> StudentProfileResponse:
    orig_name = file.filename or "certificate.pdf"
    ext = Path(orig_name).suffix.lower()
    if ext not in ALLOWED_CERT_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Unsupported file type. Upload PDF, PNG, JPG, or WEBP.",
        )

    content = await file.read()
    if len(content) == 0:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Uploaded file is empty.")
    if len(content) > MAX_CERT_BYTES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Certificate file exceeds the 5 MB limit.",
        )

    student_dir = CERT_UPLOAD_ROOT / str(profile.id)
    student_dir.mkdir(parents=True, exist_ok=True)
    safe_orig = _sanitize_filename(orig_name)
    stored_file = f"{uuid.uuid4().hex}_{safe_orig}"
    (student_dir / stored_file).write_bytes(content)

    existing = list(profile.certifications or [])
    existing.append(
        {
            "title": title.strip() or Path(orig_name).stem,
            "issuer": issuer.strip(),
            "credential_url": credential_url.strip(),
            "file_name": safe_orig,
            "stored_file": stored_file,
        }
    )
    profile.certifications = existing
    db.add(
        ActivityLog(
            user_id=user.id,
            action_type="certification_uploaded",
            description=f"Uploaded certificate: {title.strip() or safe_orig}",
            metadata_json={"file_name": safe_orig},
        )
    )
    await db.commit()
    await db.refresh(profile)
    return await get_student_profile_detail(db, user, profile)


def resolve_student_certificate_path(profile: StudentProfile, stored_file: str) -> Path:
    safe_name = Path(stored_file).name
    if safe_name != stored_file:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid filename.")
    student_dir = (CERT_UPLOAD_ROOT / str(profile.id)).resolve()
    file_path = (student_dir / safe_name).resolve()
    if not str(file_path).startswith(str(student_dir)) or not file_path.is_file():
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Certificate file not found.")
    return file_path


async def add_academic_record(
    db: AsyncSession,
    user: User,
    profile: StudentProfile,
    payload: AcademicRecordCreate,
) -> AcademicRecordResponse:
    record = AcademicRecord(
        student_id=profile.id,
        course_code=payload.course_code.strip().upper(),
        course_name=payload.course_name.strip(),
        semester=payload.semester.strip(),
        grade=payload.grade.strip().upper(),
        credits=payload.credits,
        score_percent=payload.score_percent,
    )
    db.add(record)
    db.add(
        ActivityLog(
            user_id=user.id,
            action_type="academic_added",
            description=f"Added academic course {record.course_code} ({record.grade})",
            metadata_json={"course_code": record.course_code},
        )
    )
    await db.commit()
    await db.refresh(record)
    return AcademicRecordResponse.model_validate(record)


async def delete_academic_record(
    db: AsyncSession,
    profile: StudentProfile,
    record_id: uuid.UUID,
) -> None:
    res = await db.execute(
        select(AcademicRecord).where(
            AcademicRecord.id == record_id, AcademicRecord.student_id == profile.id
        )
    )
    record = res.scalar_one_or_none()
    if not record:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Academic record not found.")
    await db.delete(record)
    await db.commit()


async def bulk_update_student_skills(
    db: AsyncSession,
    user: User,
    profile: StudentProfile,
    payload: StudentSkillsBulkUpdate,
) -> list[StudentSkillItem]:
    for item in payload.skills:
        skill_res = await db.execute(select(Skill).where(Skill.id == item.skill_id))
        skill = skill_res.scalar_one_or_none()
        if not skill:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Skill {item.skill_id} not found.",
            )

        ss_res = await db.execute(
            select(StudentSkill).where(
                StudentSkill.student_id == profile.id,
                StudentSkill.skill_id == item.skill_id,
            )
        )
        ss = ss_res.scalar_one_or_none()
        if ss:
            ss.self_rating = item.self_rating
            combined, source = compute_combined_skill_score(ss.self_rating, ss.assessed_score)
            ss.combined_score = combined
            ss.source = source
        else:
            combined, source = compute_combined_skill_score(item.self_rating, None)
            db.add(
                StudentSkill(
                    student_id=profile.id,
                    skill_id=item.skill_id,
                    self_rating=item.self_rating,
                    combined_score=combined,
                    source=source,
                )
            )

    db.add(
        ActivityLog(
            user_id=user.id,
            action_type="skills_updated",
            description=f"Updated {len(payload.skills)} self-assessed skill ratings",
            metadata_json={"count": len(payload.skills)},
        )
    )
    await db.commit()

    refreshed = await get_student_profile_detail(db, user, profile)
    return refreshed.skills


async def get_student_dashboard_data(
    db: AsyncSession, user: User, profile: StudentProfile
) -> StudentDashboardResponse:
    profile_detail = await get_student_profile_detail(db, user, profile)
    skills = profile_detail.skills
    overall_score = (
        round(sum(s.combined_score for s in skills) / len(skills), 1) if skills else 0.0
    )

    attempts_res = await db.execute(
        select(AssessmentAttempt).where(AssessmentAttempt.student_id == profile.id)
    )
    attempts = attempts_res.scalars().all()

    goals_res = await db.execute(
        select(LearningGoal).where(
            LearningGoal.student_id == profile.id, LearningGoal.status == "active"
        )
    )
    active_goals = goals_res.scalars().all()

    roadmap_res = await db.execute(
        select(LearningRoadmap)
        .options(selectinload(LearningRoadmap.items))
        .where(LearningRoadmap.student_id == profile.id)
        .order_by(desc(LearningRoadmap.created_at))
        .limit(1)
    )
    latest_roadmap = roadmap_res.scalar_one_or_none()

    roadmap_progress = 0.0
    roadmap_preview = []
    if latest_roadmap and latest_roadmap.items:
        roadmap_progress = round(
            sum(item.progress_percent for item in latest_roadmap.items) / len(latest_roadmap.items),
            1,
        )
        roadmap_preview = [
            {
                "id": str(item.id),
                "week_number": item.week_number,
                "phase_title": item.phase_title,
                "status": item.status,
                "progress_percent": item.progress_percent,
            }
            for item in latest_roadmap.items[:4]
        ]

    career_matches = await rank_careers_for_student(db, profile, limit=4)

    latest_run_res = await db.execute(
        select(AIAnalysisRun)
        .where(
            AIAnalysisRun.student_id == profile.id,
            AIAnalysisRun.status == "completed",
        )
        .order_by(desc(AIAnalysisRun.created_at))
        .limit(1)
    )
    latest_run = latest_run_res.scalar_one_or_none()
    ai_insight = None
    if latest_run and latest_run.skill_analysis_output:
        ai_insight = latest_run.skill_analysis_output.get("executive_summary")

    logs_res = await db.execute(
        select(ActivityLog)
        .where(ActivityLog.user_id == user.id)
        .order_by(desc(ActivityLog.created_at))
        .limit(6)
    )
    logs = logs_res.scalars().all()

    return StudentDashboardResponse(
        student_name=profile.full_name,
        is_demo=user.is_demo,
        career_goal=profile.career_goal,
        overall_skill_score=overall_score,
        completed_assessments=len(attempts),
        active_goals=len(active_goals),
        roadmap_progress_percent=roadmap_progress,
        skills_breakdown=skills,
        top_career_matches=[
            {
                "career_id": str(c.career_id),
                "title": c.career_title,
                "domain": c.domain,
                "match_percent": c.combined_match_score,
                "readiness_score": c.readiness_score,
            }
            for c in career_matches
        ],
        latest_ai_insight=ai_insight,
        roadmap_preview=roadmap_preview,
        recent_activity=[ActivityItemResponse.model_validate(log) for log in logs],
    )
