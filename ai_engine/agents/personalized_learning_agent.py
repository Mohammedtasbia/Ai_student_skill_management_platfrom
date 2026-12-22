"""Agent 4: Personalized Learning Agent."""

import json

from ai_engine.agents.base import invoke_structured_agent
from ai_engine.prompts.templates import PERSONALIZED_LEARNING_PROMPT
from ai_engine.schemas.agent_inputs import StudentAnalysisInput
from ai_engine.schemas.agent_outputs import (
    PersonalizedLearningOutput,
    RoadmapStepOutput,
    SkillGapOutput,
)


def _deterministic_learning_plan(
    inp: StudentAnalysisInput,
    gap_output: SkillGapOutput,
) -> PersonalizedLearningOutput:
    steps: list[RoadmapStepOutput] = []
    for idx, res in enumerate(inp.resource_candidates[:5]):
        week_num = min(8, idx * 2 + 1)
        skills_str = ", ".join(res.target_skills[:2]) or "target competencies"
        steps.append(
            RoadmapStepOutput(
                week_number=week_num,
                phase_title=f"Weeks {week_num}-{min(8, week_num + 1)}: {res.resource_type.title()}",
                resource_id=res.resource_id,
                resource_title=res.title,
                resource_type=res.resource_type,
                rationale=f"Builds {skills_str} via {res.provider} ({res.duration_hours} hrs).",
            )
        )
    return PersonalizedLearningOutput(
        roadmap_title=f"8-Week {gap_output.target_career_title} Action Plan",
        total_weeks=8,
        study_strategy_tip="Dedicate 6-8 focused hours weekly and complete an assessment after each phase.",
        roadmap_steps=steps,
    )


async def run_personalized_learning_agent(
    inp: StudentAnalysisInput,
    gap_output: SkillGapOutput,
) -> tuple[PersonalizedLearningOutput, str | None]:
    if not inp.resource_candidates:
        return _deterministic_learning_plan(inp, gap_output), "No learning resources available."

    payload = {
        "target_career_title": gap_output.target_career_title,
        "prioritized_gaps": [g.model_dump() for g in gap_output.prioritized_gaps if g.gap_points > 0][:6],
        "resource_candidates": [
            {
                "resource_id": r.resource_id,
                "title": r.title,
                "resource_type": r.resource_type,
                "provider": r.provider,
                "difficulty": r.difficulty,
                "duration_hours": r.duration_hours,
                "target_skills": r.target_skills,
            }
            for r in inp.resource_candidates[:6]
        ],
    }
    prompt = PERSONALIZED_LEARNING_PROMPT.format(input_json=json.dumps(payload, indent=2))
    ai_out, err = await invoke_structured_agent(prompt, PersonalizedLearningOutput)

    res_lookup = {r.resource_id: r for r in inp.resource_candidates}
    if ai_out is not None:
        grounded_steps: list[RoadmapStepOutput] = []
        seen_ids: set[str] = set()
        for step in ai_out.roadmap_steps:
            cand = res_lookup.get(step.resource_id)
            if not cand or cand.resource_id in seen_ids:
                continue
            seen_ids.add(cand.resource_id)
            grounded_steps.append(
                RoadmapStepOutput(
                    week_number=step.week_number,
                    phase_title=step.phase_title,
                    resource_id=cand.resource_id,
                    resource_title=cand.title,
                    resource_type=cand.resource_type,
                    rationale=step.rationale,
                )
            )
        if grounded_steps:
            grounded_steps.sort(key=lambda s: s.week_number)
            return (
                PersonalizedLearningOutput(
                    roadmap_title=ai_out.roadmap_title,
                    total_weeks=ai_out.total_weeks,
                    study_strategy_tip=ai_out.study_strategy_tip,
                    roadmap_steps=grounded_steps,
                ),
                None,
            )

    return _deterministic_learning_plan(inp, gap_output), err
