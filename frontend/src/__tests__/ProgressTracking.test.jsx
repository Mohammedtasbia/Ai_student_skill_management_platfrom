import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { describe, expect, it, vi } from "vitest";
import { ProgressTracking } from "../pages/student/ProgressTracking";
import { roadmapApi } from "../api/endpoints";

vi.mock("../api/endpoints", () => ({
  roadmapApi: {
    getProgressOverview: vi.fn(),
    listGoals: vi.fn(),
    getActivity: vi.fn(),
    createGoal: vi.fn(),
    updateGoal: vi.fn(),
    deleteGoal: vi.fn(),
  },
}));

describe("ProgressTracking", () => {
  it("renders Goal Completion Overview metrics, goal cards, priority, deadline, and activity", async () => {
    roadmapApi.getProgressOverview.mockResolvedValueOnce({
      data: {
        total_goals: 1,
        completed_goals: 0,
        active_goals: 1,
        avg_goal_progress: 65,
        total_assessments: 2,
        passed_assessments: 1,
        avg_assessment_score: 72.5,
        roadmap_completion_percent: 50,
        trend_points: [
          {
            label: "Python",
            source: "assessment",
            score: 85,
            assessment_score: 85,
            goal_progress: 65,
            benchmark: 60,
            date: "2026-12-17",
          },
        ],
      },
    });
    roadmapApi.listGoals.mockResolvedValueOnce({
      data: [
        {
          id: "g1",
          title: "Complete FastAPI Capstone",
          target_date: "2027-03-01",
          priority: "high",
          status: "active",
          progress_percent: 65,
          created_at: "2026-12-17T10:00:00Z",
        },
      ],
    });
    roadmapApi.getActivity.mockResolvedValueOnce({
      data: [
        {
          id: "a1",
          action_type: "goal_created",
          description: "Added learning goal 'Complete FastAPI Capstone' (high priority)",
          created_at: "2026-12-17T10:00:00Z",
        },
      ],
    });

    render(
      <MemoryRouter>
        <ProgressTracking />
      </MemoryRouter>
    );

    await waitFor(() => {
      expect(screen.getByText("Complete FastAPI Capstone")).toBeInTheDocument();
    });
    expect(screen.getByText("HIGH PRIORITY")).toBeInTheDocument();
    expect(screen.getByText("2027-03-01")).toBeInTheDocument();
    expect(screen.getByText("65%")).toBeInTheDocument();
    expect(screen.getByText("72.5%")).toBeInTheDocument();
  });

  it("renders meaningful empty state and creates a goal when submitted", async () => {
    roadmapApi.getProgressOverview.mockResolvedValue({
      data: {
        total_goals: 0,
        completed_goals: 0,
        active_goals: 0,
        avg_goal_progress: 0,
        total_assessments: 0,
        passed_assessments: 0,
        avg_assessment_score: 0,
        roadmap_completion_percent: 0,
        trend_points: [],
      },
    });
    roadmapApi.listGoals.mockResolvedValue({ data: [] });
    roadmapApi.getActivity.mockResolvedValue({ data: [] });
    roadmapApi.createGoal.mockResolvedValueOnce({ data: { id: "g2" } });

    render(
      <MemoryRouter>
        <ProgressTracking />
      </MemoryRouter>
    );

    await waitFor(() => {
      expect(screen.getByText("No learning goals added yet.")).toBeInTheDocument();
    });

    fireEvent.change(screen.getByPlaceholderText(/Complete FastAPI & PostgreSQL capstone/i), {
      target: { value: "Master SQL Window Functions" },
    });
    fireEvent.click(screen.getByRole("button", { name: /Add Goal/i }));

    await waitFor(() => {
      expect(roadmapApi.createGoal).toHaveBeenCalledWith({
        title: "Master SQL Window Functions",
        target_date: null,
        priority: "medium",
      });
    });
  });
});
