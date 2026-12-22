"""Skill assessments listing, module-gating retrieval, and deterministic grading service."""

import random
import uuid
from datetime import datetime, timezone
from pathlib import Path

from app.models import (
    ActivityLog,
    Assessment,
    AssessmentAttempt,
    IssuedCertificate,
    StudentProfile,
    StudentSkill,
    User,
)
from app.schemas.assessment import (
    AssessmentAttemptResponse,
    AssessmentDetailResponse,
    AssessmentSubmitRequest,
    AssessmentSummaryResponse,
    EarnedCertificateSummary,
    QuestionPublicResponse,
    QuestionResultItem,
)
from app.services.certificate_service import (
    issue_assessment_certificate,
    resolve_downloadable_certificate_by_id,
)
from app.services.roadmap_service import (
    auto_complete_roadmap_items_for_skill,
    recalculate_student_learning_goals,
)
from app.services.student_service import (
    compute_combined_skill_score,
    resolve_student_certificate_path,
)
from fastapi import HTTPException, status
from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload


def _compute_assessment_module_stats(
    assessment: Assessment,
    student_attempts: list[AssessmentAttempt],
    is_admin: bool = False,
) -> dict:
    m1_qs = [q for q in assessment.questions if (q.module_number or 1) == 1]
    m2_qs = [q for q in assessment.questions if (q.module_number or 1) == 2]
    m1_attempts = [a for a in student_attempts if (a.module_number or 1) == 1]
    m2_attempts = [a for a in student_attempts if (a.module_number or 1) == 2]

    m1_passed = any(a.passed for a in m1_attempts)
    m2_passed = any(a.passed for a in m2_attempts)
    m1_best = round(max((a.score_percent for a in m1_attempts), default=0.0), 1) if m1_attempts else None
    m2_best = round(max((a.score_percent for a in m2_attempts), default=0.0), 1) if m2_attempts else None

    has_m2 = len(m2_qs) > 0
    total_modules = 2 if has_m2 else 1
    m2_unlocked = bool(has_m2 and (is_admin or m1_passed or len(m1_qs) == 0))

    return {
        "m1_qs": m1_qs,
        "m2_qs": m2_qs,
        "total_modules": total_modules,
        "module_1_question_count": len(m1_qs),
        "module_2_question_count": len(m2_qs),
        "module_1_passed": m1_passed,
        "module_2_unlocked": m2_unlocked,
        "module_2_passed": m2_passed,
        "module_1_best_score": m1_best,
        "module_2_best_score": m2_best,
    }


async def _get_profile_for_user(db: AsyncSession, user: User) -> StudentProfile | None:
    if user.role != "student":
        return None
    res = await db.execute(select(StudentProfile).where(StudentProfile.user_id == user.id))
    return res.scalar_one_or_none()


async def list_published_assessments(
    db: AsyncSession,
    user: User | None = None,
) -> list[AssessmentSummaryResponse]:
    res = await db.execute(
        select(Assessment)
        .options(selectinload(Assessment.skill), selectinload(Assessment.questions))
        .where(Assessment.is_published.is_(True))
        .order_by(Assessment.title)
    )
    assessments = res.scalars().all()

    profile = await _get_profile_for_user(db, user) if user else None
    attempts_by_assessment: dict[uuid.UUID, list[AssessmentAttempt]] = {}
    if profile:
        att_res = await db.execute(
            select(AssessmentAttempt).where(AssessmentAttempt.student_id == profile.id)
        )
        for att in att_res.scalars().all():
            attempts_by_assessment.setdefault(att.assessment_id, []).append(att)

    is_admin = bool(user and user.role == "admin")
    cert_lookup = {}
    if profile:
        for cert in profile.certifications or []:
            if isinstance(cert, dict) and cert.get("title"):
                cert_lookup[cert["title"].strip().lower()] = cert

    summaries: list[AssessmentSummaryResponse] = []
    for a in assessments:
        stats = _compute_assessment_module_stats(
            a,
            attempts_by_assessment.get(a.id, []),
            is_admin=is_admin,
        )
        skill_name = a.skill.name if a.skill else "General"
        cert_entry = cert_lookup.get(f"skillvista certified: {skill_name}".lower())
        all_modules_passed = bool(
            stats["module_1_passed"]
            and (stats["module_2_question_count"] == 0 or stats["module_2_passed"])
        )
        summaries.append(
            AssessmentSummaryResponse(
                id=a.id,
                skill_id=a.skill_id,
                skill_name=skill_name,
                title=a.title,
                description=a.description,
                difficulty=a.difficulty,
                duration_minutes=a.duration_minutes,
                passing_score=a.passing_score,
                question_count=len(a.questions),
                total_modules=stats["total_modules"],
                module_1_question_count=stats["module_1_question_count"],
                module_2_question_count=stats["module_2_question_count"],
                module_1_passed=stats["module_1_passed"],
                module_2_unlocked=stats["module_2_unlocked"],
                module_2_passed=stats["module_2_passed"],
                module_1_best_score=stats["module_1_best_score"],
                module_2_best_score=stats["module_2_best_score"],
                certificate_earned=bool(cert_entry or all_modules_passed),
                certificate_id=cert_entry.get("certificate_id") if cert_entry else None,
                certificate_stored_file=cert_entry.get("stored_file") if cert_entry else None,
                is_published=a.is_published,
            )
        )
    return summaries


