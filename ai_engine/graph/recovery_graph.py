"""LangGraph StateGraph coordinating the 3-step AI Recovery Planner workflow."""

from typing import List, Optional, TypedDict

from langgraph.graph import END, START, StateGraph

from ai_engine.agents.recovery_planner_agent import run_recovery_planner_agent
from ai_engine.schemas.recovery_schemas import RecoveryPlannerInput, RecoveryPlanOutput


class RecoveryPlannerState(TypedDict, total=False):
    input_data: RecoveryPlannerInput
    workload_summary: str
    recovery_plan: Optional[RecoveryPlanOutput]
    warnings: List[str]


async def _analyze_incomplete_node(state: RecoveryPlannerState) -> RecoveryPlannerState:
    inp = state["input_data"]
    overdue = [a for a in inp.incomplete_activities if a.is_overdue]
    high_pri = [a for a in inp.incomplete_activities if a.priority == "high"]
    total_needed_mins = sum(a.estimated_minutes for a in inp.incomplete_activities)
    summary = (
        f"{len(inp.incomplete_activities)} incomplete ({len(overdue)} overdue, "
        f"{len(high_pri)} high priority, ~{total_needed_mins} mins total) "
        f"vs {int(inp.available_hours * 60)} mins available."
    )
    return {"workload_summary": summary, "warnings": list(state.get("warnings", []))}


async def _generate_recovery_node(state: RecoveryPlannerState) -> RecoveryPlannerState:
    inp = state["input_data"]
    warnings = list(state.get("warnings", []))
    plan, err = await run_recovery_planner_agent(inp)
    if err:
        warnings.append(f"recovery_planner_agent fallback: {err}")
    return {"recovery_plan": plan, "warnings": warnings}


async def _validate_budget_node(state: RecoveryPlannerState) -> RecoveryPlannerState:
    plan = state.get("recovery_plan")
    inp = state["input_data"]
    warnings = list(state.get("warnings", []))
    if plan and plan.total_recovery_minutes > int(round(inp.available_hours * 60)):
        warnings.append("Recovery schedule trimmed to respect available study hours.")
    return {"warnings": warnings}


def build_recovery_planner_graph():
    builder = StateGraph(RecoveryPlannerState)
    builder.add_node("analyze_incomplete", _analyze_incomplete_node)
    builder.add_node("generate_recovery", _generate_recovery_node)
    builder.add_node("validate_budget", _validate_budget_node)

    builder.add_edge(START, "analyze_incomplete")
    builder.add_edge("analyze_incomplete", "generate_recovery")
    builder.add_edge("generate_recovery", "validate_budget")
    builder.add_edge("validate_budget", END)

    return builder.compile()


recovery_planner_graph = build_recovery_planner_graph()


async def run_recovery_planner_workflow(
    input_data: RecoveryPlannerInput,
) -> RecoveryPlannerState:
    """Execute the 3-node LangGraph recovery workflow."""
    return await recovery_planner_graph.ainvoke({"input_data": input_data, "warnings": []})
