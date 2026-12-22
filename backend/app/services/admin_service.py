"""Administrative CRUD, student management, and platform-wide analytics service."""

import csv
import io
import uuid
from collections import Counter, defaultdict

from app.models import (
    AcademicRollRegistry,
    Assessment,
    AssessmentAttempt,
    AssessmentQuestion,
    Career,
    CareerSkillRequirement,
    LearningResource,
    ResourceSkill,
    Skill,
    StudentProfile,
    StudentSkill,
    User,
)
from app.schemas.assessment import AssessmentAdminCreate, SkillCreate, SkillUpdate
from app.schemas.career import CareerCreate, LearningResourceInput
from app.schemas.report import AdminAnalyticsResponse, AdminOverviewResponse, AdminStudentListItem
from app.services.embedding_helper import safe_embed_text
from app.services.student_service import normalize_and_validate_academic_no_format
from fastapi import HTTPException, status
from sqlalchemy import desc, func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload


async def get_admin_overview(db: AsyncSession) -> AdminOverviewResponse:
    total_students = (
        await db.execute(select(func.count(User.id)).where(User.role == "student"))
    ).scalar_one()
    demo_students = (
        await db.execute(
            select(func.count(User.id)).where(User.role == "student", User.is_demo.is_(True))
        )
    ).scalar_one()
    total_skills = (await db.execute(select(func.count(Skill.id)))).scalar_one()
    total_assessments = (await db.execute(select(func.count(Assessment.id)))).scalar_one()
    total_attempts = (await db.execute(select(func.count(AssessmentAttempt.id)))).scalar_one()
    total_careers = (await db.execute(select(func.count(Career.id)))).scalar_one()
    total_resources = (await db.execute(select(func.count(LearningResource.id)))).scalar_one()

    avg_skill = (await db.execute(select(func.avg(StudentSkill.combined_score)))).scalar_one() or 0.0
    avg_assess = (
        await db.execute(select(func.avg(AssessmentAttempt.score_percent)))
    ).scalar_one() or 0.0

    return AdminOverviewResponse(
        total_students=int(total_students),
        real_students=int(total_students - demo_students),
        demo_students=int(demo_students),
        total_skills=int(total_skills),
        total_assessments=int(total_assessments),
        total_assessment_attempts=int(total_attempts),
        total_careers=int(total_careers),
        total_resources=int(total_resources),
        avg_student_skill_score=round(float(avg_skill), 1),
        avg_assessment_score=round(float(avg_assess), 1),
    )


async def list_all_students(db: AsyncSession) -> list[AdminStudentListItem]:
    res = await db.execute(
        select(StudentProfile)
        .options(
            selectinload(StudentProfile.user),
            selectinload(StudentProfile.student_skills),
            selectinload(StudentProfile.assessment_attempts),
        )
        .order_by(StudentProfile.full_name)
    )
    profiles = res.scalars().all()
    items: list[AdminStudentListItem] = []
    for p in profiles:
        if not p.user or p.user.role != "student":
            continue
        scores = [ss.combined_score for ss in p.student_skills]
        avg_score = round(sum(scores) / len(scores), 1) if scores else 0.0
        items.append(
            AdminStudentListItem(
                id=p.id,
                user_id=p.user_id,
                email=p.user.email,
                full_name=p.full_name,
                academic_no=p.academic_no,
                expected_academic_no=p.expected_academic_no,
                academic_no_verified=bool(p.academic_no_verified),
                academic_no_locked=bool(p.academic_no_locked),
                major=p.major,
                cgpa=p.cgpa,
                career_goal=p.career_goal,
                is_active=p.user.is_active,
                is_demo=p.user.is_demo,
                avg_skill_score=avg_score,
                assessments_completed=len(p.assessment_attempts),
            )
        )
    return items


