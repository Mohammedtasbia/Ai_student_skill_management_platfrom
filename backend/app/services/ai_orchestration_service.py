"""Service bridging FastAPI/PostgreSQL state with the LangGraph multi-agent engine."""

import asyncio
import sys
import uuid
from pathlib import Path
from typing import Optional

import httpx
from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

ROOT_DIR = Path(__file__).resolve().parents[3]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from app.core.config import get_settings  # noqa: E402
from app.models import (  # noqa: E402
    AcademicRecord,
    ActivityLog,
    AIAnalysisRun,
    Career,
    CareerSkillRequirement,
    LearningResource,
    ResourceSkill,
    StudentProfile,
    StudentSkill,
    User,
)
from app.services.embedding_helper import safe_embed_text  # noqa: E402
from app.services.gap_calculator_service import (  # noqa: E402
    _compute_interest_text_overlap,
    compute_career_gap_from_records,
    cosine_similarity,
)

from ai_engine.graph.orchestrator import run_full_student_analysis  # noqa: E402
from ai_engine.schemas.agent_inputs import (  # noqa: E402
    AcademicCourseInput,
    CareerCandidateInput,
    GapMetricInput,
    ResourceCandidateInput,
    SkillSnapshotInput,
    StudentAnalysisInput,
)


async def execute_ai_student_analysis(
    db: AsyncSession,
    user: User,
    profile: StudentProfile,
    target_career_id: Optional[uuid.UUID] = None,
) -> AIAnalysisRun:
    settings = get_settings()

    # 1. Gather student skills
    skills_res = await db.execute(
        select(StudentSkill)
        .options(selectinload(StudentSkill.skill))
        .where(StudentSkill.student_id == profile.id)
    )
    student_skills = skills_res.scalars().all()
    skill_score_map = {ss.skill_id: ss.combined_score for ss in student_skills}
    skill_inputs = [
        SkillSnapshotInput(
            skill_id=str(ss.skill_id),
            skill_name=ss.skill.name,
            category=ss.skill.category,
            self_rating=ss.self_rating,
            assessed_score=ss.assessed_score,
            combined_score=ss.combined_score,
            source=ss.source,
        )
        for ss in student_skills
        if ss.skill
    ]

    # 2. Gather academic courses
    acad_res = await db.execute(
        select(AcademicRecord).where(AcademicRecord.student_id == profile.id)
    )
    acad_inputs = [
        AcademicCourseInput(
            course_code=a.course_code,
            course_name=a.course_name,
            semester=a.semester,
            grade=a.grade,
            score_percent=a.score_percent,
        )
        for a in acad_res.scalars().all()
    ]

    # 3. Pre-score active careers deterministically + semantically
    cert_titles = [
        c.get("title", "") if isinstance(c, dict) else str(c)
        for c in (profile.certifications or [])
    ]
    resume_data = profile.resume_data or {}
    resume_skills = [
        s.get("skill_name", "")
        for s in resume_data.get("detected_skills", [])
        if isinstance(s, dict) and s.get("skill_name")
    ]
    resume_interests = [str(i) for i in resume_data.get("detected_interests", [])]
    student_profile_text = (
        f"Major: {profile.major or ''}. Career goal: {profile.career_goal or ''}. "
        f"Interests: {', '.join(profile.interests or [])}. "
        f"Certifications: {', '.join(t for t in cert_titles if t)}. "
        f"Projects: {', '.join(p.get('title', '') for p in (profile.projects or []))}. "
        f"Resume skills: {', '.join(resume_skills)}. "
        f"Resume interests: {', '.join(resume_interests)}. "
        f"Resume summary: {resume_data.get('summary', '')}. "
        f"Skills: {', '.join(s.skill_name for s in skill_inputs)}."
    )
    student_embedding = await asyncio.to_thread(safe_embed_text, student_profile_text)

    careers_res = await db.execute(
        select(Career)
        .options(selectinload(Career.skill_requirements).selectinload(CareerSkillRequirement.skill))
        .where(Career.is_active.is_(True))
    )
    careers = careers_res.scalars().all()
    career_candidates: list[CareerCandidateInput] = []
    for c in careers:
        if student_embedding and c.embedding:
            sem = cosine_similarity(student_embedding, list(c.embedding))
        else:
            sem = _compute_interest_text_overlap(profile, c)
        gap_resp = compute_career_gap_from_records(c, skill_score_map, sem)
        career_candidates.append(
            CareerCandidateInput(
                career_id=str(c.id),
                career_title=c.title,
                domain=c.domain,
                description=c.description,
                readiness_score=gap_resp.readiness_score,
                semantic_fit_score=gap_resp.semantic_fit_score,
                combined_match_score=gap_resp.combined_match_score,
                gaps=[
                    GapMetricInput(
                        skill_id=str(g.skill_id),
                        skill_name=g.skill_name,
                        category=g.category,
                        current_score=g.current_score,
                        required_score=g.required_score,
                        gap_points=g.gap_points,
                        severity=g.severity,
                    )
                    for g in gap_resp.gaps
                ],
            )
        )
    career_candidates.sort(key=lambda x: x.combined_match_score, reverse=True)

    # 4. Gather curated learning resources
    res_query = await db.execute(
        select(LearningResource)
        .options(selectinload(LearningResource.skill_links).selectinload(ResourceSkill.skill))
        .where(LearningResource.is_active.is_(True))
    )
    resource_candidates = [
        ResourceCandidateInput(
            resource_id=str(r.id),
            title=r.title,
            resource_type=r.resource_type,
            provider=r.provider,
            difficulty=r.difficulty,
            duration_hours=r.duration_hours,
            description=r.description,
            target_skills=[lk.skill.name for lk in r.skill_links if lk.skill],
        )
        for r in res_query.scalars().all()
    ]
    focus_skills = set(resume_skills) | {
        g.skill_name
        for c in career_candidates[:1]
        for g in c.gaps
        if g.gap_points > 0
    }
    if focus_skills:
        resource_candidates.sort(
            key=lambda rc: len(set(rc.target_skills) & focus_skills),
            reverse=True,
        )

    graph_input = StudentAnalysisInput(
        student_id=str(profile.id),
        student_name=profile.full_name,
        major=profile.major,
        cgpa=profile.cgpa,
        interests=profile.interests or [],
        career_goal=profile.career_goal,
        resume_summary=resume_data.get("summary") or None,
        resume_skills=resume_skills,
        target_career_id=str(target_career_id) if target_career_id else None,
        skills=skill_inputs,
        academics=acad_inputs,
        career_candidates=career_candidates,
        resource_candidates=resource_candidates,
    )

    state = await run_full_student_analysis(graph_input)
    warnings = state.get("warnings", [])

    skill_out = state.get("skill_analysis")
    career_out = state.get("career_recommendations")
    gap_out = state.get("skill_gaps")
    learn_out = state.get("learning_plan")

    run_record = AIAnalysisRun(
        student_id=profile.id,
        target_career_id=target_career_id,
        input_snapshot=graph_input.model_dump(mode="json"),
        skill_analysis_output=skill_out.model_dump(mode="json") if skill_out else None,
        career_rec_output=career_out.model_dump(mode="json") if career_out else None,
        gap_analysis_output=gap_out.model_dump(mode="json") if gap_out else None,
        learning_plan_output=learn_out.model_dump(mode="json") if learn_out else None,
        model_name=settings.active_llm_model,
        status="completed_with_fallback" if warnings else "completed",
        error_message="; ".join(warnings) if warnings else None,
    )
    db.add(run_record)
    db.add(
        ActivityLog(
            user_id=user.id,
            action_type="ai_analysis_run",
            description="Completed 4-agent LangGraph skill, gap, and career analysis",
            metadata_json={
                "status": run_record.status,
                "provider": settings.active_llm_provider,
                "model": settings.active_llm_model,
            },
        )
    )
    await db.commit()
    await db.refresh(run_record)
    return run_record


