import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { describe, expect, it, vi } from "vitest";
import { SkillAssessment } from "../pages/student/SkillAssessment";

const mockAssessmentsLocked = [
  {
    id: "assess-1",
    skill_id: "skill-1",
    skill_name: "Python",
    title: "Python Core & Async Programming Assessment",
    description: "2-module Python evaluation.",
    difficulty: "intermediate",
    duration_minutes: 25,
    passing_score: 60,
    question_count: 20,
    total_modules: 2,
    module_1_question_count: 10,
    module_2_question_count: 10,
    module_1_passed: false,
    module_2_unlocked: false,
    module_2_passed: false,
    module_1_best_score: null,
    module_2_best_score: null,
    is_published: true,
  },
];

const mockAssessmentsUnlocked = [
  {
    ...mockAssessmentsLocked[0],
    module_1_passed: true,
    module_2_unlocked: true,
    module_1_best_score: 100,
  },
];

const { listMock, getDetailMock, submitMock, myAttemptsMock } = vi.hoisted(() => ({
  listMock: vi.fn(),
  getDetailMock: vi.fn(),
  submitMock: vi.fn(),
  myAttemptsMock: vi.fn(),
}));

vi.mock("../api/endpoints", () => ({
  assessmentApi: {
    list: listMock,
    getDetail: getDetailMock,
    submit: submitMock,
    downloadCertificate: vi.fn(),
    myAttempts: myAttemptsMock,
  },
}));

describe("SkillAssessment 2-module progression", () => {
  it("keeps Module 2 locked until Module 1 is passed, then unlocks Module 2 and issues certificate", async () => {
    listMock.mockResolvedValueOnce({ data: mockAssessmentsLocked });
    listMock.mockResolvedValueOnce({ data: mockAssessmentsUnlocked });
    listMock.mockResolvedValueOnce({
      data: [{ ...mockAssessmentsUnlocked[0], module_2_passed: true, certificate_earned: true }],
    });
    myAttemptsMock.mockResolvedValue({ data: [] });

    getDetailMock.mockResolvedValueOnce({
      data: {
        ...mockAssessmentsLocked[0],
        module_number: 1,
        module_title: "Module 1: Core Foundations",
        question_count: 1,
        questions: [
          {
            id: "q1",
            question_text: "Which keyword awaits an async coroutine?",
            question_type: "mcq",
            module_number: 1,
            options: ["yield", "await"],
            weight: 1,
          },
        ],
      },
    });
    getDetailMock.mockResolvedValueOnce({
      data: {
        ...mockAssessmentsUnlocked[0],
        module_number: 2,
        module_title: "Module 2: Applied & Advanced Mastery",
        question_count: 1,
        questions: [
          {
            id: "q2",
            question_text: "What does asyncio.gather() do?",
            question_type: "mcq",
            module_number: 2,
            options: ["Runs awaitables concurrently", "Blocks threads"],
            weight: 1,
          },
        ],
      },
    });

    submitMock.mockResolvedValueOnce({
      data: {
        id: "att-1",
        assessment_id: "assess-1",
        assessment_title: "Python Core & Async Programming Assessment",
        skill_name: "Python",
        module_number: 1,
        score_percent: 100,
        passed: true,
        next_module_unlocked: true,
        certificate: null,
        completed_at: "2026-12-18T12:00:00Z",
        question_results: [
          {
            question_id: "q1",
            question_text: "Which keyword awaits an async coroutine?",
            selected_answer: "await",
            correct_answer: "await",
            is_correct: true,
            explanation: "await suspends execution.",
          },
        ],
      },
    });
    submitMock.mockResolvedValueOnce({
      data: {
        id: "att-2",
        assessment_id: "assess-1",
        assessment_title: "Python Core & Async Programming Assessment",
        skill_name: "Python",
        module_number: 2,
        score_percent: 100,
        passed: true,
        next_module_unlocked: true,
        certificate: {
          title: "SkillVista Certified: Python",
          issuer: "SkillVista AI Assessment Board",
          certificate_id: "SV-ABCD1234",
          score_percent: 100,
          issued_at: "2026-12-18T12:05:00Z",
          file_name: "SkillVista_Python_Certificate.pdf",
          stored_file: "abc_SkillVista_Python_Certificate.pdf",
        },
        completed_at: "2026-12-18T12:05:00Z",
        question_results: [],
      },
    });

    render(
      <MemoryRouter>
        <SkillAssessment />
      </MemoryRouter>
    );

    await waitFor(() => {
      expect(screen.getByText("Module 1")).toBeInTheDocument();
      expect(screen.getByText("Module 2")).toBeInTheDocument();
      expect(screen.getAllByText(/Pass Module 1 \(60%\+\) to unlock/i).length).toBeGreaterThan(0);
      expect(screen.getByText("Locked")).toBeInTheDocument();
    });

    fireEvent.click(screen.getByRole("button", { name: /^Start$/i }));

    await waitFor(() => {
      expect(screen.getByText(/Assessment Detector & Access Permission/i)).toBeInTheDocument();
    });
    fireEvent.click(screen.getByRole("button", { name: /Start with Focus & Tab Detector/i }));

    await waitFor(() => {
      expect(screen.getByText(/Module 1 of 2/i)).toBeInTheDocument();
      expect(screen.getByText(/Detector Active/i)).toBeInTheDocument();
      expect(screen.getByText(/Which keyword awaits an async coroutine/i)).toBeInTheDocument();
    });

    fireEvent.click(screen.getByLabelText("await"));
    fireEvent.click(screen.getByRole("button", { name: /Submit Module 1/i }));

    await waitFor(() => {
      expect(screen.getByText(/Module 1 passed! Module 2/i)).toBeInTheDocument();
      expect(screen.getByRole("button", { name: /Start Module 2 Now/i })).toBeInTheDocument();
    });

    fireEvent.click(screen.getByRole("button", { name: /Start Module 2 Now/i }));

    await waitFor(() => {
      expect(screen.getByText(/Assessment Detector & Access Permission/i)).toBeInTheDocument();
    });
    fireEvent.click(screen.getByRole("button", { name: /Start with Focus & Tab Detector/i }));

    await waitFor(() => {
      expect(screen.getByText(/What does asyncio\.gather\(\) do\?/i)).toBeInTheDocument();
    });

    fireEvent.click(screen.getByLabelText("Runs awaitables concurrently"));
    fireEvent.click(screen.getByRole("button", { name: /Submit Module 2/i }));

    await waitFor(() => {
      expect(screen.getByText("SkillVista Certified: Python")).toBeInTheDocument();
      expect(screen.getByText("SV-ABCD1234")).toBeInTheDocument();
      expect(screen.getByRole("button", { name: /Download Certificate/i })).toBeInTheDocument();
    });
  });
});
