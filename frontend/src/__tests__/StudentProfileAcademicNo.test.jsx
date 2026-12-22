import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { describe, expect, it, vi } from "vitest";
import { StudentProfile } from "../pages/student/StudentProfile";

const mockGetProfile = vi.fn();
const mockUpdateProfile = vi.fn();
const mockVerifyAcademicNo = vi.fn();

vi.mock("../api/endpoints", () => ({
  studentApi: {
    getProfile: (...args) => mockGetProfile(...args),
    updateProfile: (...args) => mockUpdateProfile(...args),
    verifyAcademicNo: (...args) => mockVerifyAcademicNo(...args),
  },
  skillsApi: {
    list: vi.fn().mockResolvedValue({ data: [] }),
  },
  roadmapApi: {
    listResources: vi.fn().mockResolvedValue({ data: [] }),
  },
}));

describe("StudentProfile Academic No / Roll No Verification", () => {
  it("validates Academic No format, saves valid Roll No, and warns on wrong Roll No check", async () => {
    const baseProfile = {
      id: "prof-1",
      user_id: "user-1",
      email: "abhinav@example.com",
      is_demo: false,
      full_name: "koyyada abhinav",
      academic_no: null,
      academic_no_verified: false,
      academic_no_locked: false,
      expected_academic_no_set: false,
      university: "kamala",
      degree: "B.Tech",
      major: "CSE",
      graduation_year: 2027,
      cgpa: 8.2,
      career_goal: "Full Stack Developer",
      bio: "Sample bio",
      interests: [],
      certifications: [],
      projects: [],
      skills: [],
      academic_records: [],
      resume: null,
    };

    mockGetProfile.mockResolvedValueOnce({ data: baseProfile });
    mockGetProfile.mockResolvedValueOnce({
      data: { ...baseProfile, academic_no: "22281A0501", academic_no_verified: false },
    });
    mockUpdateProfile.mockResolvedValueOnce({
      data: { ...baseProfile, academic_no: "22281A0501" },
    });
    mockVerifyAcademicNo.mockRejectedValueOnce({
      response: {
        status: 400,
        data: {
          detail:
            "Wrong Roll Number! '22281A0999' does not match your saved Academic Roll Number (22281A0501).",
        },
      },
    });

    render(
      <MemoryRouter>
        <StudentProfile />
      </MemoryRouter>
    );

    const academicInput = await screen.findByLabelText(/Academic No \/ Roll No/i);
    expect(academicInput).toBeInTheDocument();

    // Entering an invalid dummy roll number warns immediately
    fireEvent.change(academicInput, { target: { value: "123456" } });
    expect(screen.getByText(/Wrong Roll Number!/i)).toBeInTheDocument();

    // Entering a valid roll number clears warning and saves
    fireEvent.change(academicInput, { target: { value: "22281A0501" } });
    fireEvent.click(screen.getByRole("button", { name: /Save Profile/i }));

    await waitFor(() => {
      expect(mockUpdateProfile).toHaveBeenCalledWith(
        expect.objectContaining({ academic_no: "22281A0501" })
      );
    });

    // After saving, typing a different/wrong roll number into the Academic No field warns and blocks saving
    fireEvent.change(academicInput, { target: { value: "22281A0888" } });
    expect(
      screen.getByText(/does not match your registered Academic Roll Number/i)
    ).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: /Save Profile/i }));
    expect(mockUpdateProfile).toHaveBeenCalledTimes(1);

    // After saving, entering a wrong roll number in Verify Roll No warns clearly
    const verifyInput = await screen.findByLabelText(/Verify Roll No/i);
    fireEvent.change(verifyInput, { target: { value: "22281A0999" } });
    fireEvent.click(screen.getByRole("button", { name: /Check Roll No/i }));

    await waitFor(() => {
      expect(screen.getByText(/does not match your saved Academic Roll Number/i)).toBeInTheDocument();
    });
  });
});