async def assign_student_academic_no(
    db: AsyncSession,
    user_id: uuid.UUID,
    expected_academic_no: str | None,
    lock: bool = True,
    sync_to_profile: bool = False,
) -> dict:
    """Assign, verify, or unlock a student's official Academic / Roll Number."""
    res = await db.execute(
        select(StudentProfile)
        .options(selectinload(StudentProfile.user))
        .where(StudentProfile.user_id == user_id)
    )
    profile = res.scalar_one_or_none()
    if not profile or not profile.user or profile.user.role != "student":
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Student not found.")

    raw = (expected_academic_no or "").strip()
    if not raw:
        profile.expected_academic_no = None
        profile.academic_no_locked = lock
        profile.academic_no_verified = False
        if sync_to_profile:
            profile.academic_no = None
        await db.commit()
        return {
            "user_id": str(user_id),
            "academic_no": profile.academic_no,
            "expected_academic_no": None,
            "academic_no_verified": profile.academic_no_verified,
            "academic_no_locked": profile.academic_no_locked,
        }

    normalized = normalize_and_validate_academic_no_format(raw)
    dup_prof = (
        await db.execute(
            select(StudentProfile).where(
                StudentProfile.id != profile.id,
                (StudentProfile.academic_no == normalized)
                | (StudentProfile.expected_academic_no == normalized),
            )
        )
    ).scalar_one_or_none()
    if dup_prof:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Wrong Roll Number! '{normalized}' is already assigned to another student.",
        )

    profile.expected_academic_no = normalized
    profile.academic_no_locked = lock
    if sync_to_profile:
        profile.academic_no = normalized
        profile.academic_no_verified = True
    else:
        profile.academic_no_verified = bool(profile.academic_no == normalized)

    # Sync with AcademicRollRegistry for email lookup consistency
    reg_existing = (
        await db.execute(
            select(AcademicRollRegistry).where(AcademicRollRegistry.roll_no == normalized)
        )
    ).scalar_one_or_none()
    if reg_existing:
        reg_existing.student_email = profile.user.email.lower()
        reg_existing.student_name = profile.full_name
        reg_existing.is_active = True
    else:
        db.add(
            AcademicRollRegistry(
                roll_no=normalized,
                student_email=profile.user.email.lower(),
                student_name=profile.full_name,
                is_active=True,
            )
        )

    await db.commit()
    return {
        "user_id": str(user_id),
        "academic_no": profile.academic_no,
        "expected_academic_no": profile.expected_academic_no,
        "academic_no_verified": profile.academic_no_verified,
        "academic_no_locked": profile.academic_no_locked,
    }


async def list_roll_registry(db: AsyncSession) -> list[dict]:
    res = await db.execute(
        select(AcademicRollRegistry).order_by(desc(AcademicRollRegistry.created_at))
    )
    rows = res.scalars().all()
    return [
        {
            "id": str(r.id),
            "roll_no": r.roll_no,
            "student_email": r.student_email,
            "student_name": r.student_name,
            "is_active": r.is_active,
            "created_at": r.created_at.isoformat(),
        }
        for r in rows
    ]


async def add_roll_registry_entry(
    db: AsyncSession,
    admin_id: uuid.UUID,
    roll_no: str,
    student_email: str | None = None,
    student_name: str | None = None,
) -> dict:
    normalized = normalize_and_validate_academic_no_format(roll_no)
    existing = (
        await db.execute(
            select(AcademicRollRegistry).where(AcademicRollRegistry.roll_no == normalized)
        )
    ).scalar_one_or_none()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Roll Number '{normalized}' is already in the Official Roll Registry.",
        )

    clean_email = student_email.strip().lower() if student_email and student_email.strip() else None
    entry = AcademicRollRegistry(
        roll_no=normalized,
        student_email=clean_email,
        student_name=student_name.strip() if student_name and student_name.strip() else None,
        is_active=True,
        created_by=admin_id,
    )
    db.add(entry)

    if clean_email:
        prof = (
            await db.execute(
                select(StudentProfile)
                .join(User, User.id == StudentProfile.user_id)
                .where(User.email == clean_email)
            )
        ).scalar_one_or_none()
        if prof:
            prof.expected_academic_no = normalized
            if prof.academic_no == normalized:
                prof.academic_no_verified = True

    await db.commit()
    await db.refresh(entry)
    return {
        "id": str(entry.id),
        "roll_no": entry.roll_no,
        "student_email": entry.student_email,
        "student_name": entry.student_name,
        "is_active": entry.is_active,
        "created_at": entry.created_at.isoformat(),
    }


