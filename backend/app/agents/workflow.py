"""LangGraph 7-Agent Multi-Agent Workflow for AI Student Skill Management."""

from __future__ import annotations

import time
from typing import Any, TypedDict
import numpy as np
import pandas as pd
from langgraph.graph import END, START, StateGraph
from sklearn.metrics.pairwise import cosine_similarity
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from backend.app.agents.llm_helper import generate_llm_explanation, record_agent_log
from backend.app.models.entities import (
    AssessmentAttempt,
    CareerRecommendation,
    CareerRequiredSkill,
    CareerRole,
    LearningResource,
    LearningRoadmap,
    ProgressTracking,
    Report,
    RoadmapTask,
    SkillGapResult,
    StudentProfile,
    StudentSkill,
    User,
)
from backend.app.repositories.student_repo import compute_profile_completion


class PlatformAgentState(TypedDict, total=False):
    user_id: int
    target_career_role: str
    profile_completion: int
    profile_quality_feedback: str
    skill_levels: dict[str, int]
    overall_skill_score: float
    strengths: list[str]
    weaknesses: list[str]
    skill_analysis_summary: str
    skill_gaps: list[dict[str, Any]]
    career_recommendations: list[dict[str, Any]]
    roadmap_id: int
    progress_summary: str
    report_id: int
    agents_executed: list[str]


def compute_skill_gap_rows(
    skill_levels: dict[str, int],
    requirements: list[CareerRequiredSkill],
) -> list[dict[str, Any]]:
    """Deterministic Python calculation of skill gaps against validated career benchmarks."""
    rows: list[dict[str, Any]] = []
    for req in requirements:
        skill_name = req.skill.name
        current = int(skill_levels.get(skill_name, 0))
        required = int(req.required_level)
        gap_score = current - required

        if current == 0:
            status = "missing"
            priority = "High"
        elif gap_score <= -20:
            status = "weak"
            priority = "High"
        elif gap_score < 0:
            status = "needs_improvement"
            priority = "Medium"
        else:
            status = "proficient"
            priority = "On Track"

        rows.append(
            {
                "skill_name": skill_name,
                "current_level": current,
                "required_level": required,
                "gap_score": gap_score,
                "priority": priority,
                "status": status,
                "importance_weight": float(req.importance_weight),
            }
        )
    rows.sort(key=lambda r: (r["gap_score"], -r["importance_weight"]))
    return rows


