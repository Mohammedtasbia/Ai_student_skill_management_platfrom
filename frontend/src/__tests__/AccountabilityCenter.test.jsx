import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { describe, expect, it, vi } from "vitest";
import { AccountabilityCenter } from "../pages/student/AccountabilityCenter";
import { accountabilityApi } from "../api/endpoints";

vi.mock("../api/endpoints", () => ({
  accountabilityApi: {
    getDashboard: vi.fn(),
    saveSchedule: vi.fn(),
    syncFromRoadmap: vi.fn(),
    createActivity: vi.fn(),
    updateActivity: vi.fn(),
    completeActivity: vi.fn(),
    deleteActivity: vi.fn(),
    markNotificationRead: vi.fn(),
    markAllNotificationsRead: vi.fn(),
    updatePreferences: vi.fn(),
    runReminders: vi.fn(),
    generateRecovery: vi.fn(),
    respondRecovery: vi.fn(),
  },
}));

const MOCK_DASHBOARD = {
  schedule: {
    id: "sched-1",
    title: "Weekly AI & Core CS Plan",
    week_start_date: "2026-12-14",
    week_end_date: "2026-12-20",
    timezone: "Asia/Kolkata",
    weekly_study_hours_target: 10,
    available_days: ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat"],
    status: "active",
    schedule_history: [
      {
        timestamp: "2026-12-18T10:00:00Z",
        action: "schedule_created",
        summary: "Created weekly schedule",
      },
    ],
  },
  weekly_completion_percent: 50,
  planned_count: 2,
  completed_count: 1,
  incomplete_count: 1,
  overdue_count: 1,
  upcoming_deadline_count: 1,
  completed_minutes: 60,
  total_planned_minutes: 150,
  completed_activities: [
    {
      id: "act-1",
      schedule_id: "sched-1",
      title: "Python Asyncio Review",
      skill_name: "Python",
      activity_type: "study",
      priority: "medium",
      estimated_minutes: 60,
      scheduled_date: "2026-12-18",
      scheduled_start_time: "18:00",
      due_at: "2026-12-18T18:00:00Z",
      rescheduled_count: 0,
      status: "completed",
      is_overdue: false,
      is_upcoming_deadline: false,
    },
  ],
  incomplete_activities: [
    {
      id: "act-2",
      schedule_id: "sched-1",
      title: "Transformer Attention Lab",
      skill_name: "Deep Learning & LLMs",
      activity_type: "practice",
      priority: "high",
      estimated_minutes: 90,
      scheduled_date: "2026-12-17",
      scheduled_start_time: "10:00",
      due_at: "2026-12-17T10:00:00Z",
      rescheduled_count: 0,
      status: "planned",
      is_overdue: true,
      is_upcoming_deadline: false,
    },
  ],
  overdue_activities: [
    {
      id: "act-2",
      schedule_id: "sched-1",
      title: "Transformer Attention Lab",
      skill_name: "Deep Learning & LLMs",
      activity_type: "practice",
      priority: "high",
      estimated_minutes: 90,
      scheduled_date: "2026-12-17",
      scheduled_start_time: "10:00",
      due_at: "2026-12-17T10:00:00Z",
      rescheduled_count: 0,
      status: "planned",
      is_overdue: true,
      is_upcoming_deadline: false,
    },
  ],
  upcoming_deadlines: [
    {
      id: "act-3",
      schedule_id: "sched-1",
      title: "Graph Algorithms Drill",
      skill_name: "DSA",
      activity_type: "practice",
      priority: "medium",
      estimated_minutes: 45,
      scheduled_date: "2026-12-19",
      scheduled_start_time: "19:00",
      due_at: "2026-12-19T19:00:00Z",
      rescheduled_count: 0,
      status: "planned",
      is_overdue: false,
      is_upcoming_deadline: true,
    },
  ],
  all_activities: [
    {
      id: "act-1",
      schedule_id: "sched-1",
      title: "Python Asyncio Review",
      skill_name: "Python",
      activity_type: "study",
      priority: "medium",
      estimated_minutes: 60,
      scheduled_date: "2026-12-18",
      scheduled_start_time: "18:00",
      due_at: "2026-12-18T18:00:00Z",
      rescheduled_count: 0,
      status: "completed",
      is_overdue: false,
      is_upcoming_deadline: false,
    },
    {
      id: "act-2",
      schedule_id: "sched-1",
      title: "Transformer Attention Lab",
      skill_name: "Deep Learning & LLMs",
      activity_type: "practice",
      priority: "high",
      estimated_minutes: 90,
      scheduled_date: "2026-12-17",
      scheduled_start_time: "10:00",
      due_at: "2026-12-17T10:00:00Z",
      rescheduled_count: 0,
      status: "planned",
      is_overdue: true,
      is_upcoming_deadline: false,
    },
  ],
  unread_notification_count: 1,
  notifications: [
    {
      id: "notif-1",
      notification_type: "deadline_reminder",
      title: "Upcoming Deadline: Graph Algorithms Drill",
      message: "Due within 8 hours.",
      channel: "in_app",
      email_status: "not_requested",
      is_read: false,
      created_at: "2026-12-19T08:00:00Z",
    },
  ],
  preferences: {
    in_app_enabled: true,
    email_enabled: false,
    daily_reminder_enabled: true,
    daily_reminder_time: "09:00",
    deadline_reminder_hours: 24,
    weekly_summary_enabled: true,
    timezone: "Asia/Kolkata",
    quiet_hours_start: null,
    quiet_hours_end: null,
    updated_at: "2026-12-19T08:00:00Z",
  },
  latest_weekly_report: {
    id: "rep-1",
    week_start_date: "2026-12-14",
    week_end_date: "2026-12-20",
    planned_count: 2,
    completed_count: 1,
    incomplete_count: 1,
    overdue_count: 1,
    completion_percent: 50,
    total_planned_minutes: 150,
    completed_minutes: 60,
    summary_text: "You completed 1 of 2 scheduled tasks (50%).",
    generated_at: "2026-12-19T08:00:00Z",
  },
  weekly_reports_history: [],
  active_recovery_plan: {
    id: "plan-1",
    schedule_id: "sched-1",
    available_hours: 6,
    preferred_days: ["Sat", "Sun"],
    analysis_summary: "Prioritized 1 overdue activity within your 6h recovery budget.",
    coaching_note: "Focus on Transformer Attention Lab first without stress.",
    proposed_slots: [
      {
        activity_id: "act-2",
        title: "Transformer Attention Lab",
        priority: "high",
        scheduled_date: "2026-12-20",
        scheduled_start_time: "11:00",
        estimated_minutes: 90,
        rationale: "High priority overdue lab.",
      },
    ],
    warnings: [],
    status: "pending_approval",
    created_at: "2026-12-19T09:00:00Z",
  },
};

