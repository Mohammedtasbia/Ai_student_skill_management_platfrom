"""LangGraph StateGraph coordinating all 4 specialized SkillVista AI agents."""

from langgraph.graph import END, START, StateGraph

from ai_engine.agents.career_rec_agent import run_career_recommendation_agent
from ai_engine.agents.personalized_learning_agent import run_personalized_learning_agent
from ai_engine.agents.skill_analysis_agent import run_skill_analysis_agent
from ai_engine.agents.skill_gap_agent import run_skill_gap_agent
from ai_engine.graph.state import StudentAnalysisState
from ai_engine.schemas.agent_inputs import StudentAnalysisInput


async def _skill_analysis_node(state: StudentAnalysisState) -> StudentAnalysisState:
    inp = state["input_data"]
    warnings = list(state.get("warnings", []))
    out, err = await run_skill_analysis_agent(inp)
    if err:
        warnings.append(f"skill_analysis_agent fallback: {err}")
    return {"skill_analysis": out, "warnings": warnings}


async def _career_rec_node(state: StudentAnalysisState) -> StudentAnalysisState:
    inp = state["input_data"]
    warnings = list(state.get("warnings", []))
    out, err = await run_career_recommendation_agent(inp)
    if err:
        warnings.append(f"career_rec_agent fallback: {err}")
    return {"career_recommendations": out, "warnings": warnings}


async def _skill_gap_node(state: StudentAnalysisState) -> StudentAnalysisState:
    inp = state["input_data"]
    warnings = list(state.get("warnings", []))
    rec_out = state.get("career_recommendations")
    primary_id = rec_out.primary_recommendation_id if rec_out else None
    out, err = await run_skill_gap_agent(inp, recommended_primary_id=primary_id)
    if err:
        warnings.append(f"skill_gap_agent fallback: {err}")
    return {"skill_gaps": out, "warnings": warnings}


async def _personalized_learning_node(state: StudentAnalysisState) -> StudentAnalysisState:
    inp = state["input_data"]
    warnings = list(state.get("warnings", []))
    gap_out = state["skill_gaps"]
    assert gap_out is not None
    out, err = await run_personalized_learning_agent(inp, gap_out)
    if err:
        warnings.append(f"personalized_learning_agent fallback: {err}")
    return {"learning_plan": out, "warnings": warnings}


def build_student_analysis_graph():
    """Compile the 4-agent LangGraph StateGraph."""
    builder = StateGraph(StudentAnalysisState)
    builder.add_node("skill_analysis", _skill_analysis_node)
    builder.add_node("career_recommendation", _career_rec_node)
    builder.add_node("skill_gap", _skill_gap_node)
    builder.add_node("personalized_learning", _personalized_learning_node)

    builder.add_edge(START, "skill_analysis")
    builder.add_edge("skill_analysis", "career_recommendation")
    builder.add_edge("career_recommendation", "skill_gap")
    builder.add_edge("skill_gap", "personalized_learning")
    builder.add_edge("personalized_learning", END)

    return builder.compile()


student_analysis_graph = build_student_analysis_graph()


async def run_full_student_analysis(input_data: StudentAnalysisInput) -> StudentAnalysisState:
    """Execute the complete multi-agent LangGraph workflow for a student."""
    initial_state: StudentAnalysisState = {
        "input_data": input_data,
        "warnings": [],
    }
    result: StudentAnalysisState = await student_analysis_graph.ainvoke(initial_state)
    return result
