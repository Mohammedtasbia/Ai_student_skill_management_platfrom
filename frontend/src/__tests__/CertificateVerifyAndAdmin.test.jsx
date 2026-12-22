import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { describe, expect, it, vi } from "vitest";
import { CertificateManagement } from "../pages/admin/CertificateManagement";
import { CertificateVerifyPage } from "../pages/public/CertificateVerifyPage";

const { verifyPublicMock, getPublicKeyMock, listCertsMock, revokeCertMock, getAuditMock } =
  vi.hoisted(() => ({
    verifyPublicMock: vi.fn(),
    getPublicKeyMock: vi.fn(),
    listCertsMock: vi.fn(),
    revokeCertMock: vi.fn(),
    getAuditMock: vi.fn(),
  }));

vi.mock("../api/endpoints", () => ({
  certificateApi: {
    verifyPublic: verifyPublicMock,
    verifyPdfPublic: vi.fn(),
    getPublicKey: getPublicKeyMock,
    downloadById: vi.fn(),
  },
  adminApi: {
    listCertificates: listCertsMock,
    revokeCertificate: revokeCertMock,
    getCertificateAudit: getAuditMock,
  },
}));

describe("Public CertificateVerifyPage & Admin CertificateManagement", () => {
  it("renders valid QR verification details with official issuing authority", async () => {
    getPublicKeyMock.mockResolvedValue({
      data: {
        algorithm: "Ed25519",
        key_id: "SV-KEY-TEST123",
        issuing_authority: "SKILLVISTA AI – ASSESSMENT BOARD",
        public_key_pem: "-----BEGIN PUBLIC KEY-----\nTEST\n-----END PUBLIC KEY-----",
      },
    });
    verifyPublicMock.mockResolvedValueOnce({
      data: {
        found: true,
        status: "valid",
        certificate_id: "SV-69227F0B",
        student_name: "Koyyada Abhinav",
        student_email: "abhinav@example.com",
        assessment_title: "Python Core Assessment",
        skill_name: "Python",
        passed_modules: "Modules 1 & 2 Passed",
        verified_score: 96.5,
        issued_at: "2026-12-19T12:00:00Z",
        issuing_authority: "SKILLVISTA AI – ASSESSMENT BOARD",
        content_hash: "abcdef1234567890",
        document_hash: "1234567890abcdef",
        digital_signature_preview: "sigpreview123",
        key_id: "SV-KEY-TEST123",
        signature_valid: true,
        document_hash_valid: true,
        tampered: false,
        message: "Verified authentic credential issued by SKILLVISTA AI – ASSESSMENT BOARD.",
      },
    });

    render(
      <MemoryRouter initialEntries={["/verify/SV-69227F0B"]}>
        <Routes>
          <Route path="/verify/:certificateId" element={<CertificateVerifyPage />} />
        </Routes>
      </MemoryRouter>
    );

    await waitFor(() => {
      expect(screen.getByText("Authentic Verified Credential")).toBeInTheDocument();
      expect(screen.getByText("VALID")).toBeInTheDocument();
      expect(screen.getByText("Koyyada Abhinav")).toBeInTheDocument();
      expect(screen.getByText("Python Core Assessment")).toBeInTheDocument();
      expect(screen.getByText(/96\.5% Verified Score/i)).toBeInTheDocument();
      expect(screen.getAllByText(/SKILLVISTA AI – ASSESSMENT BOARD/i).length).toBeGreaterThanOrEqual(2);
      expect(screen.getByText("Ed25519 Signature Valid")).toBeInTheDocument();
    });
  });

  it("allows admin to inspect audit history and revoke a certificate", async () => {
    listCertsMock.mockResolvedValue({
      data: [
        {
          id: "uuid-1",
          certificate_id: "SV-9999AAAA",
          student_name: "Test Student",
          student_email: "test@example.com",
          assessment_title: "DBMS Exam",
          skill_name: "SQL",
          passed_modules: "Modules 1 & 2 Passed",
          verified_score: 88,
          issuing_authority: "SKILLVISTA AI – ASSESSMENT BOARD",
          issued_at: "2026-12-19T12:00:00Z",
          status: "valid",
          content_hash: "a".repeat(64),
          document_hash: "b".repeat(64),
          digital_signature_preview: "sig",
          key_id: "SV-KEY-TEST",
          verification_url: "http://localhost:5173/verify/SV-9999AAAA",
          file_name: "cert.pdf",
        },
      ],
    });
    revokeCertMock.mockResolvedValue({ data: { status: "revoked" } });
    getAuditMock.mockResolvedValue({
      data: [
        {
          id: "log-1",
          certificate_id: "SV-9999AAAA",
          event_type: "issued",
          actor_role: "student",
          created_at: "2026-12-19T12:00:00Z",
          details: {},
        },
      ],
    });

    render(
      <MemoryRouter>
        <CertificateManagement />
      </MemoryRouter>
    );

    await waitFor(() => {
      expect(screen.getByText("SV-9999AAAA")).toBeInTheDocument();
      expect(screen.getByText("Test Student")).toBeInTheDocument();
    });

    fireEvent.click(screen.getByRole("button", { name: /Audit/i }));
    await waitFor(() => {
      expect(screen.getByText(/Audit History for/i)).toBeInTheDocument();
    });

    fireEvent.click(screen.getByRole("button", { name: /Revoke/i }));
    fireEvent.change(screen.getByPlaceholderText(/Reason for revocation/i), {
      target: { value: "Proctoring audit failed" },
    });
    fireEvent.click(screen.getByRole("button", { name: /Confirm Revoke/i }));

    await waitFor(() => {
      expect(revokeCertMock).toHaveBeenCalledWith("SV-9999AAAA", "Proctoring audit failed");
    });
  });
});