async def get_assessment_for_taking(
    db: AsyncSession,
    assessment_id: uuid.UUID,
    module_number: int = 1,
    user: User | None = None,
) -> AssessmentDetailResponse:
    if module_number not in (1, 2):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="module_number must be 1 or 2.",
        )

    res = await db.execute(
        select(Assessment)
        .options(selectinload(Assessment.skill), selectinload(Assessment.questions))
        .where(Assessment.id == assessment_id, Assessment.is_published.is_(True))
    )
    assessment = res.scalar_one_or_none()
    if not assessment:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Assessment not found.")

    profile = await _get_profile_for_user(db, user) if user else None
    student_attempts: list[AssessmentAttempt] = []
    if profile:
        att_res = await db.execute(
            select(AssessmentAttempt).where(
                AssessmentAttempt.student_id == profile.id,
                AssessmentAttempt.assessment_id == assessment.id,
            )
        )
        student_attempts = list(att_res.scalars().all())

    is_admin = bool(user and user.role == "admin")
    stats = _compute_assessment_module_stats(assessment, student_attempts, is_admin=is_admin)

    if module_number == 2:
        if stats["module_2_question_count"] == 0:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Module 2 is not configured for this assessment.",
            )
        if not stats["module_2_unlocked"]:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=(
                    f"Module 2 is locked. Score at least {int(assessment.passing_score)}% "
                    "in Module 1 to unlock Module 2."
                ),
            )

    module_questions = stats["m2_qs"] if module_number == 2 else stats["m1_qs"]
    module_title = (
        "Module 2: Applied & Advanced Mastery"
        if module_number == 2
        else "Module 1: Core Foundations"
    )

    shuffled_questions = []
    for q in module_questions:
        opts = list(q.options or [])
        if len(opts) > 1:
            random.shuffle(opts)
        shuffled_questions.append(
            QuestionPublicResponse(
                id=q.id,
                question_text=q.question_text,
                question_type=q.question_type,
                module_number=q.module_number,
                options=opts,
                weight=q.weight,
            )
        )

    return AssessmentDetailResponse(
        id=assessment.id,
        skill_id=assessment.skill_id,
        skill_name=assessment.skill.name if assessment.skill else "General",
        title=assessment.title,
        description=assessment.description,
        difficulty=assessment.difficulty,
        duration_minutes=assessment.duration_minutes,
        passing_score=assessment.passing_score,
        question_count=len(module_questions),
        total_modules=stats["total_modules"],
        module_1_question_count=stats["module_1_question_count"],
        module_2_question_count=stats["module_2_question_count"],
        module_1_passed=stats["module_1_passed"],
        module_2_unlocked=stats["module_2_unlocked"],
        module_2_passed=stats["module_2_passed"],
        module_1_best_score=stats["module_1_best_score"],
        module_2_best_score=stats["module_2_best_score"],
        is_published=assessment.is_published,
        module_number=module_number,
        module_title=module_title,
        questions=shuffled_questions,
    )


