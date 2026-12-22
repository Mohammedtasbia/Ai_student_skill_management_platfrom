"""Agent 2: Career Recommendation Agent."""

import json

from ai_engine.agents.base import invoke_structured_agent
from ai_engine.prompts.templates import CAREER_RECOMMENDATION_PROMPT
from ai_engine.schemas.agent_inputs import StudentAnalysisInput
from ai_engine.schemas.agent_outputs import CareerRecommendationOutput, RecommendedCareerItem


def _deterministic_career_recommendations(inp: StudentAnalysisInput) -> CareerRecommendationOutput:
    candidates = sorted(inp.career_candidates, key=lambda c: c.combined_match_score, reverse=True)
    if not candidates:
        return CareerRecommendationOutput(
            primary_recommendation_id="none",
            recommended_careers=[
                RecommendedCareerItem(
                    career_id="none",
                    career_title="General Software Engineering",
                    match_percent=50.0,
                    fit_rationale="No active career catalog entries were available to rank.",
                    next_milestone="Complete foundational skill assessments.",
                )
            ],
        )

    items = []
    for c in candidates[:4]:
        top_gap = c.gaps[0].skill_name if c.gaps else "core technical skills"
        items.append(
            RecommendedCareerItem(
                career_id=c.career_id,
                career_title=c.career_title,
                match_percent=c.combined_match_score,
                fit_rationale=(
                    f"{c.readiness_score}% skill readiness combined with {c.semantic_fit_score}% "
                    f"interest alignment in {c.domain}."
                ),
                next_milestone=f"Strengthen {top_gap} to improve readiness for {c.career_title}.",
            )
        )
    return CareerRecommendationOutput(
        primary_recommendation_id=items[0].career_id,
        recommended_careers=items,
    )


async def run_career_recommendation_agent(
    inp: StudentAnalysisInput,
) -> tuple[CareerRecommendationOutput, str | None]:
    if not inp.career_candidates:
        return _deterministic_career_recommendations(inp), "No candidate careers in catalog."

    payload = {
        "student_name": inp.student_name,
        "interests": inp.interests,
        "career_goal": inp.career_goal,
        "career_candidates": [
            {
                "career_id": c.career_id,
                "career_title": c.career_title,
                "domain": c.domain,
                "readiness_score": c.readiness_score,
                "semantic_fit_score": c.semantic_fit_score,
                "combined_match_score": c.combined_match_score,
            }
            for c in inp.career_candidates
        ],
    }
    prompt = CAREER_RECOMMENDATION_PROMPT.format(input_json=json.dumps(payload, indent=2))
    ai_out, err = await invoke_structured_agent(prompt, CareerRecommendationOutput)

    career_lookup = {c.career_id: c for c in inp.career_candidates}
    if ai_out is not None:
        grounded = []
        for rec in ai_out.recommended_careers:
            cand = career_lookup.get(rec.career_id)
            if not cand:
                continue
            grounded.append(
                RecommendedCareerItem(
                    career_id=cand.career_id,
                    career_title=cand.career_title,
                    match_percent=cand.combined_match_score,
                    fit_rationale=rec.fit_rationale,
                    next_milestone=rec.next_milestone,
                )
            )
        if grounded:
            primary_id = (
                ai_out.primary_recommendation_id
                if ai_out.primary_recommendation_id in career_lookup
                else grounded[0].career_id
            )
            return (
                CareerRecommendationOutput(
                    primary_recommendation_id=primary_id,
                    recommended_careers=grounded,
                ),
                None,
            )

    return _deterministic_career_recommendations(inp), err
