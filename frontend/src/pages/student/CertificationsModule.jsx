import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  ArrowRight,
  Award,
  CheckCircle2,
  Download,
  ExternalLink,
  FileText,
  Lock,
  Plus,
  Search,
  ShieldCheck,
  Trash2,
  Upload,
} from "lucide-react";
import { assessmentApi, certificateApi, roadmapApi, studentApi } from "../../api/endpoints";
import { DemoDataBanner, GlassCard, MetricCard, StatusBadge } from "../../components/common/UIPrimitives";
import { extractApiError } from "../../utils/errorHelpers";

const POPULAR_CERTIFICATIONS = [
  {
    title: "AWS Certified Cloud Practitioner",
    provider: "Amazon Web Services",
    url: "https://aws.amazon.com/certification/certified-cloud-practitioner/",
  },
  {
    title: "DeepLearning.AI Machine Learning Specialization",
    provider: "DeepLearning.AI",
    url: "https://www.deeplearning.ai/courses/machine-learning-specialization/",
  },
  {
    title: "Google Data Analytics Professional Certificate",
    provider: "Google / Coursera",
    url: "https://www.coursera.org/professional-certificates/google-data-analytics",
  },
  {
    title: "Microsoft Azure AI Fundamentals (AI-900)",
    provider: "Microsoft Learn",
    url: "https://learn.microsoft.com/en-us/credentials/certifications/azure-ai-fundamentals/",
  },
  {
    title: "TensorFlow Developer Certificate",
    provider: "Google / DeepLearning.AI",
    url: "https://www.tensorflow.org/certificate",
  },
  {
    title: "Docker Certified Associate",
    provider: "Mirantis / Docker",
    url: "https://docs.docker.com/get-started/",
  },
];

const TABS = [
  { id: "vault", label: "My Certification Vault" },
  { id: "assessments", label: "SkillVista Assessment Certs" },
  { id: "add", label: "Upload / Add Certificate" },
  { id: "catalog", label: "Industry Catalog" },
];

