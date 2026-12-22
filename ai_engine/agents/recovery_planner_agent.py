"""AI Recovery Planner Agent with strict activity-ID grounding and deterministic fallback."""

import json
from datetime import date, datetime, timedelta

from ai_engine.agents.base import invoke_structured_agent
from ai_engine.prompts.recovery_prompts import RECOVERY_PLANNER_PROMPT
from ai_engine.schemas.recovery_schemas import (
    RecoveryActivityInput,
    RecoveryPlannerInput,
    RecoveryPlanOutput,
    RecoverySlotOutput,
)

PRIORITY_RANK = {"high": 0, "medium": 1, "low": 2}
DAY_NAMES = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
START_TIMES = ["18:00", "19:30", "10:00", "16:00", "20:00"]


def _candidate_dates(start_iso: str, end_iso: str, preferred_days: list[str]) -> list[str]:
    try:
        start_d = date.fromisoformat(start_iso)
    except ValueError:
        start_d = date.today()
    today = date.today()
    anchor = max(start_d, today)
    try:
        end_d = max(date.fromisoformat(end_iso), anchor + timedelta(days=5))
    except ValueError:
        end_d = anchor + timedelta(days=6)

    pref_set = {d.strip()[:3].lower() for d in preferred_days if d.strip()}
    dates: list[str] = []
    cur = anchor
    while cur <= end_d and len(dates) < 7:
        if not pref_set or DAY_NAMES[cur.weekday()].lower() in pref_set:
            dates.append(cur.isoformat())
        cur += timedelta(days=1)

    if not dates:
        dates = [(anchor + timedelta(days=i)).isoformat() for i in range(5)]
    return dates


def _deterministic_recovery_plan(inp: RecoveryPlannerInput) -> RecoveryPlanOutput:
    budget_minutes = max(30, int(round(inp.available_hours * 60)))
    ordered = sorted(
        inp.incomplete_activities,
        key=lambda a: (0 if a.is_overdue else 1, PRIORITY_RANK.get(a.priority, 1), a.due_at_iso),
    )
    dates = _candidate_dates(inp.week_start_date, inp.week_end_date, inp.preferred_days)
    slots: list[RecoverySlotOutput] = []
    used_minutes = 0
    day_load: dict[str, int] = {d: 0 for d in dates}

    for idx, act in enumerate(ordered):
        if used_minutes + act.estimated_minutes > budget_minutes and len(slots) > 0:
            continue
        target_day = min(dates, key=lambda d: day_load[d])
        slot_time = START_TIMES[idx % len(START_TIMES)]
        day_load[target_day] += act.estimated_minutes
        used_minutes += act.estimated_minutes
        status_note = "overdue priority item" if act.is_overdue else f"{act.priority} priority task"
        slots.append(
            RecoverySlotOutput(
                activity_id=act.activity_id,
                title=act.title,
                priority=act.priority,
                scheduled_date=target_day,
                scheduled_start_time=slot_time,
                estimated_minutes=act.estimated_minutes,
                rationale=(
                    f"Prioritized {status_note}"
                    + (f" for {act.skill_name}" if act.skill_name else "")
                    + f" within your {inp.available_hours}h weekly study budget."
                ),
            )
        )

    overdue_n = sum(1 for a in inp.incomplete_activities if a.is_overdue)
    summary = (
        f"Identified {len(inp.incomplete_activities)} unfinished activit"
        f"{'y' if len(inp.incomplete_activities) == 1 else 'ies'} "
        f"({overdue_n} overdue) and placed {len(slots)} high-impact session(s) "
        f"totaling {used_minutes} mins within your {inp.available_hours}h availability."
    )
    coaching = (
        "Focus on one prioritized block per day without pressure — completing overdue items first "
        "restores momentum cleanly while protecting your rest time."
    )
    return RecoveryPlanOutput(
        analysis_summary=summary,
        coaching_note=coaching,
        total_recovery_minutes=used_minutes,
        prioritized_slots=slots,
    )


async def run_recovery_planner_agent(
    inp: RecoveryPlannerInput,
) -> tuple[RecoveryPlanOutput, str | None]:
    if not inp.incomplete_activities:
        return (
            RecoveryPlanOutput(
                analysis_summary="All planned activities for this week are already completed!",
                coaching_note="Great consistency — keep your steady pace or add new skill goals when ready.",
                total_recovery_minutes=0,
                prioritized_slots=[],
            ),
            None,
        )

    payload = inp.model_dump()
    payload["incomplete_activities"] = [a.model_dump() for a in inp.incomplete_activities[:12]]
    prompt = RECOVERY_PLANNER_PROMPT.format(input_json=json.dumps(payload, indent=2))
    ai_out, err = await invoke_structured_agent(prompt, RecoveryPlanOutput)

    lookup: dict[str, RecoveryActivityInput] = {
        a.activity_id: a for a in inp.incomplete_activities
    }
    if ai_out is not None:
        budget_minutes = max(30, int(round(inp.available_hours * 60)))
        grounded: list[RecoverySlotOutput] = []
        seen_ids: set[str] = set()
        total_mins = 0
        fallback_dates = _candidate_dates(inp.week_start_date, inp.week_end_date, inp.preferred_days)

        for idx, slot in enumerate(ai_out.prioritized_slots):
            src = lookup.get(slot.activity_id)
            if not src or src.activity_id in seen_ids:
                continue
            if total_mins + src.estimated_minutes > budget_minutes and len(grounded) > 0:
                continue
            seen_ids.add(src.activity_id)
            try:
                datetime.strptime(slot.scheduled_date, "%Y-%m-%d")
                valid_date = slot.scheduled_date
            except ValueError:
                valid_date = fallback_dates[idx % len(fallback_dates)]
            grounded.append(
                RecoverySlotOutput(
                    activity_id=src.activity_id,
                    title=src.title,
                    priority=src.priority,
                    scheduled_date=valid_date,
                    scheduled_start_time=slot.scheduled_start_time or "18:00",
                    estimated_minutes=src.estimated_minutes,
                    rationale=slot.rationale or "Prioritized unfinished learning task.",
                )
            )
            total_mins += src.estimated_minutes

        if grounded:
            return (
                RecoveryPlanOutput(
                    analysis_summary=ai_out.analysis_summary,
                    coaching_note=ai_out.coaching_note,
                    total_recovery_minutes=total_mins,
                    prioritized_slots=grounded,
                ),
                None,
            )

    return _deterministic_recovery_plan(inp), err
