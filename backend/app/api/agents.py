"""Module 3, 4, 5 & Learning Roadmap: LangGraph Multi-Agent Workflow APIs."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.app.agents.workflow import run_multi_agent_pipeline
from backend.app.core.database import get_db
from backend.app.core.security import get_current_user
from backend.app.models.entities import (
    AILog,
    CareerRecommendation,
    CareerRole,
    LearningRoadmap,
    ProgressTracking,
    Report,
    RoadmapTask,
    SkillGapResult,
    StudentProfile,
    StudentSkill,
    User,
)
from backend.app.schemas.schemas import (
    AILogOut,
    AgentRunRequest,
    AgentWorkflowResponse,
    CareerRecommendationOut,
    LearningRoadmapOut,
    ReportOut,
    RoadmapTaskOut,
    RoadmapTaskProgressUpdate,
    SkillGapOut,
)

router = APIRouter(prefix="/api/agents", tags=["AI Multi-Agents & Analysis"])


@router.post("/run", response_model=AgentWorkflowResponse)
def run_workflow(
    payload: AgentRunRequest | None = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> AgentWorkflowResponse:
    target_role = payload.target_career_role if payload else None
    if target_role:
        profile = db.execute(
            select(StudentProfile).where(StudentProfile.user_id == current_user.id)
        ).scalar_one_or_none()
        if profile:
            profile.target_career_role = target_role
            db.flush()

    state = run_multi_agent_pipeline(db, user_id=current_user.id, target_career_role=target_role)
    roadmap = db.execute(select(LearningRoadmap).where(LearningRoadmap.id == state["roadmap_id"])).scalar_one()
    report = db.execute(select(Report).where(Report.id == state["report_id"])).scalar_one()

    return AgentWorkflowResponse(
        profile_completion=state["profile_completion"],
        profile_quality_feedback=state["profile_quality_feedback"],
        overall_skill_score=state["overall_skill_score"],
        strengths=state["strengths"],
        weaknesses=state["weaknesses"],
        skill_analysis_summary=state["skill_analysis_summary"],
        target_career_role=state["target_career_role"],
        skill_gaps=[SkillGapOut(**{k: v for k, v in g.items() if k != "importance_weight"}) for g in state["skill_gaps"]],
        career_recommendations=[CareerRecommendationOut(**c) for c in state["career_recommendations"]],
        roadmap=LearningRoadmapOut.model_validate(roadmap),
        progress_summary=state["progress_summary"],
        report=ReportOut.model_validate(report),
        agents_executed=state["agents_executed"],
    )


@router.get("/skill-analysis")
def get_skill_analysis(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    skills = db.execute(
        select(StudentSkill).where(StudentSkill.user_id == current_user.id)
    ).scalars().all()
    if not skills:
        return {
            "overall_skill_score": 0.0,
            "technical_skills": [],
            "soft_skills": [],
            "strengths": [],
            "weaknesses": [],
            "ai_explanation": "Add skills or complete an assessment to unlock AI skill analysis.",
        }

    technical = [
        {"name": s.skill.name, "level": s.proficiency_level, "category": s.skill.category}
        for s in skills
        if s.skill.skill_type == "technical"
    ]
    soft = [
        {"name": s.skill.name, "level": s.proficiency_level, "category": s.skill.category}
        for s in skills
        if s.skill.skill_type == "soft"
    ]
    overall = round(sum(s.proficiency_level for s in skills) / len(skills), 1)
    strengths = [s.skill.name for s in sorted(skills, key=lambda x: x.proficiency_level, reverse=True) if s.proficiency_level >= 75]
    weaknesses = [s.skill.name for s in sorted(skills, key=lambda x: x.proficiency_level) if s.proficiency_level < 65]

    return {
        "overall_skill_score": overall,
        "technical_skills": technical,
        "soft_skills": soft,
        "strengths": strengths,
        "weaknesses": weaknesses,
        "ai_explanation": (
            f"Evaluated {len(skills)} verified & self-assessed skills (overall {overall}%). "
            f"Top strengths: {', '.join(strengths[:3]) or 'Building foundation'}. "
            f"Priority growth areas: {', '.join(weaknesses[:3]) or 'None below 65%'}."
        ),
    }


@router.get("/skill-gaps", response_model=list[SkillGapOut])
def get_skill_gaps(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[SkillGapOut]:
    rows = db.execute(
        select(SkillGapResult)
        .where(SkillGapResult.user_id == current_user.id)
        .order_by(SkillGapResult.gap_score.asc())
    ).scalars().all()
    if not rows:
        run_multi_agent_pipeline(db, user_id=current_user.id)
        rows = db.execute(
            select(SkillGapResult)
            .where(SkillGapResult.user_id == current_user.id)
            .order_by(SkillGapResult.gap_score.asc())
        ).scalars().all()
    return [
        SkillGapOut(
            skill_name=r.skill_name,
            current_level=r.current_level,
            required_level=r.required_level,
            gap_score=r.gap_score,
            priority=r.priority,
            status=r.status,
        )
        for r in rows
    ]


@router.get("/career-roles")
def list_public_career_roles(db: Session = Depends(get_db)) -> list[dict]:
    roles = db.execute(select(CareerRole).order_by(CareerRole.id.asc())).scalars().all()
    return [
        {
            "id": r.id,
            "title": r.title,
            "industry": r.industry,
            "demand_level": r.demand_level,
        }
        for r in roles
    ]


@router.get("/careers", response_model=list[CareerRecommendationOut])
def get_career_recommendations(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[CareerRecommendationOut]:
    recs = db.execute(
        select(CareerRecommendation)
        .where(CareerRecommendation.user_id == current_user.id)
        .order_by(CareerRecommendation.match_score.desc())
    ).scalars().all()
    if not recs:
        run_multi_agent_pipeline(db, user_id=current_user.id)
        recs = db.execute(
            select(CareerRecommendation)
            .where(CareerRecommendation.user_id == current_user.id)
            .order_by(CareerRecommendation.match_score.desc())
        ).scalars().all()

    return [
        CareerRecommendationOut(
            career_role_id=r.career_role.id,
            title=r.career_role.title,
            description=r.career_role.description,
            industry=r.career_role.industry,
            avg_salary_range=r.career_role.avg_salary_range,
            demand_level=r.career_role.demand_level,
            match_score=r.match_score,
            skill_similarity=r.skill_similarity,
            interest_alignment=r.interest_alignment,
            rationale=r.rationale,
            next_steps=r.next_steps or [],
            required_skills=[
                {"skill": req.skill.name, "required_level": req.required_level}
                for req in r.career_role.required_skills
            ],
        )
        for r in recs
    ]


@router.get("/roadmap", response_model=LearningRoadmapOut)
def get_learning_roadmap(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> LearningRoadmapOut:
    roadmap = db.execute(
        select(LearningRoadmap).where(LearningRoadmap.user_id == current_user.id)
    ).scalars().first()
    if roadmap is None:
        state = run_multi_agent_pipeline(db, user_id=current_user.id)
        roadmap = db.execute(
            select(LearningRoadmap).where(LearningRoadmap.id == state["roadmap_id"])
        ).scalar_one()
    return LearningRoadmapOut.model_validate(roadmap)


@router.patch("/roadmap/tasks/{task_id}", response_model=RoadmapTaskOut)
def update_roadmap_task(
    task_id: int,
    payload: RoadmapTaskProgressUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> RoadmapTaskOut:
    task = db.execute(
        select(RoadmapTask)
        .join(LearningRoadmap)
        .where(RoadmapTask.id == task_id, LearningRoadmap.user_id == current_user.id)
    ).scalar_one_or_none()
    if task is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Roadmap task not found")

    task.progress_percentage = payload.progress_percentage
    if payload.status is not None:
        task.status = payload.status
    elif payload.progress_percentage >= 100:
        task.status = "completed"
    elif payload.progress_percentage > 0:
        task.status = "in_progress"
    else:
        task.status = "pending"

    roadmap = task.roadmap
    if roadmap.tasks:
        roadmap.completion_percentage = round(
            sum(t.progress_percentage for t in roadmap.tasks) / len(roadmap.tasks), 1
        )
    profile = db.execute(select(StudentProfile).where(StudentProfile.user_id == current_user.id)).scalar_one_or_none()
    db.add(
        ProgressTracking(
            user_id=current_user.id,
            overall_skill_score=profile.overall_skill_score if profile else 0.0,
            roadmap_completion=roadmap.completion_percentage,
            note=f"Updated '{task.title}' to {task.progress_percentage}%.",
        )
    )
    db.commit()
    db.refresh(task)
    return RoadmapTaskOut.model_validate(task)


@router.get("/logs", response_model=list[AILogOut])
def my_agent_logs(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[AILogOut]:
    logs = db.execute(
        select(AILog).where(AILog.user_id == current_user.id).order_by(AILog.id.desc()).limit(25)
    ).scalars().all()
    return [AILogOut.model_validate(entry) for entry in logs]
