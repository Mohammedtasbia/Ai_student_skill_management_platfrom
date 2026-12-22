import { render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { describe, expect, it, vi } from "vitest";
import { AdminDashboard } from "../pages/admin/AdminDashboard";
import { StudentDashboard } from "../pages/student/StudentDashboard";

vi.mock("../api/endpoints", () => ({
  studentApi: {
    getDashboard: vi.fn().mockResolvedValue({
      data: {
        student_name: "Abhinav Demo",
        is_demo: true,
        career_goal: "AI/ML Engineer",
        overall_skill_score: 78,
        completed_assessments: 3,
        active_goals: 2,
        roadmap_progress_percent: 70,
        skills_breakdown: [
          { skill_id: "1", skill_name: "Python", category: "Programming", combined_score: 85, source: "assessment" },
        ],
        top_career_matches: [
          { career_id: "c1", title: "AI/ML Engineer", domain: "AI", match_percent: 92, readiness_score: 85 },
        ],
        latest_ai_insight: "Strong in Python and ready to deepen ML systems.",
        roadmap_preview: [],
        recent_activity: [],
      },
    }),
  },
  aiApi: {
    analyze: vi.fn(),
  },
  accountabilityApi: {
    getDashboard: vi.fn().mockResolvedValue({ data: null }),
  },
  adminApi: {
    overview: vi.fn().mockResolvedValue({
      data: {
        total_students: 5,
        real_students: 3,
        demo_students: 2,
        total_skills: 12,
        total_assessments: 6,
        total_assessment_attempts: 14,
        total_careers: 6,
        total_resources: 13,
        avg_student_skill_score: 76.4,
        avg_assessment_score: 81.2,
      },
    }),
  },
}));

describe("StudentDashboard and AdminDashboard", () => {
  it("renders StudentDashboard KPIs and AI insights", async () => {
    render(
      <MemoryRouter>
        <StudentDashboard />
      </MemoryRouter>
    );
    await waitFor(() => {
      expect(screen.getByText(/Welcome Back, Abhinav Demo/i)).toBeInTheDocument();
    });
    expect(screen.getAllByText("78%").length).toBeGreaterThanOrEqual(1);
    expect(screen.getByText(/Strong in Python/i)).toBeInTheDocument();
  });

  it("renders AdminDashboard overview metrics", async () => {
    render(
      <MemoryRouter>
        <AdminDashboard />
      </MemoryRouter>
    );
    await waitFor(() => {
      expect(screen.getByText("Administrator Control Center")).toBeInTheDocument();
    });
    expect(screen.getByText("3 live • 2 demo")).toBeInTheDocument();
  });
});