def build_langgraph_workflow(db: Session, *, include_report: bool = True):
    """Compile the controlled LangGraph state machine bound to a DB session."""

    def profile_quality_node(state: PlatformAgentState) -> PlatformAgentState:
        t0 = time.perf_counter()
        user_id = state["user_id"]
        profile = db.execute(
            select(StudentProfile).where(StudentProfile.user_id == user_id)
        ).scalar_one()
        skills = db.execute(
            select(StudentSkill).where(StudentSkill.user_id == user_id)
        ).scalars().all()

        completion = compute_profile_completion(profile, len(skills))
        profile.completion_percentage = completion

        missing_sections: list[str] = []
        if not profile.certifications:
            missing_sections.append("certifications")
        if not profile.projects:
            missing_sections.append("projects")
        if not profile.interests:
            missing_sections.append("interests")
        if len(skills) < 3:
            missing_sections.append("at least 3 skills")

        fallback = (
            f"Profile is {completion}% complete."
            if not missing_sections
            else f"Profile is {completion}% complete. Add {', '.join(missing_sections)} to improve recommendation precision."
        )
        feedback = generate_llm_explanation(
            f"Give 1 concise actionable sentence on student profile completeness ({completion}%), missing: {missing_sections}.",
            fallback,
        )

        record_agent_log(
            db,
            user_id=user_id,
            agent_name="Profile Quality Agent",
            action="evaluate_profile_quality",
            output_summary=f"Completion={completion}%, skills={len(skills)}",
            start_time=t0,
        )
        executed = list(state.get("agents_executed", [])) + ["Profile Quality Agent"]
        return {
            "profile_completion": completion,
            "profile_quality_feedback": feedback,
            "target_career_role": state.get("target_career_role") or profile.target_career_role,
            "agents_executed": executed,
        }

    def skill_analysis_node(state: PlatformAgentState) -> PlatformAgentState:
        t0 = time.perf_counter()
        user_id = state["user_id"]
        rows = db.execute(
            select(StudentSkill).where(StudentSkill.user_id == user_id)
        ).scalars().all()

        if rows:
            df = pd.DataFrame(
                [
                    {
                        "name": r.skill.name,
                        "type": r.skill.skill_type,
                        "category": r.skill.category,
                        "level": int(r.proficiency_level),
                    }
                    for r in rows
                ]
            )
            overall = float(np.round(df["level"].mean(), 1))
            skill_levels = dict(zip(df["name"], df["level"]))
            strengths = df[df["level"] >= 75].sort_values("level", ascending=False)["name"].tolist()
            weaknesses = df[df["level"] < 65].sort_values("level", ascending=True)["name"].tolist()
        else:
            overall = 0.0
            skill_levels = {}
            strengths = []
            weaknesses = []

        profile = db.execute(
            select(StudentProfile).where(StudentProfile.user_id == user_id)
        ).scalar_one()
        profile.overall_skill_score = overall

        fallback = (
            f"Analyzed {len(skill_levels)} skills with an average proficiency of {overall}%. "
            f"Strengths: {', '.join(strengths[:3]) or 'Building foundation'}. "
            f"Focus areas: {', '.join(weaknesses[:3]) or 'No critical weaknesses detected'}."
        )
        summary = generate_llm_explanation(
            f"Summarize student skill analysis in 2 sentences. Score={overall}%, strengths={strengths}, weaknesses={weaknesses}.",
            fallback,
        )

        record_agent_log(
            db,
            user_id=user_id,
            agent_name="Skill Analysis Agent",
            action="analyze_student_skills",
            output_summary=f"Overall={overall}%, strengths={len(strengths)}, weaknesses={len(weaknesses)}",
            start_time=t0,
        )
        executed = list(state.get("agents_executed", [])) + ["Skill Analysis Agent"]
        return {
            "skill_levels": skill_levels,
            "overall_skill_score": overall,
            "strengths": strengths,
            "weaknesses": weaknesses,
            "skill_analysis_summary": summary,
            "agents_executed": executed,
        }

    def skill_gap_node(state: PlatformAgentState) -> PlatformAgentState:
        t0 = time.perf_counter()
        user_id = state["user_id"]
        target_role_title = state["target_career_role"]

        career = db.execute(
            select(CareerRole).where(CareerRole.title == target_role_title)
        ).scalar_one_or_none()
        if career is None:
            career = db.execute(select(CareerRole)).scalars().first()
            if career:
                target_role_title = career.title

        gaps: list[dict[str, Any]] = []
        if career:
            db.execute(delete(SkillGapResult).where(SkillGapResult.user_id == user_id))
            gaps = compute_skill_gap_rows(state.get("skill_levels", {}), career.required_skills)
            for g in gaps:
                db.add(
                    SkillGapResult(
                        user_id=user_id,
                        career_role_id=career.id,
                        skill_name=g["skill_name"],
                        current_level=g["current_level"],
                        required_level=g["required_level"],
                        gap_score=g["gap_score"],
                        priority=g["priority"],
                        status=g["status"],
                    )
                )
            db.flush()

        record_agent_log(
            db,
            user_id=user_id,
            agent_name="Skill Gap Analysis Agent",
            action="compute_career_skill_gaps",
            output_summary=f"Evaluated {len(gaps)} skills against {target_role_title}",
            start_time=t0,
        )
        executed = list(state.get("agents_executed", [])) + ["Skill Gap Analysis Agent"]
        return {
            "target_career_role": target_role_title,
            "skill_gaps": gaps,
            "agents_executed": executed,
        }

    def career_recommendation_node(state: PlatformAgentState) -> PlatformAgentState:
        t0 = time.perf_counter()
        user_id = state["user_id"]
        profile = db.execute(
            select(StudentProfile).where(StudentProfile.user_id == user_id)
        ).scalar_one()
        skill_levels = state.get("skill_levels", {})
        student_interests = {i.lower() for i in (profile.interests or [])}

        roles = db.execute(select(CareerRole)).scalars().all()
        db.execute(delete(CareerRecommendation).where(CareerRecommendation.user_id == user_id))

        recommendations: list[dict[str, Any]] = []
        for role in roles:
            reqs = role.required_skills
            if not reqs:
                continue

            req_vec = np.array([[float(r.required_level) for r in reqs]])
            stu_vec = np.array([[float(skill_levels.get(r.skill.name, 0)) for r in reqs]])

            if np.linalg.norm(stu_vec) == 0:
                cos_sim = 0.0
            else:
                cos_sim = float(cosine_similarity(stu_vec, req_vec)[0][0])

            # Weighted level attainment ensures low absolute scores aren't overstated by pure angle similarity
            attainment = float(
                np.mean([min(1.0, skill_levels.get(r.skill.name, 0) / max(1, r.required_level)) for r in reqs])
            )
            skill_similarity_pct = round((0.45 * cos_sim + 0.55 * attainment) * 100, 1)

            role_tags = {t.lower() for t in (role.tags or [])}
            overlap = len(student_interests & role_tags)
            interest_pct = round(min(100.0, 55.0 + overlap * 15.0), 1) if student_interests else 0.0

            if not skill_levels:
                match_score = 0.0
            else:
                match_score = round(min(99.0, max(10.0, 0.80 * skill_similarity_pct + 0.20 * interest_pct)), 1)

            role_gaps = compute_skill_gap_rows(skill_levels, reqs)
            top_missing = [g["skill_name"] for g in role_gaps if g["gap_score"] < 0][:2]
            next_steps = [
                f"Upskill {s} to target benchmark" for s in top_missing
            ] or [f"Maintain mastery and build a capstone project for {role.title}"]

            if not skill_levels:
                fallback_rationale = (
                    f"Add skills or complete an assessment to compute your live AI match score for {role.title}."
                )
            else:
                fallback_rationale = (
                    f"{match_score}% match based on {skill_similarity_pct}% skill alignment and {interest_pct}% interest fit."
                    + (f" Focus on {', '.join(top_missing)} next." if top_missing else "")
                )
            rationale = generate_llm_explanation(
                f"Write 1-2 sentences explaining why {role.title} fits this student ({match_score}% match, gaps: {top_missing}).",
                fallback_rationale,
            )

            db.add(
                CareerRecommendation(
                    user_id=user_id,
                    career_role_id=role.id,
                    match_score=match_score,
                    skill_similarity=skill_similarity_pct,
                    interest_alignment=interest_pct,
                    rationale=rationale,
                    next_steps=next_steps,
                )
            )
            recommendations.append(
                {
                    "career_role_id": role.id,
                    "title": role.title,
                    "description": role.description,
                    "industry": role.industry,
                    "avg_salary_range": role.avg_salary_range,
                    "demand_level": role.demand_level,
                    "match_score": match_score,
                    "skill_similarity": skill_similarity_pct,
                    "interest_alignment": interest_pct,
                    "rationale": rationale,
                    "next_steps": next_steps,
                    "required_skills": [
                        {"skill": r.skill.name, "required_level": r.required_level} for r in reqs
                    ],
                }
            )

        recommendations.sort(key=lambda r: r["match_score"], reverse=True)
        db.flush()

        record_agent_log(
            db,
            user_id=user_id,
            agent_name="Career Recommendation Agent",
            action="rank_career_roles_cosine_similarity",
            output_summary=f"Ranked {len(recommendations)} roles; top={recommendations[0]['title'] if recommendations else 'N/A'}",
            start_time=t0,
        )
        executed = list(state.get("agents_executed", [])) + ["Career Recommendation Agent"]
        return {
            "career_recommendations": recommendations,
            "agents_executed": executed,
        }

    def learning_roadmap_node(state: PlatformAgentState) -> PlatformAgentState:
        t0 = time.perf_counter()
        user_id = state["user_id"]
        target_role = state["target_career_role"]
        gaps = state.get("skill_gaps", [])

        roadmap = db.execute(
            select(LearningRoadmap).where(LearningRoadmap.user_id == user_id)
        ).scalars().first()
        if roadmap is None:
            roadmap = LearningRoadmap(
                user_id=user_id,
                target_career_role=target_role,
                title=f"Personalized {target_role} Learning Roadmap",
            )
            db.add(roadmap)
            db.flush()
        else:
            roadmap.target_career_role = target_role
            roadmap.title = f"Personalized {target_role} Learning Roadmap"

        existing_tasks = {t.skill_name: t for t in roadmap.tasks}
        resources = db.execute(select(LearningResource)).scalars().all()
        resource_by_skill = {r.skill_name: r for r in resources}

        actionable = [g for g in gaps if g["gap_score"] < 0] or gaps[:3]
        for idx, gap in enumerate(actionable, start=1):
            s_name = gap["skill_name"]
            res = resource_by_skill.get(s_name)
            weeks = max(1, min(8, round(abs(gap["gap_score"]) / 10) + 1))

            if s_name in existing_tasks:
                t = existing_tasks[s_name]
                t.description = f"Close {abs(gap['gap_score'])}% skill gap in {s_name} ({gap['current_level']}% → {gap['required_level']}%)."
                t.priority = gap["priority"] if gap["priority"] != "On Track" else "Low"
                t.estimated_weeks = weeks
                t.order_index = idx
                continue

            db.add(
                RoadmapTask(
                    roadmap_id=roadmap.id,
                    resource_id=res.id if res else None,
                    skill_name=s_name,
                    title=res.title if res else f"{s_name} Mastery Track",
                    description=f"Close {abs(gap['gap_score'])}% skill gap in {s_name} ({gap['current_level']}% → {gap['required_level']}%).",
                    priority=gap["priority"] if gap["priority"] != "On Track" else "Low",
                    estimated_weeks=weeks,
                    progress_percentage=0,
                    status="pending",
                    order_index=idx,
                )
            )
        db.flush()
        db.refresh(roadmap)

        avg_comp = (
            round(sum(t.progress_percentage for t in roadmap.tasks) / len(roadmap.tasks), 1)
            if roadmap.tasks
            else 0.0
        )
        roadmap.completion_percentage = avg_comp
        roadmap.ai_summary = (
            f"Generated {len(roadmap.tasks)} prioritized milestones tailored to {target_role}."
        )
        db.flush()

        record_agent_log(
            db,
            user_id=user_id,
            agent_name="Learning Roadmap Agent",
            action="build_learning_roadmap",
            output_summary=f"Roadmap tasks={len(roadmap.tasks)}, completion={avg_comp}%",
            start_time=t0,
        )
        executed = list(state.get("agents_executed", [])) + ["Learning Roadmap Agent"]
        return {"roadmap_id": roadmap.id, "agents_executed": executed}

    def progress_analysis_node(state: PlatformAgentState) -> PlatformAgentState:
        t0 = time.perf_counter()
        user_id = state["user_id"]
        roadmap = db.execute(
            select(LearningRoadmap).where(LearningRoadmap.id == state["roadmap_id"])
        ).scalar_one()
        attempts = db.execute(
            select(AssessmentAttempt).where(AssessmentAttempt.user_id == user_id)
        ).scalars().all()
        skill_levels = state.get("skill_levels", {})
        mastered = sum(1 for v in skill_levels.values() if v >= 80)

        note = (
            f"Overall skill score {state['overall_skill_score']}%, roadmap {roadmap.completion_percentage}% complete, "
            f"{len(attempts)} assessments completed, {mastered} skills mastered."
        )
        db.add(
            ProgressTracking(
                user_id=user_id,
                overall_skill_score=state["overall_skill_score"],
                roadmap_completion=roadmap.completion_percentage,
                completed_assessments=len(attempts),
                skills_mastered=mastered,
                note=note,
            )
        )
        db.flush()

        record_agent_log(
            db,
            user_id=user_id,
            agent_name="Progress Analysis Agent",
            action="track_student_progress",
            output_summary=note,
            start_time=t0,
        )
        executed = list(state.get("agents_executed", [])) + ["Progress Analysis Agent"]
        return {"progress_summary": note, "agents_executed": executed}

    def reporting_node(state: PlatformAgentState) -> PlatformAgentState:
        t0 = time.perf_counter()
        user_id = state["user_id"]
        user = db.execute(select(User).where(User.id == user_id)).scalar_one()
        roadmap = db.execute(
            select(LearningRoadmap).where(LearningRoadmap.id == state["roadmap_id"])
        ).scalar_one()
        top_career = state["career_recommendations"][0] if state.get("career_recommendations") else None

        gap_md = "\n".join(
            f"- **{g['skill_name']}**: Current {g['current_level']}% vs Required {g['required_level']}% (Gap {g['gap_score']}%, Priority: {g['priority']})"
            for g in state.get("skill_gaps", [])
        )
        task_md = "\n".join(
            f"- **{t.title}** ({t.skill_name}) — {t.progress_percentage}% [{t.priority}]"
            for t in roadmap.tasks
        )
        md = (
            f"# Comprehensive AI Skill & Career Report — {user.full_name}\n\n"
            f"**Target Role:** {state['target_career_role']}  \n"
            f"**Profile Completeness:** {state['profile_completion']}%  \n"
            f"**Overall Skill Score:** {state['overall_skill_score']}%  \n"
            f"**Top Career Match:** {top_career['title'] + ' (' + str(top_career['match_score']) + '%)' if top_career else 'N/A'}  \n"
            f"**Roadmap Completion:** {roadmap.completion_percentage}%\n\n"
            f"## Skill Analysis\n{state['skill_analysis_summary']}\n\n"
            f"## Skill Gap Summary\n{gap_md or '- All benchmarks met.'}\n\n"
            f"## Learning Roadmap\n{task_md or '- No active tasks.'}\n\n"
            f"## Progress Summary\n{state['progress_summary']}\n"
        )

        report = Report(
            user_id=user_id,
            report_type="comprehensive",
            title=f"AI Comprehensive Skill Report — {state['target_career_role']}",
            content_markdown=md,
            metrics={
                "profile_completion": state["profile_completion"],
                "overall_skill_score": state["overall_skill_score"],
                "roadmap_completion": roadmap.completion_percentage,
                "top_career": top_career["title"] if top_career else None,
                "top_match_score": top_career["match_score"] if top_career else None,
            },
        )
        db.add(report)
        db.flush()

        record_agent_log(
            db,
            user_id=user_id,
            agent_name="Reporting Agent",
            action="generate_comprehensive_report",
            output_summary=f"Created report_id={report.id}",
            start_time=t0,
        )
        executed = list(state.get("agents_executed", [])) + ["Reporting Agent"]
        return {"report_id": report.id, "agents_executed": executed}

    graph = StateGraph(PlatformAgentState)
    graph.add_node("profile_quality", profile_quality_node)
    graph.add_node("skill_analysis", skill_analysis_node)
    graph.add_node("skill_gap", skill_gap_node)
    graph.add_node("career_recommendation", career_recommendation_node)
    graph.add_node("learning_roadmap", learning_roadmap_node)
    graph.add_node("progress_analysis", progress_analysis_node)
    if include_report:
        graph.add_node("reporting", reporting_node)

    graph.add_edge(START, "profile_quality")
    graph.add_edge("profile_quality", "skill_analysis")
    graph.add_edge("skill_analysis", "skill_gap")
    graph.add_edge("skill_gap", "career_recommendation")
    graph.add_edge("career_recommendation", "learning_roadmap")
    graph.add_edge("learning_roadmap", "progress_analysis")
    if include_report:
        graph.add_edge("progress_analysis", "reporting")
        graph.add_edge("reporting", END)
    else:
        graph.add_edge("progress_analysis", END)

    return graph.compile()


def sync_student_ai_insights(db: Session, *, user_id: int) -> PlatformAgentState:
    """Recompute analysis, skill gaps, career matches, and roadmap after skill CRUD."""
    compiled = build_langgraph_workflow(db, include_report=False)
    final_state = compiled.invoke({"user_id": user_id, "agents_executed": []})
    db.commit()
    return final_state


def run_multi_agent_pipeline(
    db: Session,
    *,
    user_id: int,
    target_career_role: str | None = None,
) -> PlatformAgentState:
    """Invoke the compiled 7-agent LangGraph workflow and commit changes."""
    compiled = build_langgraph_workflow(db)
    initial: PlatformAgentState = {"user_id": user_id, "agents_executed": []}
    if target_career_role:
        initial["target_career_role"] = target_career_role
    final_state = compiled.invoke(initial)
    db.commit()
    return final_state
