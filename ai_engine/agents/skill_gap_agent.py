"""Agent 3: Skill Gap Analysis Agent."""

import json

from ai_engine.agents.base import invoke_structured_agent
from ai_engine.prompts.templates import SKILL_GAP_PROMPT
from ai_engine.schemas.agent_inputs import CareerCandidateInput, StudentAnalysisInput
from ai_engine.schemas.agent_outputs import PrioritizedGapItem, SkillGapOutput


def _select_target_career(
    inp: StudentAnalysisInput,
    recommended_primary_id: str | None,
) -> CareerCandidateInput | None:
    by_id = {c.career_id: c for c in inp.career_candidates}
    if inp.target_career_id and inp.target_career_id in by_id:
        return by_id[inp.target_career_id]
    if recommended_primary_id and recommended_primary_id in by_id:
        return by_id[recommended_primary_id]
    return inp.career_candidates[0] if inp.career_candidates else None


def _deterministic_skill_gaps(target: CareerCandidateInput) -> SkillGapOutput:
    items = []
    for g in target.gaps:
        advice = (
            f"Benchmark met ({g.current_score}% / {g.required_score}%)."
            if g.gap_points <= 0
            else f"Raise {g.skill_name} by {g.gap_points} points through guided practice and assessment."
        )
        items.append(
            PrioritizedGapItem(
                skill_id=g.skill_id,
                skill_name=g.skill_name,
                current_score=g.current_score,
                required_score=g.required_score,
                gap_points=g.gap_points,
                severity=g.severity if g.severity in {"met", "minor", "moderate", "critical"} else "moderate",
                action_advice=advice,
            )
        )
    unmet = [i.skill_name for i in items if i.gap_points > 0]
    focus = (
        f"Focus first on {', '.join(unmet[:3])} to bridge key gaps for {target.career_title}."
        if unmet
        else f"All core benchmarks for {target.career_title} are currently met."
    )
    return SkillGapOutput(
        target_career_id=target.career_id,
        target_career_title=target.career_title,
        immediate_focus_summary=focus,
        prioritized_gaps=items,
    )


async def run_skill_gap_agent(
    inp: StudentAnalysisInput,
    recommended_primary_id: str | None = None,
) -> tuple[SkillGapOutput, str | None]:
    target = _select_target_career(inp, recommended_primary_id)
    if not target:
        return (
            SkillGapOutput(
                target_career_id="none",
                target_career_title="General Career Track",
                immediate_focus_summary="No target career requirements found.",
                prioritized_gaps=[],
            ),
            "No target career found.",
        )

    payload = {
        "target_career_id": target.career_id,
        "target_career_title": target.career_title,
        "readiness_score": target.readiness_score,
        "gaps": [g.model_dump() for g in target.gaps],
    }
    prompt = SKILL_GAP_PROMPT.format(input_json=json.dumps(payload, indent=2))
    ai_out, err = await invoke_structured_agent(prompt, SkillGapOutput)

    gap_lookup = {g.skill_id: g for g in target.gaps}
    if ai_out is not None:
        advice_map = {
            g.skill_id: g.action_advice for g in ai_out.prioritized_gaps if g.skill_id in gap_lookup
        }
        grounded_gaps = []
        for g in target.gaps:
            grounded_gaps.append(
                PrioritizedGapItem(
                    skill_id=g.skill_id,
                    skill_name=g.skill_name,
                    current_score=g.current_score,
                    required_score=g.required_score,
                    gap_points=g.gap_points,
                    severity=g.severity if g.severity in {"met", "minor", "moderate", "critical"} else "moderate",
                    action_advice=advice_map.get(
                        g.skill_id,
                        f"Close the {g.gap_points}-point gap in {g.skill_name}.",
                    ),
                )
            )
        return (
            SkillGapOutput(
                target_career_id=target.career_id,
                target_career_title=target.career_title,
                immediate_focus_summary=ai_out.immediate_focus_summary,
                prioritized_gaps=grounded_gaps,
            ),
            None,
        )

    return _deterministic_skill_gaps(target), err
