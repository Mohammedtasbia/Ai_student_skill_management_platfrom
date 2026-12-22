"""Skill Management CRUD and Interactive Skill Assessments APIs."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.app.agents.llm_helper import generate_llm_explanation
from backend.app.agents.workflow import sync_student_ai_insights
from backend.app.core.database import get_db
from backend.app.core.security import get_current_user
from backend.app.models.entities import (
    Assessment,
    AssessmentAttempt,
    AssessmentResult,
    Skill,
    StudentSkill,
    User,
)
from backend.app.repositories.student_repo import refresh_profile_metrics
from backend.app.schemas.schemas import (
    AssessmentDetailOut,
    AssessmentOut,
    AssessmentQuestionOut,
    AssessmentResultOut,
    AssessmentSubmitRequest,
    SkillCatalogOut,
    StudentSkillCreate,
    StudentSkillOut,
    StudentSkillUpdate,
)

router = APIRouter(prefix="/api", tags=["Skills & Assessments"])


@router.get("/skills/catalog", response_model=list[SkillCatalogOut])
def list_skill_catalog(db: Session = Depends(get_db)) -> list[SkillCatalogOut]:
    rows = db.execute(select(Skill).order_by(Skill.skill_type.asc(), Skill.name.asc())).scalars().all()
    return [SkillCatalogOut.model_validate(r) for r in rows]


@router.get("/skills/me", response_model=list[StudentSkillOut])
def list_my_skills(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[StudentSkillOut]:
    rows = db.execute(
        select(StudentSkill)
        .where(StudentSkill.user_id == current_user.id)
        .order_by(StudentSkill.proficiency_level.desc())
    ).scalars().all()
    return [
        StudentSkillOut(
            id=r.id,
            skill_id=r.skill_id,
            name=r.skill.name,
            skill_type=r.skill.skill_type,
            category=r.skill.category,
            proficiency_level=r.proficiency_level,
            years_experience=r.years_experience,
            source=r.source,
        )
        for r in rows
    ]


@router.post("/skills/me", response_model=StudentSkillOut, status_code=status.HTTP_201_CREATED)
def add_student_skill(
    payload: StudentSkillCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> StudentSkillOut:
    skill: Skill | None = None
    if payload.skill_id is not None:
        skill = db.execute(select(Skill).where(Skill.id == payload.skill_id)).scalar_one_or_none()
    elif payload.skill_name:
        skill = db.execute(select(Skill).where(Skill.name == payload.skill_name.strip())).scalar_one_or_none()
        if skill is None:
            skill = Skill(
                name=payload.skill_name.strip(),
                skill_type=payload.skill_type,
                category=payload.category,
            )
            db.add(skill)
            db.flush()

    if skill is None:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Valid skill_id or skill_name is required")

    student_skill = db.execute(
        select(StudentSkill).where(
            StudentSkill.user_id == current_user.id,
            StudentSkill.skill_id == skill.id,
        )
    ).scalar_one_or_none()

    if student_skill is None:
        student_skill = StudentSkill(
            user_id=current_user.id,
            skill_id=skill.id,
            proficiency_level=payload.proficiency_level,
            years_experience=payload.years_experience,
            source="self_assessed",
        )
        db.add(student_skill)
    else:
        student_skill.proficiency_level = payload.proficiency_level
        student_skill.years_experience = payload.years_experience

    db.flush()
    refresh_profile_metrics(db, current_user.id)
    sync_student_ai_insights(db, user_id=current_user.id)
    db.refresh(student_skill)

    return StudentSkillOut(
        id=student_skill.id,
        skill_id=skill.id,
        name=skill.name,
        skill_type=skill.skill_type,
        category=skill.category,
        proficiency_level=student_skill.proficiency_level,
        years_experience=student_skill.years_experience,
        source=student_skill.source,
    )


@router.put("/skills/me/{student_skill_id}", response_model=StudentSkillOut)
def update_student_skill(
    student_skill_id: int,
    payload: StudentSkillUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> StudentSkillOut:
    record = db.execute(
        select(StudentSkill).where(
            StudentSkill.id == student_skill_id,
            StudentSkill.user_id == current_user.id,
        )
    ).scalar_one_or_none()
    if record is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Student skill not found")

    record.proficiency_level = payload.proficiency_level
    if payload.years_experience is not None:
        record.years_experience = payload.years_experience
    if payload.category is not None:
        record.skill.category = payload.category.strip()
    if payload.skill_type is not None:
        record.skill.skill_type = payload.skill_type

    db.flush()
    refresh_profile_metrics(db, current_user.id)
    sync_student_ai_insights(db, user_id=current_user.id)
    db.refresh(record)

    return StudentSkillOut(
        id=record.id,
        skill_id=record.skill_id,
        name=record.skill.name,
        skill_type=record.skill.skill_type,
        category=record.skill.category,
        proficiency_level=record.proficiency_level,
        years_experience=record.years_experience,
        source=record.source,
    )


@router.delete("/skills/me/{student_skill_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_student_skill(
    student_skill_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> None:
    record = db.execute(
        select(StudentSkill).where(
            StudentSkill.id == student_skill_id,
            StudentSkill.user_id == current_user.id,
        )
    ).scalar_one_or_none()
    if record is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Student skill not found")

    db.delete(record)
    db.flush()
    refresh_profile_metrics(db, current_user.id)
    sync_student_ai_insights(db, user_id=current_user.id)


@router.get("/assessments", response_model=list[AssessmentOut])
def list_assessments(
    _: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[AssessmentOut]:
    rows = db.execute(
        select(Assessment).where(Assessment.is_active.is_(True)).order_by(Assessment.id.asc())
    ).scalars().all()
    return [
        AssessmentOut(
            id=a.id,
            title=a.title,
            category=a.category,
            description=a.description,
            duration_minutes=a.duration_minutes,
            is_active=a.is_active,
            question_count=len(a.questions),
        )
        for a in rows
    ]


@router.get("/assessments/{assessment_id}", response_model=AssessmentDetailOut)
def get_assessment_detail(
    assessment_id: int,
    _: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> AssessmentDetailOut:
    ass = db.execute(select(Assessment).where(Assessment.id == assessment_id)).scalar_one_or_none()
    if ass is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Assessment not found")
    return AssessmentDetailOut(
        id=ass.id,
        title=ass.title,
        category=ass.category,
        description=ass.description,
        duration_minutes=ass.duration_minutes,
        is_active=ass.is_active,
        question_count=len(ass.questions),
        questions=[AssessmentQuestionOut.model_validate(q) for q in ass.questions],
    )


@router.post("/assessments/{assessment_id}/submit", response_model=AssessmentResultOut, status_code=status.HTTP_201_CREATED)
def submit_assessment(
    assessment_id: int,
    payload: AssessmentSubmitRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> AssessmentResultOut:
    ass = db.execute(select(Assessment).where(Assessment.id == assessment_id)).scalar_one_or_none()
    if ass is None or not ass.questions:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Assessment not found or has no questions")

    total_q = len(ass.questions)
    correct_count = 0
    skill_tally: dict[str, list[int]] = {}
    skill_obj_map: dict[str, Skill] = {}

    for q in ass.questions:
        chosen = payload.answers.get(q.id)
        is_correct = chosen is not None and int(chosen) == int(q.correct_option_index)
        if is_correct:
            correct_count += 1
        if q.skill:
            skill_tally.setdefault(q.skill.name, []).append(100 if is_correct else 40)
            skill_obj_map[q.skill.name] = q.skill

    score_pct = round((correct_count / total_q) * 100, 1)
    breakdown = {k: round(sum(v) / len(v)) for k, v in skill_tally.items()}
    strengths = [s for s, val in breakdown.items() if val >= 75]
    weaknesses = [s for s, val in breakdown.items() if val < 75]

    # Blend verified quiz performance into student_skills
    for skill_name, quiz_score in breakdown.items():
        skill = skill_obj_map[skill_name]
        existing = db.execute(
            select(StudentSkill).where(
                StudentSkill.user_id == current_user.id,
                StudentSkill.skill_id == skill.id,
            )
        ).scalar_one_or_none()
        if existing is None:
            db.add(
                StudentSkill(
                    user_id=current_user.id,
                    skill_id=skill.id,
                    proficiency_level=quiz_score,
                    source="assessment",
                )
            )
        else:
            existing.proficiency_level = round(0.5 * existing.proficiency_level + 0.5 * quiz_score)
            existing.source = "assessment"

    fallback_exp = (
        f"Scored {score_pct}% ({correct_count}/{total_q} correct) on {ass.title}. "
        f"Strongest areas: {', '.join(strengths) or 'None yet'}. "
        f"Recommended review: {', '.join(weaknesses) or 'None — great mastery'}."
    )
    explanation = generate_llm_explanation(
        f"Explain assessment results concisely: {ass.title}, score {score_pct}%, strengths={strengths}, weaknesses={weaknesses}.",
        fallback_exp,
    )

    attempt = AssessmentAttempt(
        user_id=current_user.id,
        assessment_id=ass.id,
        answers={str(k): v for k, v in payload.answers.items()},
        score_percentage=score_pct,
    )
    db.add(attempt)
    db.flush()

    result = AssessmentResult(
        attempt_id=attempt.id,
        user_id=current_user.id,
        total_questions=total_q,
        correct_answers=correct_count,
        score_percentage=score_pct,
        skill_breakdown=breakdown,
        strengths=strengths,
        weaknesses=weaknesses,
        ai_explanation=explanation,
    )
    db.add(result)
    db.flush()
    refresh_profile_metrics(db, current_user.id)
    sync_student_ai_insights(db, user_id=current_user.id)
    db.refresh(result)

    return AssessmentResultOut(
        id=result.id,
        attempt_id=attempt.id,
        assessment_id=ass.id,
        assessment_title=ass.title,
        total_questions=result.total_questions,
        correct_answers=result.correct_answers,
        score_percentage=result.score_percentage,
        skill_breakdown=result.skill_breakdown,
        strengths=result.strengths,
        weaknesses=result.weaknesses,
        ai_explanation=result.ai_explanation,
        created_at=result.created_at,
    )


@router.get("/assessments/results/me", response_model=list[AssessmentResultOut])
def my_assessment_results(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[AssessmentResultOut]:
    rows = db.execute(
        select(AssessmentResult)
        .where(AssessmentResult.user_id == current_user.id)
        .order_by(AssessmentResult.id.desc())
    ).scalars().all()
    return [
        AssessmentResultOut(
            id=r.id,
            attempt_id=r.attempt_id,
            assessment_id=r.attempt.assessment_id,
            assessment_title=r.attempt.assessment.title,
            total_questions=r.total_questions,
            correct_answers=r.correct_answers,
            score_percentage=r.score_percentage,
            skill_breakdown=r.skill_breakdown,
            strengths=r.strengths,
            weaknesses=r.weaknesses,
            ai_explanation=r.ai_explanation,
            created_at=r.created_at,
        )
        for r in rows
    ]