export function CertificationsModule() {
  const [profile, setProfile] = useState(null);
  const [assessments, setAssessments] = useState([]);
  const [issuedMap, setIssuedMap] = useState({});
  const [catalog, setCatalog] = useState(POPULAR_CERTIFICATIONS);
  const [activeTab, setActiveTab] = useState("vault");
  const [search, setSearch] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [message, setMessage] = useState("");

  const [uploadForm, setUploadForm] = useState({
    title: "",
    issuer: "",
    credential_url: "",
    file: null,
  });
  const [uploading, setUploading] = useState(false);

  const [manualForm, setManualForm] = useState({
    title: "",
    issuer: "",
    credential_url: "",
  });

  const loadAll = async () => {
    try {
      const [pRes, aRes, cRes, mRes] = await Promise.all([
        studentApi.getProfile(),
        assessmentApi.list(),
        roadmapApi.listResources("certification").catch(() => ({ data: [] })),
        certificateApi?.listMine ? certificateApi.listMine().catch(() => ({ data: [] })) : Promise.resolve({ data: [] }),
      ]);
      setProfile(pRes.data);
      setAssessments(aRes.data || []);
      const nextIssued = {};
      (mRes?.data || []).forEach((item) => {
        if (item.certificate_id) nextIssued[item.certificate_id] = item;
      });
      setIssuedMap(nextIssued);

      const merged = (cRes.data || []).map((c) => ({
        title: c.title,
        provider: c.provider,
        url: c.url,
      }));
      POPULAR_CERTIFICATIONS.forEach((pop) => {
        if (!merged.some((m) => m.title.toLowerCase() === pop.title.toLowerCase())) {
          merged.push(pop);
        }
      });
      setCatalog(merged);
    } catch (err) {
      setError(extractApiError(err, "Unable to load certifications."));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadAll();
  }, []);

  const certs = profile?.certifications || [];
  const verifiedAssessCerts = certs.filter((c) => Boolean(c.certificate_id));
  const uploadedFileCerts = certs.filter((c) => Boolean(c.stored_file) && !c.certificate_id);
  const earnedAssessmentTracks = assessments.filter((a) => a.certificate_earned);

  const openStoredCertificate = async (cert, download = false) => {
    setError("");
    try {
      if (cert.stored_file) {
        const res = await studentApi.getCertificationFile(cert.stored_file);
        const url = window.URL.createObjectURL(res.data);
        if (download) {
          const link = document.createElement("a");
          link.href = url;
          link.setAttribute("download", cert.file_name || `${cert.title}.pdf`);
          document.body.appendChild(link);
          link.click();
          link.remove();
        } else {
          window.open(url, "_blank", "noopener,noreferrer");
        }
        return;
      }
      const fallbackUrl =
        cert.credential_url ||
        catalog.find((c) => c.title.toLowerCase() === cert.title.toLowerCase())?.url;
      if (fallbackUrl) {
        window.open(fallbackUrl, "_blank", "noopener,noreferrer");
      }
    } catch (err) {
      setError(extractApiError(err, "Unable to open certificate file."));
    }
  };

  const openAssessmentCertificate = async (assessment, download = false) => {
    setError("");
    try {
      const res = await assessmentApi.downloadCertificate(assessment.id);
      const blob = new Blob([res.data], { type: "application/pdf" });
      const url = window.URL.createObjectURL(blob);
      const fileName = `SkillVista_${assessment.skill_name.replace(/[^A-Za-z0-9._-]/g, "_")}_Certificate.pdf`;
      if (download) {
        const link = document.createElement("a");
        link.href = url;
        link.setAttribute("download", fileName);
        document.body.appendChild(link);
        link.click();
        link.remove();
      } else {
        window.open(url, "_blank", "noopener,noreferrer");
      }
      await loadAll();
    } catch (err) {
      setError(extractApiError(err, "Unable to open assessment certificate."));
    }
  };

  const handleRemoveCertification = async (idx) => {
    setError("");
    setMessage("");
    const next = certs.filter((_, i) => i !== idx);
    try {
      const res = await studentApi.updateProfile({ certifications: next });
      setProfile(res.data);
      setMessage("Certification removed from vault.");
    } catch (err) {
      setError(extractApiError(err, "Unable to remove certification."));
    }
  };

  const handleAddExternalCert = async (title, issuer = "", credentialUrl = "") => {
    const cleanTitle = title.trim();
    if (!cleanTitle) return;
    if (certs.some((c) => c.title.toLowerCase() === cleanTitle.toLowerCase())) {
      setMessage("This certification is already in your vault.");
      return;
    }
    setError("");
    setMessage("");
    const next = [
      ...certs,
      {
        title: cleanTitle,
        issuer: issuer.trim(),
        credential_url: credentialUrl.trim(),
        file_name: "",
        stored_file: "",
      },
    ];
    try {
      const res = await studentApi.updateProfile({ certifications: next });
      setProfile(res.data);
      setManualForm({ title: "", issuer: "", credential_url: "" });
      setMessage("Certification added to your vault.");
      setActiveTab("vault");
    } catch (err) {
      setError(extractApiError(err, "Unable to add certification."));
    }
  };

  const handleUploadCertificate = async (e) => {
    e.preventDefault();
    if (!uploadForm.file) {
      setError("Please select a PDF, PNG, JPG, or WEBP certificate file.");
      return;
    }
    setError("");
    setMessage("");
    setUploading(true);
    try {
      const fd = new FormData();
      fd.append("file", uploadForm.file);
      fd.append("title", uploadForm.title || uploadForm.file.name);
      fd.append("issuer", uploadForm.issuer || "");
      fd.append("credential_url", uploadForm.credential_url || "");
      const res = await studentApi.uploadCertification(fd);
      setProfile(res.data);
      setUploadForm({ title: "", issuer: "", credential_url: "", file: null });
      setMessage("Certificate file uploaded and saved to vault.");
      setActiveTab("vault");
    } catch (err) {
      setError(extractApiError(err, "Could not upload certificate file."));
    } finally {
      setUploading(false);
    }
  };

  if (loading) return <div className="text-sm text-slate-400">Loading Certifications Vault...</div>;

  const q = search.trim().toLowerCase();
  const filteredVault = certs.filter(
    (c) =>
      !q ||
      c.title.toLowerCase().includes(q) ||
      (c.issuer || "").toLowerCase().includes(q) ||
      (c.certificate_id || "").toLowerCase().includes(q)
  );
  const filteredCatalog = catalog.filter(
    (c) =>
      !q ||
      c.title.toLowerCase().includes(q) ||
      (c.provider || "").toLowerCase().includes(q)
  );

  return (
    <div className="space-y-6">
      <DemoDataBanner isDemo={profile?.is_demo} />

      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h2 className="text-xl font-bold text-white flex items-center gap-2">
            <Award className="w-5 h-5 text-purple-300" />
            Certifications Vault
          </h2>
          <p className="text-sm text-slate-400">
            Keep all your earned SkillVista PDF certificates, uploaded credentials, and industry certifications in one place.
          </p>
        </div>
        <div className="flex items-center gap-2">
          {message && <StatusBadge label={message} variant="success" />}
          <button
            type="button"
            onClick={() => setActiveTab("add")}
            className="btn-primary text-xs py-2 px-3.5"
          >
            <Upload className="w-3.5 h-3.5" /> Add / Upload Certificate
          </button>
        </div>
      </div>

      {error && (
        <div className="p-3 rounded-xl bg-rose-500/10 border border-rose-400/30 text-rose-200 text-xs">
          {error}
        </div>
      )}

      {/* KPI Cards */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        <MetricCard title="Total in Vault" value={certs.length} icon={Award} accent="purple" />
        <MetricCard
          title="SkillVista Verified"
          value={Math.max(verifiedAssessCerts.length, earnedAssessmentTracks.length)}
          icon={ShieldCheck}
          accent="emerald"
        />
        <MetricCard title="Uploaded Files" value={uploadedFileCerts.length} icon={FileText} accent="blue" />
        <MetricCard title="Industry Catalog" value={catalog.length} icon={ExternalLink} accent="cyan" />
      </div>

      {/* Tabs + Search */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-3 p-1.5 rounded-2xl bg-navy-900/90 border border-slate-800/90">
        <div className="flex flex-wrap items-center gap-1.5">
          {TABS.map((tab) => (
            <button
              key={tab.id}
              type="button"
              onClick={() => setActiveTab(tab.id)}
              className={`px-3.5 py-2 rounded-xl text-xs font-semibold transition-all ${
                activeTab === tab.id
                  ? "bg-gradient-to-r from-purple-500 to-electric-500 text-white shadow-glow"
                  : "text-slate-300 hover:text-white hover:bg-slate-800/60"
              }`}
            >
              {tab.label}
            </button>
          ))}
        </div>
        <div className="relative w-full md:w-64">
          <Search className="w-3.5 h-3.5 text-slate-400 absolute left-3 top-1/2 -translate-y-1/2" />
          <input
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Filter certifications..."
            className="w-full pl-8 pr-3 py-1.5 rounded-xl bg-navy-950/90 border border-slate-700/60 text-xs text-slate-200 placeholder-slate-400 focus:outline-none focus:border-purple-400"
          />
        </div>
      </div>

      {/* TAB 1: My Certification Vault */}
      {activeTab === "vault" && (
        <GlassCard theme="purple" className="space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <h3 className="text-base font-semibold text-white">
              Saved Certifications ({filteredVault.length})
            </h3>
            <Link to="/assessments" className="text-xs text-cyan-300 hover:underline flex items-center gap-1">
              Earn more via Skill Assessments <ArrowRight className="w-3.5 h-3.5" />
            </Link>
          </div>

          {filteredVault.length === 0 ? (
            <div className="py-10 text-center space-y-3">
              <Award className="w-10 h-10 text-purple-300 mx-auto opacity-80" />
              <p className="text-sm text-slate-300">
                No certifications stored yet. Upload a certificate file or complete both modules of a Skill Assessment to earn a verified PDF credential.
              </p>
              <div className="flex flex-wrap justify-center gap-2">
                <button
                  type="button"
                  onClick={() => setActiveTab("add")}
                  className="btn-primary text-xs"
                >
                  Upload Certificate
                </button>
                <Link to="/assessments" className="btn-secondary text-xs">
                  Go to Skill Assessments
                </Link>
              </div>
            </div>
          ) : (
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              {filteredVault.map((cert) => {
                const origIdx = certs.indexOf(cert);
                const isVerified = Boolean(cert.certificate_id);
                const issuedRecord = cert.certificate_id ? issuedMap[cert.certificate_id] : null;
                const certStatus = issuedRecord?.status || cert.status || "valid";
                const isRevoked = certStatus === "revoked";
                const displayIssuer = isVerified
                  ? issuedRecord?.issuing_authority || "SKILLVISTA AI \u2013 ASSESSMENT BOARD"
                  : cert.issuer;
                const digestPreview = issuedRecord?.content_hash || cert.content_hash;
                const catalogMatch = catalog.find(
                  (c) => c.title.toLowerCase() === cert.title.toLowerCase()
                );
                const canOpen = Boolean(cert.stored_file || cert.credential_url || catalogMatch?.url);
                return (
                  <div
                    key={`${cert.title}-${origIdx}`}
                    className={`p-4 rounded-xl border flex flex-col justify-between gap-3 ${
                      isRevoked
                        ? "bg-rose-500/10 border-rose-500/40"
                        : isVerified
                          ? "bg-gradient-to-br from-emerald-500/10 via-navy-900/90 to-cyan-500/10 border-emerald-400/35"
                          : "bg-navy-900/80 border-slate-800"
                    }`}
                  >
                    <div className="space-y-2">
                      <div className="flex items-start justify-between gap-2">
                        <div className="flex flex-wrap items-center gap-1.5">
                          <StatusBadge
                            label={
                              isRevoked
                                ? "Revoked"
                                : isVerified
                                  ? "SkillVista Verified"
                                  : cert.stored_file
                                    ? "Uploaded File"
                                    : "External Credential"
                            }
                            variant={
                              isRevoked
                                ? "danger"
                                : isVerified
                                  ? "success"
                                  : cert.stored_file
                                    ? "info"
                                    : "neutral"
                            }
                          />
                          {cert.score_percent !== null && cert.score_percent !== undefined && (
                            <StatusBadge label={`${cert.score_percent}% Score`} variant="info" />
                          )}
                        </div>
                        {!isVerified && (
                          <button
                            type="button"
                            onClick={() => handleRemoveCertification(origIdx)}
                            className="text-rose-400 hover:text-rose-300 p-1"
                            aria-label={`Remove ${cert.title}`}
                          >
                            <Trash2 className="w-4 h-4" />
                          </button>
                        )}
                      </div>

                      <div>
                        <h4 className="text-sm font-bold text-white">{cert.title}</h4>
                        {displayIssuer && (
                          <p className="text-xs text-amber-200/90 font-medium mt-0.5">
                            {displayIssuer}
                          </p>
                        )}
                        {cert.certificate_id && (
                          <p className="text-[11px] font-mono text-emerald-300 mt-1">
                            ID: {cert.certificate_id}
                            {cert.issued_at ? ` • Issued ${new Date(cert.issued_at).toLocaleDateString()}` : ""}
                          </p>
                        )}
                        {digestPreview && (
                          <p className="text-[10px] font-mono text-slate-400 mt-0.5 truncate">
                            Signed Digest: {digestPreview.slice(0, 24)}...
                          </p>
                        )}
                        {cert.file_name && (
                          <p className="text-[11px] text-slate-400 mt-0.5 truncate">File: {cert.file_name}</p>
                        )}
                      </div>
                    </div>

                    <div className="flex flex-wrap items-center gap-2 pt-2 border-t border-slate-800/80">
                      {!isRevoked && canOpen && (
                        <button
                          type="button"
                          onClick={() => openStoredCertificate(cert, false)}
                          className="btn-secondary text-xs py-1.5 px-3"
                        >
                          Open <ExternalLink className="w-3.5 h-3.5" />
                        </button>
                      )}
                      {!isRevoked && cert.stored_file && (
                        <button
                          type="button"
                          onClick={() => openStoredCertificate(cert, true)}
                          className="btn-primary text-xs py-1.5 px-3"
                        >
                          <Download className="w-3.5 h-3.5" /> Download
                        </button>
                      )}
                      {cert.certificate_id && (
                        <Link
                          to={`/verify/${encodeURIComponent(cert.certificate_id)}`}
                          className="btn-secondary text-xs py-1.5 px-3"
                        >
                          <ShieldCheck className="w-3.5 h-3.5" /> Verify Credential
                        </Link>
                      )}
                    </div>
                  </div>
                );
              })}
            </div>
          )}
        </GlassCard>
      )}

      {/* TAB 2: SkillVista Assessment Certificates */}
      {activeTab === "assessments" && (
        <GlassCard className="space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div>
              <h3 className="text-base font-semibold text-white">SkillVista Assessment Certificates</h3>
              <p className="text-xs text-slate-400">
                Complete Module 1 and Module 2 (60%+) in any assessment to unlock and store its official PDF certificate.
              </p>
            </div>
            <Link to="/assessments" className="btn-secondary text-xs py-1.5 px-3">
              Open Skill Assessments <ArrowRight className="w-3.5 h-3.5" />
            </Link>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
            {assessments.map((a) => (
              <div
                key={a.id}
                className={`p-4 rounded-xl border flex flex-col justify-between gap-3 ${
                  a.certificate_earned
                    ? "bg-emerald-500/10 border-emerald-400/35"
                    : "bg-navy-900/75 border-slate-800"
                }`}
              >
                <div className="space-y-1.5">
                  <div className="flex items-center justify-between gap-2">
                    <StatusBadge label={a.skill_name} variant="info" />
                    {a.certificate_earned ? (
                      <span className="inline-flex items-center gap-1 text-xs font-semibold text-emerald-300">
                        <CheckCircle2 className="w-3.5 h-3.5" /> Certified
                      </span>
                    ) : (
                      <span className="inline-flex items-center gap-1 text-xs text-slate-400">
                        <Lock className="w-3.5 h-3.5" /> In Progress
                      </span>
                    )}
                  </div>
                  <h4 className="text-sm font-semibold text-white">{a.title}</h4>
                  <p className="text-[11px] text-slate-400">
                    Module 1: {a.module_1_passed ? `Passed (${a.module_1_best_score}%)` : "Not Passed"}
                    {a.module_2_question_count > 0
                      ? ` • Module 2: ${a.module_2_passed ? `Passed (${a.module_2_best_score}%)` : a.module_2_unlocked ? "Unlocked" : "Locked"}`
                      : ""}
                  </p>
                </div>

                {a.certificate_earned ? (
                  <div className="flex items-center gap-2 pt-2 border-t border-slate-800/80">
                    <button
                      type="button"
                      onClick={() => openAssessmentCertificate(a, false)}
                      className="btn-secondary text-xs py-1.5 px-3 flex-1 justify-center"
                    >
                      View PDF <ExternalLink className="w-3.5 h-3.5" />
                    </button>
                    <button
                      type="button"
                      onClick={() => openAssessmentCertificate(a, true)}
                      className="btn-primary text-xs py-1.5 px-3 flex-1 justify-center"
                    >
                      <Download className="w-3.5 h-3.5" /> Download
                    </button>
                  </div>
                ) : (
                  <Link to="/assessments" className="btn-secondary text-xs py-1.5 px-3 justify-center">
                    Take Assessment <ArrowRight className="w-3.5 h-3.5" />
                  </Link>
                )}
              </div>
            ))}
          </div>
        </GlassCard>
      )}

      {/* TAB 3: Upload / Add Certificate */}
      {activeTab === "add" && (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
          <GlassCard theme="purple" className="space-y-4">
            <h3 className="text-base font-semibold text-white flex items-center gap-2">
              <Upload className="w-4 h-4 text-purple-300" /> Upload Certificate File
            </h3>
            <p className="text-xs text-slate-400">
              Upload PDF, PNG, JPG, or WEBP certificates (max 5 MB) to keep safely in your vault.
            </p>
            <form onSubmit={handleUploadCertificate} className="space-y-3">
              <input
                required
                value={uploadForm.title}
                onChange={(e) => setUploadForm({ ...uploadForm, title: e.target.value })}
                placeholder="Certificate Title *"
                className="input-field"
              />
              <input
                value={uploadForm.issuer}
                onChange={(e) => setUploadForm({ ...uploadForm, issuer: e.target.value })}
                placeholder="Issuer (e.g., AWS, Coursera, Google)"
                className="input-field"
              />
              <input
                type="url"
                value={uploadForm.credential_url}
                onChange={(e) => setUploadForm({ ...uploadForm, credential_url: e.target.value })}
                placeholder="Credential Verify URL (optional)"
                className="input-field"
              />
              <input
                type="file"
                accept=".pdf,.png,.jpg,.jpeg,.webp"
                onChange={(e) => {
                  const f = e.target.files?.[0] || null;
                  setUploadForm((prev) => ({
                    ...prev,
                    file: f,
                    title: prev.title || (f ? f.name.replace(/\.[^/.]+$/, "") : ""),
                  }));
                }}
                className="text-xs text-slate-300 file:mr-3 file:py-1.5 file:px-3 file:rounded-lg file:border-0 file:text-xs file:font-semibold file:bg-purple-500/25 file:text-purple-100 hover:file:bg-purple-500/40"
              />
              <button type="submit" disabled={uploading} className="btn-primary text-xs">
                <Upload className="w-3.5 h-3.5" />
                {uploading ? "Saving..." : "Upload & Save to Vault"}
              </button>
            </form>
          </GlassCard>

          <GlassCard className="space-y-4">
            <h3 className="text-base font-semibold text-white flex items-center gap-2">
              <Plus className="w-4 h-4 text-cyan-300" /> Add External Credential Link
            </h3>
            <p className="text-xs text-slate-400">
              Record an external badge or certificate by title, issuer, and verification link.
            </p>
            <form
              onSubmit={(e) => {
                e.preventDefault();
                handleAddExternalCert(manualForm.title, manualForm.issuer, manualForm.credential_url);
              }}
              className="space-y-3"
            >
              <input
                required
                value={manualForm.title}
                onChange={(e) => setManualForm({ ...manualForm, title: e.target.value })}
                placeholder="Certification Name *"
                className="input-field"
              />
              <input
                value={manualForm.issuer}
                onChange={(e) => setManualForm({ ...manualForm, issuer: e.target.value })}
                placeholder="Issuing Organization"
                className="input-field"
              />
              <input
                type="url"
                value={manualForm.credential_url}
                onChange={(e) => setManualForm({ ...manualForm, credential_url: e.target.value })}
                placeholder="Verification URL (https://...)"
                className="input-field"
              />
              <button type="submit" className="btn-primary text-xs">
                <Plus className="w-3.5 h-3.5" /> Add to Vault
              </button>
            </form>
          </GlassCard>
        </div>
      )}

      {/* TAB 4: Industry Certification Catalog */}
      {activeTab === "catalog" && (
        <GlassCard className="space-y-4">
          <h3 className="text-base font-semibold text-white">Industry Certification Catalog</h3>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-3.5">
            {filteredCatalog.map((c) => {
              const alreadyAdded = certs.some(
                (item) => item.title.toLowerCase() === c.title.toLowerCase()
              );
              return (
                <div
                  key={c.title}
                  className="p-4 rounded-xl bg-navy-900/80 border border-slate-800 flex items-center justify-between gap-3"
                >
                  <div className="min-w-0">
                    <p className="text-sm font-semibold text-white truncate">{c.title}</p>
                    <p className="text-xs text-slate-400">{c.provider}</p>
                  </div>
                  <div className="flex items-center gap-2 shrink-0">
                    {c.url && (
                      <a
                        href={c.url}
                        target="_blank"
                        rel="noreferrer"
                        className="btn-secondary text-xs py-1.5 px-2.5"
                      >
                        Info <ExternalLink className="w-3 h-3" />
                      </a>
                    )}
                    <button
                      type="button"
                      disabled={alreadyAdded}
                      onClick={() => handleAddExternalCert(c.title, c.provider, c.url)}
                      className={`px-3 py-1.5 rounded-xl text-xs font-medium border transition ${
                        alreadyAdded
                          ? "bg-emerald-500/15 text-emerald-300 border-emerald-500/30 cursor-default"
                          : "bg-purple-500/25 hover:bg-purple-500/40 text-purple-100 border-purple-400/40"
                      }`}
                    >
                      {alreadyAdded ? "In Vault" : "+ Add"}
                    </button>
                  </div>
                </div>
              );
            })}
          </div>
        </GlassCard>
      )}
    </div>
  );
}