describe("AccountabilityCenter", () => {
  it("renders KPIs, activities, notifications, weekly report, and recovery plan actions", async () => {
    accountabilityApi.getDashboard.mockResolvedValue({ data: MOCK_DASHBOARD });
    accountabilityApi.respondRecovery.mockResolvedValue({
      data: { ...MOCK_DASHBOARD.active_recovery_plan, status: "accepted" },
    });

    render(
      <MemoryRouter>
        <AccountabilityCenter />
      </MemoryRouter>
    );

    await waitFor(() => {
      expect(screen.getByText("AI Learning Accountability Center")).toBeInTheDocument();
    });

    expect(screen.getByText("50%")).toBeInTheDocument();
    expect(screen.getAllByText(/Transformer Attention Lab/i).length).toBeGreaterThanOrEqual(1);
    expect(screen.getByText(/Upcoming Deadline: Graph Algorithms Drill/i)).toBeInTheDocument();
    expect(screen.getByText(/You completed 1 of 2 scheduled tasks/i)).toBeInTheDocument();
    expect(screen.getByText("Accept Plan")).toBeInTheDocument();
    expect(screen.getByText("Save Edited")).toBeInTheDocument();
    expect(screen.getByText("Reject")).toBeInTheDocument();

    fireEvent.click(screen.getByText("Accept Plan"));
    await waitFor(() => {
      expect(accountabilityApi.respondRecovery).toHaveBeenCalledWith("plan-1", {
        action: "accept",
      });
    });
  });
});