async def delete_roll_registry_entry(db: AsyncSession, entry_id: uuid.UUID) -> None:
    res = await db.execute(
        select(AcademicRollRegistry).where(AcademicRollRegistry.id == entry_id)
    )
    entry = res.scalar_one_or_none()
    if not entry:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Registry entry not found.")
    await db.delete(entry)
    await db.commit()


async def toggle_student_active_status(
    db: AsyncSession, user_id: uuid.UUID, is_active: bool
) -> dict:
    res = await db.execute(select(User).where(User.id == user_id, User.role == "student"))
    user = res.scalar_one_or_none()
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Student not found.")
    user.is_active = is_active
    await db.commit()
    return {"user_id": str(user.id), "is_active": user.is_active}


async def create_skill(db: AsyncSession, payload: SkillCreate) -> Skill:
    existing = await db.execute(select(Skill).where(Skill.name == payload.name.strip()))
    if existing.scalar_one_or_none():
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Skill already exists.")
    embed_txt = f"{payload.name.strip()} ({payload.category.strip()}): {payload.description or ''}"
    skill = Skill(
        name=payload.name.strip(),
        category=payload.category.strip(),
        description=payload.description,
        embedding=safe_embed_text(embed_txt),
        is_active=payload.is_active,
    )
    db.add(skill)
    await db.commit()
    await db.refresh(skill)
    return skill


async def update_skill(db: AsyncSession, skill_id: uuid.UUID, payload: SkillUpdate) -> Skill:
    res = await db.execute(select(Skill).where(Skill.id == skill_id))
    skill = res.scalar_one_or_none()
    if not skill:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Skill not found.")
    for k, v in payload.model_dump(exclude_unset=True).items():
        setattr(skill, k, v)
    embed_txt = f"{skill.name} ({skill.category}): {skill.description or ''}"
    vec = safe_embed_text(embed_txt)
    if vec is not None:
        skill.embedding = vec
    await db.commit()
    await db.refresh(skill)
    return skill


async def delete_skill(db: AsyncSession, skill_id: uuid.UUID) -> None:
    res = await db.execute(select(Skill).where(Skill.id == skill_id))
    skill = res.scalar_one_or_none()
    if not skill:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Skill not found.")
    await db.delete(skill)
    await db.commit()


async def create_assessment(db: AsyncSession, payload: AssessmentAdminCreate) -> Assessment:
    skill_res = await db.execute(select(Skill).where(Skill.id == payload.skill_id))
    if not skill_res.scalar_one_or_none():
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Skill not found.")

    assessment = Assessment(
        skill_id=payload.skill_id,
        title=payload.title.strip(),
        description=payload.description,
        difficulty=payload.difficulty,
        duration_minutes=payload.duration_minutes,
        passing_score=payload.passing_score,
        is_published=payload.is_published,
    )
    db.add(assessment)
    await db.flush()

    for q in payload.questions:
        db.add(
            AssessmentQuestion(
                assessment_id=assessment.id,
                question_text=q.question_text,
                question_type=q.question_type,
                module_number=q.module_number,
                options=q.options,
                correct_answer=q.correct_answer,
                explanation=q.explanation,
                weight=q.weight,
            )
        )
    await db.commit()
    await db.refresh(assessment)
    return assessment


async def delete_assessment(db: AsyncSession, assessment_id: uuid.UUID) -> None:
    res = await db.execute(select(Assessment).where(Assessment.id == assessment_id))
    assessment = res.scalar_one_or_none()
    if not assessment:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Assessment not found.")
    await db.delete(assessment)
    await db.commit()