async def submit_assessment_attempt(
    db: AsyncSession,
    user: User,
    profile: StudentProfile,
    assessment_id: uuid.UUID,
    payload: AssessmentSubmitRequest,
) -> AssessmentAttemptResponse:
    module_number = payload.module_number
    res = await db.execute(
        select(Assessment)
        .options(selectinload(Assessment.skill), selectinload(Assessment.questions))
        .where(Assessment.id == assessment_id, Assessment.is_published.is_(True))
    )
    assessment = res.scalar_one_or_none()
    if not assessment:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Assessment not found.")

    prior_res = await db.execute(
        select(AssessmentAttempt)
        .where(
            AssessmentAttempt.student_id == profile.id,
            AssessmentAttempt.assessment_id == assessment.id,
        )
        .order_by(AssessmentAttempt.completed_at)
    )
    prior_attempts = list(prior_res.scalars().all())
    stats = _compute_assessment_module_stats(assessment, prior_attempts, is_admin=False)

    if module_number == 2 and not stats["module_2_unlocked"]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=(
                f"Module 2 is locked. Score at least {int(assessment.passing_score)}% "
                "in Module 1 to unlock Module 2."
            ),
        )

    module_questions = stats["m2_qs"] if module_number == 2 else stats["m1_qs"]
    if not module_questions:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Assessment Module {module_number} has no questions configured.",
        )

    total_weight = sum(q.weight for q in module_questions)
    earned_weight = 0.0
    results: list[QuestionResultItem] = []

    for q in module_questions:
        selected = payload.answers.get(str(q.id))
        is_correct = selected is not None and selected.strip() == q.correct_answer.strip()
        if is_correct:
            earned_weight += q.weight
        results.append(
            QuestionResultItem(
                question_id=q.id,
                question_text=q.question_text,
                selected_answer=selected,
                correct_answer=q.correct_answer,
                is_correct=is_correct,
                explanation=q.explanation,
            )
        )

    score_percent = round((earned_weight / total_weight) * 100.0, 1) if total_weight > 0 else 0.0
    violations = max(payload.proctor_violations, len(payload.proctor_events))
    integrity_status = "flagged" if violations >= 3 else ("warning" if violations > 0 else "clean")
    passed = (score_percent >= assessment.passing_score) and (integrity_status != "flagged")
    now = datetime.now(timezone.utc)

    attempt = AssessmentAttempt(
        student_id=profile.id,
        assessment_id=assessment.id,
        module_number=module_number,
        score_percent=score_percent,
        passed=passed,
        integrity_status=integrity_status,
        proctor_violations=violations,
        proctor_events=payload.proctor_events[:20],
        answers_snapshot=payload.answers,
        started_at=now,
        completed_at=now,
        status="flagged" if integrity_status == "flagged" else "completed",
    )
    db.add(attempt)
    await db.flush()

    # Compute verified skill score across non-flagged attempts
    latest_by_module: dict[int, float] = {}
    for att in prior_attempts:
        if att.integrity_status != "flagged":
            latest_by_module[att.module_number or 1] = att.score_percent
    if integrity_status != "flagged":
        latest_by_module[module_number] = score_percent
    verified_skill_score = (
        round(sum(latest_by_module.values()) / len(latest_by_module), 1)
        if latest_by_module
        else score_percent
    )

    if integrity_status != "flagged":
        ss_res = await db.execute(
            select(StudentSkill).where(
                StudentSkill.student_id == profile.id,
                StudentSkill.skill_id == assessment.skill_id,
            )
        )
        ss = ss_res.scalar_one_or_none()
        if ss:
            ss.self_rating = None
            ss.assessed_score = verified_skill_score
            combined, source = compute_combined_skill_score(None, verified_skill_score)
            ss.combined_score = combined
            ss.source = source
        else:
            combined, source = compute_combined_skill_score(None, verified_skill_score)
            db.add(
                StudentSkill(
                    student_id=profile.id,
                    skill_id=assessment.skill_id,
                    assessed_score=verified_skill_score,
                    combined_score=combined,
                    source=source,
                )
            )

    skill_name = assessment.skill.name if assessment.skill else "Skill"
    db.add(
        ActivityLog(
            user_id=user.id,
            action_type="assessment_flagged" if integrity_status == "flagged" else "assessment_completed",
            description=(
                f"Flagged {assessment.title} (Module {module_number}: {violations} detector violations)"
                if integrity_status == "flagged"
                else f"Completed {assessment.title} (Module {module_number}: {score_percent}%)"
            ),
            metadata_json={
                "assessment_id": str(assessment.id),
                "module_number": module_number,
                "score": score_percent,
                "integrity_status": integrity_status,
                "proctor_violations": violations,
                "camera_enabled": payload.camera_enabled,
            },
        )
    )

    earned_cert_model: EarnedCertificateSummary | None = None
    has_m2 = stats["module_2_question_count"] > 0
    all_modules_done = bool(
        (not has_m2 and passed)
        or (has_m2 and module_number == 2 and passed)
        or (has_m2 and module_number == 1 and passed and stats["module_2_passed"])
    )
    if all_modules_done:
        modules_label = "Modules 1 & 2 Passed" if has_m2 else "Module 1 Passed"
        cert_entry = await issue_assessment_certificate(
            db=db,
            user=user,
            profile=profile,
            assessment_id=assessment.id,
            skill_name=skill_name,
            assessment_title=assessment.title,
            score_percent=verified_skill_score,
            modules_label=modules_label,
        )
        earned_cert_model = EarnedCertificateSummary.model_validate(cert_entry)

    await db.commit()
    if passed:
        await auto_complete_roadmap_items_for_skill(db, user, profile, assessment.skill_id)
    await recalculate_student_learning_goals(db, profile)
    await db.refresh(attempt)

    next_module_unlocked = bool(
        stats["module_2_question_count"] > 0
        and ((module_number == 1 and passed) or stats["module_1_passed"] or module_number == 2)
    )

    return AssessmentAttemptResponse(
        id=attempt.id,
        assessment_id=assessment.id,
        assessment_title=assessment.title,
        skill_name=skill_name,
        module_number=module_number,
        score_percent=score_percent,
        passed=passed,
        integrity_status=integrity_status,
        proctor_violations=violations,
        next_module_unlocked=next_module_unlocked,
        certificate=earned_cert_model,
        completed_at=attempt.completed_at,
        question_results=results,
    )