async def get_latest_analysis_run(
    db: AsyncSession, profile: StudentProfile
) -> Optional[AIAnalysisRun]:
    res = await db.execute(
        select(AIAnalysisRun)
        .where(AIAnalysisRun.student_id == profile.id)
        .order_by(desc(AIAnalysisRun.created_at))
        .limit(1)
    )
    return res.scalar_one_or_none()


async def list_analysis_history(
    db: AsyncSession, profile: StudentProfile
) -> list[AIAnalysisRun]:
    res = await db.execute(
        select(AIAnalysisRun)
        .where(AIAnalysisRun.student_id == profile.id)
        .order_by(desc(AIAnalysisRun.created_at))
        .limit(20)
    )
    return list(res.scalars().all())


async def check_ollama_health() -> dict:
    settings = get_settings()
    try:
        async with httpx.AsyncClient(timeout=3.0) as client:
            resp = await client.get(f"{settings.OLLAMA_BASE_URL}/api/tags")
            if resp.status_code == 200:
                models = [m.get("name") for m in resp.json().get("models", [])]
                return {"reachable": True, "configured_model": settings.OLLAMA_MODEL, "available_models": models}
    except Exception:  # noqa: BLE001
        pass
    return {"reachable": False, "configured_model": settings.OLLAMA_MODEL, "available_models": []}