async def create_career(db: AsyncSession, payload: CareerCreate) -> Career:
    existing = await db.execute(select(Career).where(Career.title == payload.title.strip()))
    if existing.scalar_one_or_none():
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Career already exists.")

    embed_txt = f"{payload.title.strip()} in {payload.domain.strip()}: {payload.description.strip()}"
    career = Career(
        title=payload.title.strip(),
        domain=payload.domain.strip(),
        description=payload.description.strip(),
        salary_range=payload.salary_range,
        growth_outlook=payload.growth_outlook,
        embedding=safe_embed_text(embed_txt),
        is_active=payload.is_active,
    )
    db.add(career)
    await db.flush()

    for req in payload.requirements:
        db.add(
            CareerSkillRequirement(
                career_id=career.id,
                skill_id=req.skill_id,
                required_score=req.required_score,
                importance_weight=req.importance_weight,
            )
        )
    await db.commit()
    await db.refresh(career)
    return career


async def update_career(
    db: AsyncSession, career_id: uuid.UUID, payload: CareerCreate
) -> Career:
    res = await db.execute(
        select(Career)
        .options(selectinload(Career.skill_requirements))
        .where(Career.id == career_id)
    )
    career = res.scalar_one_or_none()
    if not career:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Career not found.")

    career.title = payload.title.strip()
    career.domain = payload.domain.strip()
    career.description = payload.description.strip()
    career.salary_range = payload.salary_range
    career.growth_outlook = payload.growth_outlook
    career.is_active = payload.is_active
    vec = safe_embed_text(f"{career.title} in {career.domain}: {career.description}")
    if vec is not None:
        career.embedding = vec

    if payload.requirements:
        for old_req in list(career.skill_requirements):
            await db.delete(old_req)
        await db.flush()
        for req in payload.requirements:
            db.add(
                CareerSkillRequirement(
                    career_id=career.id,
                    skill_id=req.skill_id,
                    required_score=req.required_score,
                    importance_weight=req.importance_weight,
                )
            )
    await db.commit()
    await db.refresh(career)
    return career


async def delete_career(db: AsyncSession, career_id: uuid.UUID) -> None:
    res = await db.execute(select(Career).where(Career.id == career_id))
    career = res.scalar_one_or_none()
    if not career:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Career not found.")
    await db.delete(career)
    await db.commit()


async def create_learning_resource(
    db: AsyncSession, payload: LearningResourceInput
) -> LearningResource:
    embed_txt = f"{payload.title.strip()} [{payload.resource_type}, {payload.difficulty}]: {payload.description.strip()}"
    resource = LearningResource(
        title=payload.title.strip(),
        resource_type=payload.resource_type,
        provider=payload.provider.strip(),
        url=payload.url.strip(),
        youtube_url=payload.youtube_url.strip() if payload.youtube_url else None,
        difficulty=payload.difficulty,
        duration_hours=payload.duration_hours,
        description=payload.description.strip(),
        theory_notes=payload.theory_notes.strip() if payload.theory_notes else None,
        embedding=safe_embed_text(embed_txt),
        is_active=payload.is_active,
    )
    db.add(resource)
    await db.flush()
    for sid in payload.skill_ids:
        db.add(ResourceSkill(resource_id=resource.id, skill_id=sid, target_gain=15.0))
    await db.commit()
    await db.refresh(resource)
    return resource


async def update_learning_resource(
    db: AsyncSession, resource_id: uuid.UUID, payload: LearningResourceInput
) -> LearningResource:
    res = await db.execute(
        select(LearningResource)
        .options(selectinload(LearningResource.skill_links))
        .where(LearningResource.id == resource_id)
    )
    resource = res.scalar_one_or_none()
    if not resource:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Resource not found.")

    resource.title = payload.title.strip()
    resource.resource_type = payload.resource_type
    resource.provider = payload.provider.strip()
    resource.url = payload.url.strip()
    resource.youtube_url = payload.youtube_url.strip() if payload.youtube_url else None
    resource.difficulty = payload.difficulty
    resource.duration_hours = payload.duration_hours
    resource.description = payload.description.strip()
    resource.theory_notes = payload.theory_notes.strip() if payload.theory_notes else None
    resource.is_active = payload.is_active
    vec = safe_embed_text(
        f"{resource.title} [{resource.resource_type}, {resource.difficulty}]: {resource.description}"
    )
    if vec is not None:
        resource.embedding = vec

    if payload.skill_ids:
        for old_link in list(resource.skill_links):
            await db.delete(old_link)
        await db.flush()
        for sid in payload.skill_ids:
            db.add(ResourceSkill(resource_id=resource.id, skill_id=sid, target_gain=15.0))
    await db.commit()
    await db.refresh(resource)
    return resource


