import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { describe, expect, it, vi } from "vitest";
import { ResumeModule } from "../pages/student/ResumeModule";

vi.mock("../api/endpoints", () => ({
  studentApi: {
    getProfile: vi.fn().mockResolvedValue({
      data: {
        is_demo: false,
        resume: {
          file_name: "abhinav_resume.pdf",
          completeness_score: 88,
          summary: "Resume highlights strengths in Python, Machine Learning.",
          resume_objective: "Aspiring AI/ML Engineer.",
          extracted_text: "Abhinav\nSkills: Python, Machine Learning\nEducation: B.Tech CSE",
          extracted_text_preview: "Abhinav\nSkills: Python, Machine Learning",
          candidate_info: {
            name: "Abhinav",
            email: "abhinav@example.com",
            phone: "+91 9876543210",
            links: ["https://github.com/abhinav"],
          },
          section_checklist: [
            { section: "Contact & Profile Links", present: true, detail: "abhinav@example.com" },
          ],
          strengths: ["Matches verified skill tracks: Python."],
          improvement_suggestions: ["Complete Python assessment."],
          detected_skills: [{ skill_id: "s1", skill_name: "Python", category: "Programming", matched_keywords: ["python"] }],
          additional_skills: ["Java"],
          detected_interests: ["Generative AI", "Machine Learning"],
          recommended_interests: ["Deep Learning & LLMs"],
          education: ["B.Tech Computer Science"],
          experience: ["Backend Intern at TechCorp"],
          extracted_projects: [{ title: "Study Pattern AI", summary: "Tracks study habits" }],
          extracted_certifications: ["AWS Cloud Practitioner"],
          other_sections: [],
          recommended_careers: [
            {
              career_id: "c1",
              career_title: "AI/ML Engineer",
              domain: "Artificial Intelligence",
              match_score: 82,
              matched_skills: ["Python"],
              missing_skills: ["Deep Learning & LLMs"],
            },
          ],
          recommended_assessments: [
            {
              assessment_id: "a1",
              title: "Python Core Assessment",
              skill_name: "Python",
              difficulty: "intermediate",
              duration_minutes: 15,
              reason: "Verify your resume skill in Python.",
            },
          ],
          recommended_courses: [
            {
              resource_id: "r1",
              title: "Advanced Python & Async Systems Mastery",
              resource_type: "course",
              provider: "Coursera",
              difficulty: "intermediate",
              duration_hours: 12,
              url: "https://example.com/course",
              youtube_url: "https://www.youtube.com/watch?v=abcd1234efg",
              theory_notes: "Asyncio patterns with `asyncio.gather`.",
              matched_skills: ["Python"],
              match_reason: "Matches your resume skills in Python.",
            },
          ],
        },
      },
    }),
  },
  roadmapApi: {
    generate: vi.fn(),
  },
}));

describe("ResumeModule", () => {
  it("renders studio tabs for audit, extracted dossier, careers, and courses", async () => {
    render(
      <MemoryRouter>
        <ResumeModule />
      </MemoryRouter>
    );

    await waitFor(() => {
      expect(screen.getByText(/Resume Intelligence Studio/i)).toBeInTheDocument();
      expect(screen.getByText("88%")).toBeInTheDocument();
    });

    fireEvent.click(screen.getByRole("button", { name: /Extracted Resume/i }));
    expect(screen.getByText("Study Pattern AI")).toBeInTheDocument();
    expect(screen.getByText("Backend Intern at TechCorp")).toBeInTheDocument();
    expect(screen.getByText("AWS Cloud Practitioner")).toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: /Careers & Assessments/i }));
    expect(screen.getByText("AI/ML Engineer")).toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: /Courses & Video Studio/i }));
    expect(screen.getAllByText("Advanced Python & Async Systems Mastery").length).toBeGreaterThan(0);
  });
});
