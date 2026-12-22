import { useEffect, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import {
  AlertTriangle,
  Award,
  Ban,
  CheckCircle2,
  FileCheck2,
  GraduationCap,
  KeyRound,
  QrCode,
  Search,
  ShieldAlert,
  ShieldCheck,
  Upload,
} from "lucide-react";
import { certificateApi } from "../../api/endpoints";
import { AIBackground } from "../../components/common/AIBackground";
import { GlassCard, StatusBadge } from "../../components/common/UIPrimitives";
import { extractApiError } from "../../utils/errorHelpers";

export function CertificateVerifyPage() {
  const { certificateId: routeCertId } = useParams();
  const navigate = useNavigate();

  const [lookupId, setLookupId] = useState(routeCertId || "");
  const [result, setResult] = useState(null);
  const [publicKeyInfo, setPublicKeyInfo] = useState(null);
  const [loading, setLoading] = useState(Boolean(routeCertId));
  const [error, setError] = useState("");
  const [pdfFile, setPdfFile] = useState(null);
  const [verifyingPdf, setVerifyingPdf] = useState(false);

  const runVerification = async (idToCheck) => {
    const clean = (idToCheck || "").trim().toUpperCase();
    if (!clean) {
      setError("Please enter a Certificate ID (e.g., SV-69227F0B).");
      return;
    }
    setLoading(true);
    setError("");
    try {
      const res = await certificateApi.verifyPublic(clean);
      setResult(res.data);
    } catch (err) {
      setError(extractApiError(err, "Unable to verify certificate."));
      setResult(null);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    certificateApi
      .getPublicKey()
      .then((res) => setPublicKeyInfo(res.data))
      .catch(() => {});
  }, []);

  useEffect(() => {
    if (routeCertId) {
      setLookupId(routeCertId.toUpperCase());
      runVerification(routeCertId);
    }
  }, [routeCertId]);

  const handleLookupSubmit = (e) => {
    e.preventDefault();
    const clean = lookupId.trim().toUpperCase();
    if (!clean) return;
    if (clean !== (routeCertId || "").toUpperCase()) {
      navigate(`/verify/${encodeURIComponent(clean)}`);
    } else {
      runVerification(clean);
    }
  };

  const handleVerifyPdf = async (e) => {
    e.preventDefault();
    const clean = (lookupId || result?.certificate_id || "").trim().toUpperCase();
    if (!clean) {
      setError("Enter the Certificate ID to compare against the uploaded PDF.");
      return;
    }
    if (!pdfFile) {
      setError("Select a PDF file to verify its cryptographic SHA-256 document hash.");
      return;
    }
    setVerifyingPdf(true);
    setError("");
    try {
      const fd = new FormData();
      fd.append("certificate_id", clean);
      fd.append("file", pdfFile);
      const res = await certificateApi.verifyPdfPublic(fd);
      setResult(res.data);
    } catch (err) {
      setError(extractApiError(err, "Unable to verify PDF integrity."));
    } finally {
      setVerifyingPdf(false);
    }
  };

  const statusConfig = {
    valid: {
      label: "VALID",
      title: "Authentic Verified Credential",
      variant: "success",
      border: "border-emerald-400/45 bg-gradient-to-br from-emerald-500/15 via-navy-900/90 to-cyan-500/10",
      Icon: ShieldCheck,
      iconColor: "text-emerald-300",
    },
    revoked: {
      label: "REVOKED",
      title: "Certificate Revoked by Assessment Board",
      variant: "warning",
      border: "border-amber-400/45 bg-gradient-to-br from-amber-500/15 via-navy-900/90 to-rose-500/10",
      Icon: Ban,
      iconColor: "text-amber-300",
    },
    invalid: {
      label: "INVALID",
      title: "Invalid or Tampered Credential",
      variant: "danger",
      border: "border-rose-400/45 bg-gradient-to-br from-rose-500/15 via-navy-900/90 to-navy-950/90",
      Icon: ShieldAlert,
      iconColor: "text-rose-300",
    },
  };

  const cfg = result ? statusConfig[result.status] || statusConfig.invalid : null;

  return (
    <div className="relative min-h-screen bg-navy-950 text-slate-100 overflow-x-hidden">
      <AIBackground />

      <div className="relative z-10 max-w-4xl mx-auto px-4 py-8 space-y-6">
        {/* Header Bar */}
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 pb-4 border-b border-indigo-500/20">
          <div className="flex items-center gap-3">
            <div className="w-11 h-11 rounded-xl bg-gradient-to-br from-electric-500 via-purple-500 to-cyan-400 flex items-center justify-center shadow-glow">
              <GraduationCap className="w-6 h-6 text-white" />
            </div>
            <div>
              <h1 className="text-lg font-bold text-white tracking-tight">
                SkillVista AI Credential Verification
              </h1>
              <p className="text-xs text-cyan-300 font-semibold tracking-wide">
                SKILLVISTA AI – ASSESSMENT BOARD
              </p>
            </div>
          </div>
          <div className="flex items-center gap-2">
            <Link to="/certifications" className="btn-secondary text-xs py-2 px-3">
              Student Vault
            </Link>
            <Link to="/login" className="btn-primary text-xs py-2 px-3.5">
              Portal Sign In
            </Link>
          </div>
        </div>

        {/* Lookup Bar */}
        <GlassCard theme="blue" className="space-y-4">
          <div className="flex items-center gap-2">
            <QrCode className="w-4 h-4 text-cyan-300" />
            <h2 className="text-sm font-semibold text-white">
              Verify Certificate Authenticity &amp; Digital Signature
            </h2>
          </div>

          <form onSubmit={handleLookupSubmit} className="flex flex-col sm:flex-row gap-2.5">
            <div className="relative flex-1">
              <Search className="w-4 h-4 text-slate-400 absolute left-3 top-1/2 -translate-y-1/2" />
              <input
                value={lookupId}
                onChange={(e) => setLookupId(e.target.value.toUpperCase())}
                placeholder="Enter Certificate ID (e.g. SV-69227F0B)"
                className="input-field pl-9 uppercase font-mono text-sm"
              />
            </div>
            <button type="submit" disabled={loading} className="btn-primary text-xs px-5">
              {loading ? "Verifying..." : "Verify Certificate"}
            </button>
          </form>

          {error && (
            <div className="p-3 rounded-xl bg-rose-500/15 border border-rose-500/35 text-rose-200 text-xs flex items-center gap-2">
              <AlertTriangle className="w-4 h-4 text-rose-400 shrink-0" />
              <span>{error}</span>
            </div>
          )}
        </GlassCard>

        {/* Verification Result */}
        {loading && (
          <GlassCard className="py-10 text-center text-sm text-slate-300">
            Validating cryptographic Ed25519 signature and assessment record...
          </GlassCard>
        )}

        {!loading && result && cfg && (
          <GlassCard className={`border ${cfg.border} space-y-5`}>
            <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 pb-4 border-b border-slate-800/80">
              <div className="flex items-start gap-3">
                <div className="w-11 h-11 rounded-xl bg-navy-950/80 border border-slate-700/70 flex items-center justify-center shrink-0">
                  <cfg.Icon className={`w-6 h-6 ${cfg.iconColor}`} />
                </div>
                <div>
                  <div className="flex flex-wrap items-center gap-2">
                    <h3 className="text-base font-bold text-white">{cfg.title}</h3>
                    <StatusBadge label={cfg.label} variant={cfg.variant} />
                  </div>
                  <p className="text-xs text-slate-300 mt-1">{result.message}</p>
                </div>
              </div>
              <div className="text-left sm:text-right">
                <p className="text-[11px] uppercase tracking-wider text-slate-400">
                  Certificate ID
                </p>
                <p className="font-mono text-sm font-bold text-cyan-300">
                  {result.certificate_id}
                </p>
              </div>
            </div>

            {result.found ? (
              <>
                <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-3.5">
                  <div className="p-3.5 rounded-xl bg-navy-950/70 border border-slate-800">
                    <p className="text-[11px] text-slate-400">Student Name</p>
                    <p className="text-sm font-semibold text-white mt-0.5">
                      {result.student_name}
                    </p>
                    {result.student_email && (
                      <p className="text-[11px] text-slate-400 mt-0.5 truncate">
                        {result.student_email}
                      </p>
                    )}
                  </div>

                  <div className="p-3.5 rounded-xl bg-navy-950/70 border border-slate-800">
                    <p className="text-[11px] text-slate-400">Assessment Name</p>
                    <p className="text-sm font-semibold text-white mt-0.5">
                      {result.assessment_title}
                    </p>
                    <p className="text-[11px] text-cyan-300 mt-0.5">
                      Track: {result.skill_name}
                    </p>
                  </div>

                  <div className="p-3.5 rounded-xl bg-navy-950/70 border border-slate-800">
                    <p className="text-[11px] text-slate-400">Verified Score &amp; Modules</p>
                    <p className="text-sm font-bold text-emerald-300 mt-0.5">
                      {result.verified_score}% Verified Score
                    </p>
                    <p className="text-[11px] text-slate-300 mt-0.5">{result.passed_modules}</p>
                  </div>

                  <div className="p-3.5 rounded-xl bg-navy-950/70 border border-slate-800">
                    <p className="text-[11px] text-slate-400">Issue Date</p>
                    <p className="text-sm font-semibold text-white mt-0.5">
                      {result.issued_at
                        ? new Date(result.issued_at).toLocaleDateString(undefined, {
                            year: "numeric",
                            month: "short",
                            day: "numeric",
                          })
                        : "—"}
                    </p>
                  </div>

                  <div className="p-3.5 rounded-xl bg-navy-950/70 border border-slate-800 sm:col-span-2">
                    <p className="text-[11px] text-slate-400">Official Issuing Authority</p>
                    <p className="text-sm font-bold text-amber-200 mt-0.5 flex items-center gap-1.5">
                      <Award className="w-4 h-4 text-amber-300 shrink-0" />
                      {result.issuing_authority}
                    </p>
                  </div>
                </div>

                {result.status === "revoked" && (
                  <div className="p-3.5 rounded-xl bg-amber-500/10 border border-amber-400/35 text-xs text-amber-100 space-y-1">
                    <p className="font-semibold text-amber-200">Revocation Audit Notice</p>
                    <p>
                      Revoked On:{" "}
                      {result.revoked_at
                        ? new Date(result.revoked_at).toLocaleString()
                        : "Recorded"}
                    </p>
                    {result.revocation_reason && <p>Reason: {result.revocation_reason}</p>}
                  </div>
                )}

                {/* Cryptographic Verification Details */}
                <div className="p-4 rounded-xl bg-navy-950/85 border border-slate-800 space-y-2.5">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <p className="text-xs font-semibold text-white flex items-center gap-1.5">
                      <KeyRound className="w-3.5 h-3.5 text-cyan-300" /> Cryptographic Signature &amp; Integrity Check
                    </p>
                    <div className="flex flex-wrap items-center gap-2">
                      <StatusBadge
                        label={
                          result.signature_valid
                            ? "Ed25519 Signature Valid"
                            : "Signature Invalid"
                        }
                        variant={result.signature_valid ? "success" : "danger"}
                      />
                      {result.document_hash_valid !== null &&
                        result.document_hash_valid !== undefined && (
                          <StatusBadge
                            label={
                              result.document_hash_valid
                                ? "PDF Hash Matched"
                                : "PDF Tampered"
                            }
                            variant={result.document_hash_valid ? "success" : "danger"}
                          />
                        )}
                    </div>
                  </div>
                  <div className="grid sm:grid-cols-2 gap-2 text-[11px] font-mono text-slate-300">
                    <p className="truncate">Content SHA-256: {result.content_hash}</p>
                    <p className="truncate">PDF SHA-256: {result.document_hash}</p>
                    <p className="truncate">
                      Ed25519 Sig: {result.digital_signature_preview}...
                    </p>
                    <p className="truncate">Signing Key ID: {result.key_id}</p>
                  </div>
                </div>

                {/* Upload PDF Tamper Verifier */}
                <form
                  onSubmit={handleVerifyPdf}
                  className="p-3.5 rounded-xl bg-navy-900/75 border border-slate-800 flex flex-col sm:flex-row sm:items-center justify-between gap-3"
                >
                  <div className="space-y-1">
                    <p className="text-xs font-semibold text-white flex items-center gap-1.5">
                      <FileCheck2 className="w-3.5 h-3.5 text-purple-300" /> Verify Downloaded PDF File
                    </p>
                    <p className="text-[11px] text-slate-400">
                      Upload a certificate PDF to verify its SHA-256 hash matches the Assessment Board record without tampering.
                    </p>
                  </div>
                  <div className="flex flex-wrap items-center gap-2">
                    <input
                      type="file"
                      accept=".pdf"
                      aria-label="Upload certificate PDF for integrity verification"
                      onChange={(e) => setPdfFile(e.target.files?.[0] || null)}
                      className="text-xs text-slate-300 file:mr-2 file:py-1 file:px-2.5 file:rounded-lg file:border-0 file:text-xs file:bg-purple-500/25 file:text-purple-100"
                    />
                    <button
                      type="submit"
                      disabled={verifyingPdf}
                      className="btn-secondary text-xs py-1.5 px-3"
                    >
                      <Upload className="w-3.5 h-3.5" />
                      {verifyingPdf ? "Checking..." : "Check PDF"}
                    </button>
                  </div>
                </form>
              </>
            ) : (
              <div className="p-4 rounded-xl bg-rose-500/10 border border-rose-500/30 text-xs text-rose-200 flex items-center gap-2">
                <CheckCircle2 className="w-4 h-4 text-rose-300 hidden" />
                <AlertTriangle className="w-4 h-4 text-rose-300 shrink-0" />
                <span>
                  No verified credential with ID <strong className="font-mono">{result.certificate_id}</strong> exists in the official{" "}
                  <strong>{result.issuing_authority}</strong> registry.
                </span>
              </div>
            )}
          </GlassCard>
        )}

        {/* Public Key Transparency Footer */}
        {publicKeyInfo && (
          <GlassCard className="text-xs text-slate-400 space-y-1.5">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <span className="font-semibold text-slate-200">
                Authority: {publicKeyInfo.issuing_authority}
              </span>
              <span className="font-mono text-cyan-300">
                {publicKeyInfo.algorithm} • {publicKeyInfo.key_id}
              </span>
            </div>
            <p className="text-[11px] text-slate-400">
              Only the public verification key is published here; private signing keys remain protected on the backend server.
            </p>
          </GlassCard>
        )}
      </div>
    </div>
  );
}
