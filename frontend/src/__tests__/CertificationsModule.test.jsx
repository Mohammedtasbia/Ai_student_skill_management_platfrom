import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { describe, expect, it, vi } from "vitest";
import { CertificationsModule } from "../pages/student/CertificationsModule";

vi.mock("../api/endpoints", () => ({
  studentApi: {
    getProfile: vi.fn().mockResolvedValue({
      data: {
        is_demo: false,
        certifications: [
          {
            title: "SkillVista Certified: Python",
            issuer: "SkillVista AI Assessment Board",
            credential_url: "",
            file_name: "SkillVista_Python_Certificate.pdf",
            stored_file: "abc_SkillVista_Python_Certificate.pdf",
            certificate_id: "SV-1234ABCD",
            score_percent: 95,
            issued_at: "2026-12-18T12:00:00Z",
          },
          {
            title: "Cyber Security Foundation",
            issuer: "Cyber Academy",
            credential_url: "",
            file_name: "cyber1.pdf",
            stored_file: "xyz_cyber1.pdf",
          },
        ],
      },
    }),
    updateProfile: vi.fn(),
    uploadCertification: vi.fn(),
    getCertificationFile: vi.fn(),
  },
  assessmentApi: {
    list: vi.fn().mockResolvedValue({
      data: [
        {
          id: "assess-py",
          skill_name: "Python",
          title: "Python Core & Async Programming Assessment",
          module_1_passed: true,
          module_2_passed: true,
          module_2_question_count: 10,
          module_1_best_score: 90,
          module_2_best_score: 100,
          certificate_earned: true,
        },
      ],
    }),
    downloadCertificate: vi.fn(),
  },
  roadmapApi: {
    listResources: vi.fn().mockResolvedValue({ data: [] }),
  },
  certificateApi: {
    listMine: vi.fn().mockResolvedValue({ data: [] }),
  },
}));

describe("CertificationsModule", () => {
  it("displays verified assessment certificates, uploaded certificates, and catalog tabs", async () => {
    render(
      <MemoryRouter>
        <CertificationsModule />
      </MemoryRouter>
    );

    await waitFor(() => {
      expect(screen.getByText(/Certifications Vault/i)).toBeInTheDocument();
      expect(screen.getByText("SkillVista Certified: Python")).toBeInTheDocument();
      expect(screen.getByText("Cyber Security Foundation")).toBeInTheDocument();
      expect(screen.getByText(/SV-1234ABCD/i)).toBeInTheDocument();
    });

    fireEvent.click(screen.getByRole("button", { name: /SkillVista Assessment Certs/i }));
    expect(screen.getByText("Python Core & Async Programming Assessment")).toBeInTheDocument();
    expect(screen.getByText("Certified")).toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: /Industry Catalog/i }));
    expect(screen.getByText("AWS Certified Cloud Practitioner")).toBeInTheDocument();
  });
});
