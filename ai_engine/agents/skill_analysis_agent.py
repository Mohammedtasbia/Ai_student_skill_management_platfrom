"""Agent 1: Skill Analysis Agent."""

import json

from ai_engine.agents.base import invoke_structured_agent
from ai_engine.prompts.templates import SKILL_ANALYSIS_PROMPT
from ai_engine.schemas.agent_inputs import StudentAnalysisInput
from ai_engine.schemas.agent_outputs import SkillAnalysisOutput, SkillHighlight


def _deterministic_skill_analysis(inp: StudentAnalysisInput) -> SkillAnalysisOutput:
    sorted_skills = sorted(inp.skills, key=lambda s: s.combined_score, reverse=True)
    avg = sum(s.combined_score for s in sorted_skills) / len(sorted_skills) if sorted_skills else 0.0

    if avg >= 85:
        label = "Advanced"
    elif avg >= 70:
        label = "Proficient"
    elif avg >= 50:
        label = "Competent"
    else:
        label = "Developing"

    strengths = [
        SkillHighlight(
            skill_id=s.skill_id,
            skill_name=s.skill_name,
            score=s.combined_score,
            observation=f"Strong proficiency ({s.combined_score}%) verified via {s.source}.",
        )
        for s in sorted_skills[:3]
        if s.combined_score >= 65
    ]
    weak_areas = [
        SkillHighlight(
            skill_id=s.skill_id,
            skill_name=s.skill_name,
            score=s.combined_score,
            observation=f"Currently at {s.combined_score}%; targeted practice will raise career readiness.",
        )
        for s in sorted(sorted_skills, key=lambda s: s.combined_score)[:3]
    ]

    strength_names = ", ".join(s.skill_name for s in strengths[:2]) or "foundational areas"
    weak_names = ", ".join(w.skill_name for w in weak_areas[:2]) or "core technical skills"
    summary = (
        f"{inp.student_name} demonstrates an average skill proficiency of {avg:.1f}% ({label}). "
        f"Notable strengths include {strength_names}, while focused improvement in {weak_names} "
        f"will accelerate progress toward {inp.career_goal or 'target engineering roles'}."
    )
    acad_note = (
        f"CGPA {inp.cgpa} across {len(inp.academics)} recorded courses aligns well with technical skill growth."
        if inp.cgpa is not None
        else f"{len(inp.academics)} academic courses recorded; adding coursework grades refines alignment."
    )

    return SkillAnalysisOutput(
        executive_summary=summary,
        overall_readiness_label=label,
        top_strengths=strengths,
        weak_areas=weak_areas,
        academic_alignment_note=acad_note,
    )


async def run_skill_analysis_agent(
    inp: StudentAnalysisInput,
) -> tuple[SkillAnalysisOutput, str | None]:
    payload = {
        "student_name": inp.student_name,
        "major": inp.major,
        "cgpa": inp.cgpa,
        "career_goal": inp.career_goal,
        "skills": [s.model_dump() for s in inp.skills],
        "academics": [a.model_dump() for a in inp.academics],
    }
    prompt = SKILL_ANALYSIS_PROMPT.format(input_json=json.dumps(payload, indent=2))
    ai_out, err = await invoke_structured_agent(prompt, SkillAnalysisOutput)

    skill_lookup = {s.skill_id: s for s in inp.skills}
    if ai_out is not None:
        # Enforce zero-fabrication grounding on skill IDs and scores
        grounded_strengths = [
            SkillHighlight(
                skill_id=h.skill_id,
                skill_name=skill_lookup[h.skill_id].skill_name,
                score=skill_lookup[h.skill_id].combined_score,
                observation=h.observation,
            )
            for h in ai_out.top_strengths
            if h.skill_id in skill_lookup and skill_lookup[h.skill_id].combined_score >= 50
        ]
        grounded_weak = [
            SkillHighlight(
                skill_id=h.skill_id,
                skill_name=skill_lookup[h.skill_id].skill_name,
                score=skill_lookup[h.skill_id].combined_score,
                observation=h.observation,
            )
            for h in ai_out.weak_areas
            if h.skill_id in skill_lookup
        ]
        weak_ids = {w.skill_id for w in grounded_weak}
        for s in sorted(inp.skills, key=lambda x: x.combined_score):
            if s.combined_score < 50 and s.skill_id not in weak_ids:
                grounded_weak.append(
                    SkillHighlight(
                        skill_id=s.skill_id,
                        skill_name=s.skill_name,
                        score=s.combined_score,
                        observation=f"Currently at {s.combined_score}%; focused practice will improve career readiness.",
                    )
                )
                weak_ids.add(s.skill_id)
        ai_out.top_strengths = grounded_strengths
        ai_out.weak_areas = grounded_weak
        return ai_out, None

    return _deterministic_skill_analysis(inp), err
