"""Module 7: Admin Management & Platform Analytics APIs."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from backend.app.core.database import get_db
from backend.app.core.security import require_admin
from backend.app.models.entities import (
    AILog,
    Assessment,
    AssessmentAttempt,
    AssessmentQuestion,
    CareerRecommendation,
    CareerRequiredSkill,
    CareerRole,
    LearningResource,
    Report,
    Skill,
    StudentProfile,
    StudentSkill,
    User,
)
from backend.app.schemas.schemas import (
    AILogOut,
    AdminAssessmentCreate,
    AdminCareerRoleCreate,
    AdminCareerSkillRequirement,
    AdminQuestionCreate,
    AssessmentOut,
    LearningResourceCreate,
    LearningResourceOut,
    ReportOut,
    SkillCatalogCreate,
    SkillCatalogOut,
)

router = APIRouter(prefix="/api/admin", tags=["Module 7: Admin Management"])


@router.get("/analytics")
def admin_analytics(
    _: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> dict:
    total_students = db.execute(select(func.count(User.id)).where(User.role == "student")).scalar_one()
    total_skills = db.execute(select(func.count(Skill.id))).scalar_one()
    total_assessments = db.execute(select(func.count(AssessmentAttempt.id))).scalar_one()
    total_reports = db.execute(select(func.count(Report.id))).scalar_one()
    avg_skill_score = db.execute(select(func.avg(StudentProfile.overall_score if hasattr(StudentProfile, "overall_score") else StudentProfile.overall_skill_score))).scalar_one() or 0.0

    student_skills = db.execute(select(StudentSkill)).scalars().all()
    tech_count = sum(1 for s in student_skills if s.skill.skill_type == "technical")
    soft_count = sum(1 for s in student_skills if s.skill.skill_type == "soft")

    roles = db.execute(select(CareerRole)).scalars().all()
    career_popularity = []
    for r in roles:
        cnt = db.execute(
            select(func.count(CareerRecommendation.id)).where(CareerRecommendation.career_role_id == r.id)
        ).scalar_one()
        career_popularity.append({"role": r.title, "recommendations": cnt})

    return {
        "total_students": total_students,
        "total_skills": total_skills,
        "total_assessments_taken": total_assessments,
        "total_reports": total_reports,
        "avg_skill_score": round(float(avg_skill_score), 1),
        "skill_type_distribution": [
            {"name": "Technical Skills", "value": tech_count},
            {"name": "Soft Skills", "value": soft_count},
        ],
        "career_popularity": career_popularity,
    }


@router.get("/students")
def list_students(
    _: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> list[dict]:
    students = db.execute(
        select(User).where(User.role == "student").order_by(User.id.asc())
    ).scalars().all()
    rows = []
    for stu in students:
        top_rec = db.execute(
            select(CareerRecommendation)
            .where(CareerRecommendation.user_id == stu.id)
            .order_by(CareerRecommendation.match_score.desc())
        ).scalars().first()
        rows.append(
            {
                "id": stu.id,
                "full_name": stu.full_name,
                "email": stu.email,
                "is_active": stu.is_active,
                "degree": stu.profile.degree if stu.profile else "",
                "target_career_role": stu.profile.target_career_role if stu.profile else "",
                "completion_percentage": stu.profile.completion_percentage if stu.profile else 0,
                "overall_skill_score": round(stu.profile.overall_skill_score, 1) if stu.profile else 0.0,
                "top_career": top_rec.career_role.title if top_rec else "N/A",
                "top_match": round(top_rec.match_score, 1) if top_rec else 0.0,
            }
        )
    return rows


@router.patch("/students/{student_id}/toggle-active")
def toggle_student_active(
    student_id: int,
    _: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> dict:
    user = db.execute(select(User).where(User.id == student_id, User.role == "student")).scalar_one_or_none()
    if user is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Student not found")
    user.is_active = not user.is_active
    db.commit()
    return {"id": user.id, "is_active": user.is_active}


@router.post("/skills", response_model=SkillCatalogOut, status_code=status.HTTP_201_CREATED)
def create_skill(
    payload: SkillCatalogCreate,
    _: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> SkillCatalogOut:
    existing = db.execute(select(Skill).where(Skill.name == payload.name.strip())).scalar_one_or_none()
    if existing:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Skill already exists")
    skill = Skill(
        name=payload.name.strip(),
        skill_type=payload.skill_type,
        category=payload.category,
        description=payload.description,
    )
    db.add(skill)
    db.commit()
    db.refresh(skill)
    return SkillCatalogOut.model_validate(skill)


@router.delete("/skills/{skill_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_skill(
    skill_id: int,
    _: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> None:
    skill = db.execute(select(Skill).where(Skill.id == skill_id)).scalar_one_or_none()
    if skill is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Skill not found")
    db.delete(skill)
    db.commit()


@router.get("/career-roles")
def list_career_roles(
    _: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> list[dict]:
    roles = db.execute(select(CareerRole).order_by(CareerRole.id.asc())).scalars().all()
    return [
        {
            "id": r.id,
            "title": r.title,
            "description": r.description,
            "industry": r.industry,
            "avg_salary_range": r.avg_salary_range,
            "demand_level": r.demand_level,
            "required_skills": [
                {
                    "id": req.id,
                    "skill_id": req.skill_id,
                    "skill_name": req.skill.name,
                    "required_level": req.required_level,
                    "importance_weight": req.importance_weight,
                }
                for req in r.required_skills
            ],
        }
        for r in roles
    ]


@router.post("/career-roles", status_code=status.HTTP_201_CREATED)
def create_career_role(
    payload: AdminCareerRoleCreate,
    _: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> dict:
    existing = db.execute(select(CareerRole).where(CareerRole.title == payload.title.strip())).scalar_one_or_none()
    if existing:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Career role already exists")
    role = CareerRole(**payload.model_dump())
    db.add(role)
    db.commit()
    db.refresh(role)
    return {"id": role.id, "title": role.title}


@router.post("/career-roles/{role_id}/required-skills")
def upsert_career_required_skill(
    role_id: int,
    payload: AdminCareerSkillRequirement,
    _: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> dict:
    role = db.execute(select(CareerRole).where(CareerRole.id == role_id)).scalar_one_or_none()
    skill = db.execute(select(Skill).where(Skill.id == payload.skill_id)).scalar_one_or_none()
    if role is None or skill is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Career role or skill not found")

    req = db.execute(
        select(CareerRequiredSkill).where(
            CareerRequiredSkill.career_role_id == role_id,
            CareerRequiredSkill.skill_id == payload.skill_id,
        )
    ).scalar_one_or_none()
    if req is None:
        req = CareerRequiredSkill(
            career_role_id=role_id,
            skill_id=payload.skill_id,
            required_level=payload.required_level,
            importance_weight=payload.importance_weight,
        )
        db.add(req)
    else:
        req.required_level = payload.required_level
        req.importance_weight = payload.importance_weight
    db.commit()
    return {"career_role_id": role_id, "skill_name": skill.name, "required_level": req.required_level}


@router.post("/assessments", response_model=AssessmentOut, status_code=status.HTTP_201_CREATED)
def create_assessment(
    payload: AdminAssessmentCreate,
    _: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> AssessmentOut:
    ass = Assessment(**payload.model_dump())
    db.add(ass)
    db.commit()
    db.refresh(ass)
    return AssessmentOut(
        id=ass.id,
        title=ass.title,
        category=ass.category,
        description=ass.description,
        duration_minutes=ass.duration_minutes,
        is_active=ass.is_active,
        question_count=0,
    )


@router.post("/assessments/{assessment_id}/questions", status_code=status.HTTP_201_CREATED)
def add_assessment_question(
    assessment_id: int,
    payload: AdminQuestionCreate,
    _: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> dict:
    ass = db.execute(select(Assessment).where(Assessment.id == assessment_id)).scalar_one_or_none()
    if ass is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Assessment not found")
    q = AssessmentQuestion(assessment_id=assessment_id, **payload.model_dump())
    db.add(q)
    db.commit()
    db.refresh(q)
    return {"id": q.id, "assessment_id": assessment_id}


@router.get("/resources", response_model=list[LearningResourceOut])
def list_learning_resources(
    _: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> list[LearningResourceOut]:
    rows = db.execute(select(LearningResource).order_by(LearningResource.id.asc())).scalars().all()
    return [LearningResourceOut.model_validate(r) for r in rows]


@router.post("/resources", response_model=LearningResourceOut, status_code=status.HTTP_201_CREATED)
def create_learning_resource(
    payload: LearningResourceCreate,
    _: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> LearningResourceOut:
    skill = db.execute(select(Skill).where(Skill.name == payload.skill_name)).scalar_one_or_none()
    res = LearningResource(
        skill_id=skill.id if skill else None,
        **payload.model_dump(),
    )
    db.add(res)
    db.commit()
    db.refresh(res)
    return LearningResourceOut.model_validate(res)


@router.get("/reports", response_model=list[ReportOut])
def all_reports(
    _: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> list[ReportOut]:
    rows = db.execute(select(Report).order_by(Report.id.desc()).limit(50)).scalars().all()
    return [ReportOut.model_validate(r) for r in rows]


@router.get("/ai-logs", response_model=list[AILogOut])
def all_ai_logs(
    _: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> list[AILogOut]:
    rows = db.execute(select(AILog).order_by(AILog.id.desc()).limit(50)).scalars().all()
    return [AILogOut.model_validate(r) for r in rows]
