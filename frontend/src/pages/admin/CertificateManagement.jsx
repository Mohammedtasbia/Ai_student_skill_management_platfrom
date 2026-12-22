import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  AlertTriangle,
  Award,
  Ban,
  Download,
  ExternalLink,
  History,
  ShieldCheck,
} from "lucide-react";
import { adminApi, certificateApi } from "../../api/endpoints";
import { GlassCard, StatusBadge } from "../../components/common/UIPrimitives";
import { extractApiError } from "../../utils/errorHelpers";

export function CertificateManagement() {
  const [certs, setCerts] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [toast, setToast] = useState("");
  const [revokingId, setRevokingId] = useState(null);
  const [revokeReason, setRevokeReason] = useState("");
  const [auditTarget, setAuditTarget] = useState(null);
  const [auditLogs, setAuditLogs] = useState([]);

  const load = async () => {
    try {
      const res = await adminApi.listCertificates();
      setCerts(res.data || []);
    } catch (err) {
      setError(extractApiError(err, "Unable to load issued certificates."));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, []);

  const handleRevoke = async (e, certificateId) => {
    e.preventDefault();
    if (!revokeReason.trim()) return;
    setError("");
    setToast("");
    try {
      await adminApi.revokeCertificate(certificateId, revokeReason.trim());
      setRevokingId(null);
      setRevokeReason("");
      setToast(`Certificate ${certificateId} revoked with audit log.`);
      await load();
    } catch (err) {
      setError(extractApiError(err, "Could not revoke certificate."));
    }
  };

  const handleOpenAudit = async (certificateId) => {
    setError("");
    try {
      const res = await adminApi.getCertificateAudit(certificateId);
      setAuditTarget(certificateId);
      setAuditLogs(res.data || []);
    } catch (err) {
      setError(extractApiError(err, "Could not load certificate audit logs."));
    }
  };

  const handleDownloadPdf = async (cert) => {
    setError("");
    try {
      const res = await certificateApi.downloadById(cert.certificate_id);
      const blob = new Blob([res.data], { type: "application/pdf" });
      const url = window.URL.createObjectURL(blob);
      const link = document.createElement("a");
      link.href = url;
      link.setAttribute("download", cert.file_name || `${cert.certificate_id}.pdf`);
      document.body.appendChild(link);
      link.click();
      link.remove();
    } catch (err) {
      setError(extractApiError(err, "Unable to download certificate PDF."));
    }
  };

  if (loading) return <div className="text-sm text-slate-400">Loading issued certificates...</div>;

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div>
          <h2 className="text-xl font-bold text-white flex items-center gap-2">
            <Award className="w-5 h-5 text-amber-300" />
            Issued Certificates &amp; Revocation Audit
          </h2>
          <p className="text-sm text-slate-400">
            Official Authority: <span className="text-cyan-300 font-semibold">SKILLVISTA AI – ASSESSMENT BOARD</span> • Inspect cryptographic signatures, verify QR records, and revoke compromised credentials.
          </p>
        </div>
        {toast && <StatusBadge label={toast} variant="success" />}
      </div>

      {error && (
        <div
          role="alert"
          className="p-3 rounded-xl bg-rose-500/15 border border-rose-500/40 text-rose-200 text-xs flex items-center gap-2"
        >
          <AlertTriangle className="w-4 h-4 text-rose-400 shrink-0" />
          <span>{error}</span>
        </div>
      )}

      <GlassCard>
        {certs.length === 0 ? (
          <p className="text-sm text-slate-400 py-6 text-center">
            No SkillVista assessment certificates have been issued yet.
          </p>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="text-xs text-slate-400 border-b border-slate-800">
                <tr>
                  <th className="py-2">Certificate ID</th>
                  <th>Student</th>
                  <th>Assessment &amp; Track</th>
                  <th>Score</th>
                  <th>Issued</th>
                  <th>Status</th>
                  <th className="text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800/60">
                {certs.map((c) => (
                  <tr key={c.id} className="text-slate-200 align-top">
                    <td className="py-3 font-mono text-xs text-cyan-300">
                      <p>{c.certificate_id}</p>
                      <p className="text-[10px] text-slate-500 truncate max-w-[140px]">
                        SHA: {c.content_hash.slice(0, 14)}...
                      </p>
                    </td>
                    <td className="py-3">
                      <p className="font-medium text-white">{c.student_name}</p>
                      <p className="text-xs text-slate-400">{c.student_email}</p>
                    </td>
                    <td className="py-3">
                      <p className="text-xs font-medium text-slate-100">{c.assessment_title}</p>
                      <p className="text-[11px] text-cyan-300">
                        {c.skill_name} • {c.passed_modules}
                      </p>
                    </td>
                    <td className="py-3 font-semibold text-emerald-300">{c.verified_score}%</td>
                    <td className="py-3 text-xs">
                      {new Date(c.issued_at).toLocaleDateString()}
                    </td>
                    <td className="py-3">
                      <StatusBadge
                        label={c.status === "revoked" ? "Revoked" : "Valid"}
                        variant={c.status === "revoked" ? "danger" : "success"}
                      />
                      {c.revocation_reason && (
                        <p className="text-[11px] text-rose-300 mt-1 max-w-[180px]">
                          {c.revocation_reason}
                        </p>
                      )}
                    </td>
                    <td className="py-3 text-right">
                      <div className="flex flex-wrap justify-end gap-1.5">
                        <Link
                          to={`/verify/${encodeURIComponent(c.certificate_id)}`}
                          target="_blank"
                          rel="noreferrer"
                          className="btn-secondary text-[11px] py-1 px-2"
                        >
                          <ShieldCheck className="w-3 h-3" /> Verify
                          <ExternalLink className="w-3 h-3" />
                        </Link>
                        {c.status !== "revoked" && (
                          <button
                            type="button"
                            onClick={() => handleDownloadPdf(c)}
                            className="btn-secondary text-[11px] py-1 px-2"
                          >
                            <Download className="w-3 h-3" /> PDF
                          </button>
                        )}
                        <button
                          type="button"
                          onClick={() => handleOpenAudit(c.certificate_id)}
                          className="btn-secondary text-[11px] py-1 px-2"
                        >
                          <History className="w-3 h-3" /> Audit
                        </button>
                        {c.status !== "revoked" && (
                          <button
                            type="button"
                            onClick={() => {
                              setRevokingId(c.certificate_id);
                              setRevokeReason("");
                            }}
                            className="px-2 py-1 rounded-lg text-[11px] bg-rose-500/15 border border-rose-500/35 text-rose-200 hover:bg-rose-500/25 inline-flex items-center gap-1"
                          >
                            <Ban className="w-3 h-3" /> Revoke
                          </button>
                        )}
                      </div>
                      {revokingId === c.certificate_id && (
                        <form
                          onSubmit={(e) => handleRevoke(e, c.certificate_id)}
                          className="mt-2 p-2.5 rounded-xl bg-navy-900 border border-rose-500/35 text-left space-y-2"
                        >
                          <input
                            required
                            minLength={3}
                            value={revokeReason}
                            onChange={(e) => setRevokeReason(e.target.value)}
                            placeholder="Reason for revocation *"
                            className="input-field text-xs py-1"
                          />
                          <div className="flex gap-1.5">
                            <button
                              type="submit"
                              className="px-2.5 py-1 rounded-lg text-[11px] bg-rose-600 hover:bg-rose-500 text-white font-semibold"
                            >
                              Confirm Revoke
                            </button>
                            <button
                              type="button"
                              onClick={() => setRevokingId(null)}
                              className="btn-secondary text-[11px] py-1 px-2"
                            >
                              Cancel
                            </button>
                          </div>
                        </form>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </GlassCard>

      {auditTarget && (
        <GlassCard theme="blue" className="space-y-3">
          <div className="flex items-center justify-between">
            <h3 className="text-sm font-semibold text-white flex items-center gap-2">
              <History className="w-4 h-4 text-cyan-300" />
              Audit History for <span className="font-mono text-cyan-300">{auditTarget}</span>
            </h3>
            <button
              type="button"
              onClick={() => setAuditTarget(null)}
              className="btn-secondary text-xs py-1 px-2.5"
            >
              Close
            </button>
          </div>
          <div className="space-y-2 max-h-64 overflow-y-auto">
            {auditLogs.map((log) => (
              <div
                key={log.id}
                className="p-2.5 rounded-xl bg-navy-900/75 border border-slate-800 flex items-center justify-between gap-2 text-xs"
              >
                <div>
                  <span className="font-semibold text-cyan-200 uppercase">
                    {log.event_type.replaceAll("_", " ")}
                  </span>
                  {log.actor_role && (
                    <span className="text-slate-400 ml-2">({log.actor_role})</span>
                  )}
                  {log.details?.reason && (
                    <p className="text-rose-300 mt-0.5">Reason: {log.details.reason}</p>
                  )}
                </div>
                <span className="text-[11px] text-slate-400 shrink-0">
                  {new Date(log.created_at).toLocaleString()}
                </span>
              </div>
            ))}
          </div>
        </GlassCard>
      )}
    </div>
  );
}
