import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { describe, expect, it, vi } from "vitest";
import { LoginPage } from "../pages/auth/LoginPage";
import { RegisterPage } from "../pages/auth/RegisterPage";

const mockRegister = vi.fn();

vi.mock("../context/AuthContext", () => ({
  useAuth: () => ({
    login: vi.fn(),
    register: mockRegister,
    user: null,
    loading: false,
  }),
}));

describe("Auth Pages", () => {
  it("renders SkillVista AI login form and demo quick-fill buttons", () => {
    render(
      <MemoryRouter>
        <LoginPage />
      </MemoryRouter>
    );
    expect(screen.getByText("SkillVista AI")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /sign in/i })).toBeInTheDocument();
    expect(screen.getByRole("link", { name: /forgot password\?/i })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /demo student/i })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /platform admin/i })).toBeInTheDocument();
  });

  it("renders RegisterPage and formats FastAPI 422 validation arrays without crashing", async () => {
    mockRegister.mockRejectedValueOnce({
      response: {
        status: 422,
        data: {
          detail: [{ loc: ["body", "email"], msg: "value is not a valid email address" }],
        },
      },
    });

    render(
      <MemoryRouter>
        <RegisterPage />
      </MemoryRouter>
    );
    expect(screen.getByText("Create Student Account")).toBeInTheDocument();

    fireEvent.change(screen.getByPlaceholderText("Aarav Sharma"), {
      target: { value: "Test Student" },
    });
    fireEvent.change(screen.getByPlaceholderText("aarav@college.edu"), {
      target: { value: "bad@example.com" },
    });
    fireEvent.change(screen.getByPlaceholderText("••••••••"), {
      target: { value: "Password123!" },
    });
    fireEvent.click(screen.getByRole("button", { name: /register & launch dashboard/i }));

    await waitFor(() => {
      expect(screen.getByText(/email: value is not a valid email address/i)).toBeInTheDocument();
    });
  });
});
