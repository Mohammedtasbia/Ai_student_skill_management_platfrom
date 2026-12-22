"""Integration tests for Weekly Learning Accountability, Smart Alerts, and AI Recovery Planner."""

from datetime import date, datetime, timedelta, timezone

import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_accountability_schedule_monitoring_reminders_and_recovery(
    client: AsyncClient,
    monkeypatch: pytest.MonkeyPatch,
):
    async def _fast_deterministic_fallback(*args, **kwargs):
        return None, "deterministic_test_mode"

    monkeypatch.setattr(
        "ai_engine.agents.recovery_planner_agent.invoke_structured_agent",
        _fast_deterministic_fallback,
    )

    # 1. Register a fresh student
    reg = await client.post(
        "/api/v1/auth/register",
        json={
            "email": "accountability_student@example.com",
            "password": "Password123!",
            "full_name": "Accountability Tester",
            "career_goal": "Backend Engineer",
        },
    )
    assert reg.status_code == 201
    token = reg.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # 2. Initial dashboard never fabricates completed activities
    dash_res = await client.get("/api/v1/accountability/dashboard", headers=headers)
    assert dash_res.status_code == 200
    dash = dash_res.json()
    assert dash["planned_count"] == 0
    assert dash["completed_count"] == 0
    assert dash["weekly_completion_percent"] == 0.0
    schedule_id = dash["schedule"]["id"]

    now = datetime.now(timezone.utc)
    today = now.date()

    # 3. Create one overdue activity and one upcoming activity
    overdue_res = await client.post(
        "/api/v1/accountability/activities",
        headers=headers,
        json={
            "schedule_id": schedule_id,
            "title": "PostgreSQL Indexing Lab",
            "skill_name": "SQL",
            "activity_type": "practice",
            "priority": "high",
            "estimated_minutes": 60,
            "scheduled_date": (today - timedelta(days=1)).isoformat(),
            "scheduled_start_time": "10:00",
            "due_at": (now - timedelta(hours=5)).isoformat(),
        },
    )
    assert overdue_res.status_code == 201
    overdue_id = overdue_res.json()["id"]
    assert overdue_res.json()["is_overdue"] is True

    upcoming_res = await client.post(
        "/api/v1/accountability/activities",
        headers=headers,
        json={
            "schedule_id": schedule_id,
            "title": "Python AsyncIO Review",
            "skill_name": "Python",
            "activity_type": "study",
            "priority": "medium",
            "estimated_minutes": 45,
            "scheduled_date": today.isoformat(),
            "scheduled_start_time": "20:00",
            "due_at": (now + timedelta(hours=6)).isoformat(),
        },
    )
    assert upcoming_res.status_code == 201
    upcoming_id = upcoming_res.json()["id"]
    assert upcoming_res.json()["is_upcoming_deadline"] is True

    # 4. Complete upcoming activity -> verified 50.0% completion
    comp_res = await client.post(
        f"/api/v1/accountability/activities/{upcoming_id}/complete",
        headers=headers,
        json={"actual_minutes": 40, "notes": "Finished module notes"},
    )
    assert comp_res.status_code == 200
    assert comp_res.json()["status"] == "completed"
    assert comp_res.json()["completion"]["actual_minutes"] == 40

    dash_after_comp = (await client.get("/api/v1/accountability/dashboard", headers=headers)).json()
    assert dash_after_comp["planned_count"] == 2
    assert dash_after_comp["completed_count"] == 1
    assert dash_after_comp["incomplete_count"] == 1
    assert dash_after_comp["overdue_count"] == 1
    assert dash_after_comp["weekly_completion_percent"] == 50.0

    # 5. Smart Alerts + Deduplication check
    rem1 = await client.post("/api/v1/accountability/reminders/run", headers=headers)
    assert rem1.status_code == 200
    assert rem1.json()["notifications_created"] >= 1

    # Running again immediately must not emit duplicate notifications
    rem2 = await client.post("/api/v1/accountability/reminders/run", headers=headers)
    assert rem2.status_code == 200
    assert rem2.json()["notifications_created"] == 0

    notifs = (await client.get("/api/v1/accountability/notifications", headers=headers)).json()
    assert len(notifs) >= 1
    mark_read = await client.patch(
        f"/api/v1/accountability/notifications/{notifs[0]['id']}/read",
        headers=headers,
    )
    assert mark_read.status_code == 200
    assert mark_read.json()["is_read"] is True

    # 6. Notification Preferences + Timezone handling
    pref_res = await client.put(
        "/api/v1/accountability/preferences",
        headers=headers,
        json={
            "in_app_enabled": False,
            "email_enabled": True,
            "daily_reminder_enabled": False,
            "deadline_reminder_hours": 12,
            "timezone": "America/New_York",
        },
    )
    assert pref_res.status_code == 200
    assert pref_res.json()["in_app_enabled"] is False
    assert pref_res.json()["email_enabled"] is True
    assert pref_res.json()["timezone"] == "America/New_York"

    # 7. Rescheduling tracks history
    new_date = (today + timedelta(days=1)).isoformat()
    resched_res = await client.patch(
        f"/api/v1/accountability/activities/{overdue_id}",
        headers=headers,
        json={
            "scheduled_date": new_date,
            "scheduled_start_time": "17:30",
            "reason": "Moved to Thursday afternoon slot",
        },
    )
    assert resched_res.status_code == 200
    assert resched_res.json()["rescheduled_count"] == 1

    # 8. AI Recovery Planner requires student approval before modifying schedule
    # Create another overdue task so recovery has unfinished work
    second_overdue = await client.post(
        "/api/v1/accountability/activities",
        headers=headers,
        json={
            "schedule_id": schedule_id,
            "title": "System Design Caching Drill",
            "skill_name": "SQL",
            "activity_type": "practice",
            "priority": "high",
            "estimated_minutes": 60,
            "scheduled_date": (today - timedelta(days=1)).isoformat(),
            "scheduled_start_time": "09:00",
            "due_at": (now - timedelta(hours=3)).isoformat(),
        },
    )
    assert second_overdue.status_code == 201
    second_id = second_overdue.json()["id"]
    original_date = second_overdue.json()["scheduled_date"]

    rec_res = await client.post(
        "/api/v1/accountability/recovery/generate",
        headers=headers,
        json={
            "available_hours": 5.0,
            "preferred_days": ["Sat", "Sun"],
            "student_note": "Weekend catch-up focus",
        },
    )
    assert rec_res.status_code == 201
    plan = rec_res.json()
    assert plan["status"] == "pending_approval"
    assert len(plan["proposed_slots"]) >= 1

    # Rejecting keeps schedule completely untouched
    rej_res = await client.post(
        f"/api/v1/accountability/recovery/{plan['id']}/respond",
        headers=headers,
        json={"action": "reject"},
    )
    assert rej_res.status_code == 200
    assert rej_res.json()["status"] == "rejected"

    dash_after_reject = (
        await client.get("/api/v1/accountability/dashboard", headers=headers)
    ).json()
    matching = [a for a in dash_after_reject["all_activities"] if a["id"] == second_id]
    assert matching[0]["scheduled_date"] == original_date

    # Generate and Edit+Apply updates slot and records history
    rec_res2 = await client.post(
        "/api/v1/accountability/recovery/generate",
        headers=headers,
        json={"available_hours": 5.0, "preferred_days": ["Sat", "Sun"]},
    )
    assert rec_res2.status_code == 201
    plan2 = rec_res2.json()
    edited_target_date = (date.today() + timedelta(days=2)).isoformat()
    edit_res = await client.post(
        f"/api/v1/accountability/recovery/{plan2['id']}/respond",
        headers=headers,
        json={
            "action": "edit",
            "edited_slots": [
                {
                    "activity_id": second_id,
                    "scheduled_date": edited_target_date,
                    "scheduled_start_time": "11:00",
                }
            ],
        },
    )
    assert edit_res.status_code == 200
    assert edit_res.json()["status"] == "edited_and_accepted"

    final_dash = (await client.get("/api/v1/accountability/dashboard", headers=headers)).json()
    updated_act = [a for a in final_dash["all_activities"] if a["id"] == second_id][0]
    assert updated_act["scheduled_date"] == edited_target_date
    assert updated_act["scheduled_start_time"] == "11:00"
    history_actions = [h["action"] for h in final_dash["schedule"]["schedule_history"]]
    assert "activity_rescheduled" in history_actions
    assert "recovery_edited_and_accepted" in history_actions