async def get_or_issue_assessment_certificate_file(
    db: AsyncSession,
    user: User,
    profile: StudentProfile,
    assessment_id: uuid.UUID,
) -> tuple[Path, str]:
    res = await db.execute(
        select(Assessment)
        .options(selectinload(Assessment.skill), selectinload(Assessment.questions))
        .where(Assessment.id == assessment_id, Assessment.is_published.is_(True))
    )
    assessment = res.scalar_one_or_none()
    if not assessment:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Assessment not found.")

    att_res = await db.execute(
        select(AssessmentAttempt)
        .where(
            AssessmentAttempt.student_id == profile.id,
            AssessmentAttempt.assessment_id == assessment.id,
        )
        .order_by(AssessmentAttempt.completed_at)
    )
    attempts = list(att_res.scalars().all())
    stats = _compute_assessment_module_stats(assessment, attempts, is_admin=False)
    has_m2 = stats["module_2_question_count"] > 0
    eligible = bool(stats["module_1_passed"] and (not has_m2 or stats["module_2_passed"]))
    if not eligible:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Complete and pass all assessment modules to earn and download your certificate.",
        )

    existing_cert = (
        await db.execute(
            select(IssuedCertificate).where(
                IssuedCertificate.student_id == profile.id,
                IssuedCertificate.assessment_id == assessment.id,
            )
        )
    ).scalar_one_or_none()
    if existing_cert is not None:
        return await resolve_downloadable_certificate_by_id(
            db, existing_cert.certificate_id, user, profile
        )

    skill_name = assessment.skill.name if assessment.skill else "Skill"
    latest_by_module = {}
    for att in attempts:
        if att.integrity_status != "flagged":
            latest_by_module[att.module_number or 1] = att.score_percent
    verified_score = (
        round(sum(latest_by_module.values()) / len(latest_by_module), 1)
        if latest_by_module
        else 100.0
    )
    modules_label = "Modules 1 & 2 Passed" if has_m2 else "Module 1 Passed"
    new_entry = await issue_assessment_certificate(
        db=db,
        user=user,
        profile=profile,
        assessment_id=assessment.id,
        skill_name=skill_name,
        assessment_title=assessment.title,
        score_percent=verified_score,
        modules_label=modules_label,
    )
    await db.commit()
    path = resolve_student_certificate_path(profile, new_entry["stored_file"])
    return path, new_entry["file_name"]


async def list_student_attempts(
    db: AsyncSession, profile: StudentProfile
) -> list[AssessmentAttemptResponse]:
    res = await db.execute(
        select(AssessmentAttempt)
        .options(selectinload(AssessmentAttempt.assessment).selectinload(Assessment.skill))
        .where(AssessmentAttempt.student_id == profile.id)
        .order_by(desc(AssessmentAttempt.completed_at))
    )
    attempts = res.scalars().all()
    passed_m1_assessments = {
        a.assessment_id
        for a in attempts
        if (a.module_number or 1) == 1 and a.passed
    }
    return [
        AssessmentAttemptResponse(
            id=a.id,
            assessment_id=a.assessment_id,
            assessment_title=a.assessment.title if a.assessment else "Assessment",
            skill_name=a.assessment.skill.name if a.assessment and a.assessment.skill else "Skill",
            module_number=a.module_number or 1,
            score_percent=a.score_percent,
            passed=a.passed,
            integrity_status=a.integrity_status or "clean",
            proctor_violations=a.proctor_violations or 0,
            next_module_unlocked=a.assessment_id in passed_m1_assessments,
            completed_at=a.completed_at,
            question_results=[],
        )
        for a in attempts
    ]