async def delete_learning_resource(db: AsyncSession, resource_id: uuid.UUID) -> None:
    res = await db.execute(select(LearningResource).where(LearningResource.id == resource_id))
    resource = res.scalar_one_or_none()
    if not resource:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Resource not found.")
    await db.delete(resource)
    await db.commit()


async def compute_admin_analytics(db: AsyncSession) -> AdminAnalyticsResponse:
    # 1. Skill averages across students
    ss_res = await db.execute(select(StudentSkill).options(selectinload(StudentSkill.skill)))
    skill_buckets: dict[str, list[float]] = defaultdict(list)
    for ss in ss_res.scalars().all():
        if ss.skill:
            skill_buckets[ss.skill.name].append(ss.combined_score)

    skill_averages = [
        {
            "skill": name,
            "avg_score": round(sum(vals) / len(vals), 1),
            "student_count": len(vals),
        }
        for name, vals in sorted(skill_buckets.items())
    ]

    # 2. Top cohort skill gaps against career requirements
    req_res = await db.execute(
        select(CareerSkillRequirement).options(selectinload(CareerSkillRequirement.skill))
    )
    req_targets: dict[str, list[float]] = defaultdict(list)
    for req in req_res.scalars().all():
        if req.skill:
            req_targets[req.skill.name].append(req.required_score)

    top_skill_gaps = []
    for s_name, targets in req_targets.items():
        avg_req = sum(targets) / len(targets)
        avg_curr = (
            sum(skill_buckets[s_name]) / len(skill_buckets[s_name])
            if skill_buckets.get(s_name)
            else 0.0
        )
        gap = max(0.0, round(avg_req - avg_curr, 1))
        top_skill_gaps.append(
            {"skill": s_name, "avg_required": round(avg_req, 1), "avg_current": round(avg_curr, 1), "avg_gap": gap}
        )
    top_skill_gaps.sort(key=lambda x: x["avg_gap"], reverse=True)

    # 3. Career goals distribution
    profiles = (await db.execute(select(StudentProfile))).scalars().all()
    goal_counts = Counter(p.career_goal or "Undecided" for p in profiles)
    career_interest_distribution = [
        {"career": goal, "count": cnt} for goal, cnt in goal_counts.most_common()
    ]

    # 4. Assessment pass rate
    attempts = (await db.execute(select(AssessmentAttempt))).scalars().all()
    pass_rate = (
        round((sum(1 for a in attempts if a.passed) / len(attempts)) * 100.0, 1)
        if attempts
        else 0.0
    )

    # 5. Resource breakdown
    resources = (await db.execute(select(LearningResource))).scalars().all()
    type_counts = Counter(r.resource_type for r in resources)
    resource_type_breakdown = [
        {"type": rtype, "count": cnt} for rtype, cnt in type_counts.items()
    ]

    return AdminAnalyticsResponse(
        skill_averages=skill_averages,
        top_skill_gaps=top_skill_gaps[:8],
        career_interest_distribution=career_interest_distribution,
        assessment_pass_rate=pass_rate,
        resource_type_breakdown=resource_type_breakdown,
    )


def admin_analytics_to_csv(analytics: AdminAnalyticsResponse) -> str:
    out = io.StringIO()
    writer = csv.writer(out)
    writer.writerow(["Category", "Metric / Name", "Value 1", "Value 2", "Value 3"])
    for item in analytics.skill_averages:
        writer.writerow(["Skill Average", item["skill"], item["avg_score"], item["student_count"], ""])
    for gap in analytics.top_skill_gaps:
        writer.writerow(["Cohort Skill Gap", gap["skill"], gap["avg_gap"], gap["avg_current"], gap["avg_required"]])
    for c in analytics.career_interest_distribution:
        writer.writerow(["Career Goal", c["career"], c["count"], "", ""])
    writer.writerow(["Assessment Pass Rate", "Overall %", analytics.assessment_pass_rate, "", ""])
    return out.getvalue()
