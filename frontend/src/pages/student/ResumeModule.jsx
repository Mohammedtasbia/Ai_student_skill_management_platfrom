import { useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import {
  AlertCircle,
  ArrowRight,
  Award,
  BookOpen,
  Briefcase,
  CheckCircle2,
  Compass,
  ExternalLink,
  FileSearch,
  FileText,
  FolderGit2,
  GraduationCap,
  Link2,
  Mail,
  Phone,
  RefreshCw,
  Sparkles,
  Trash2,
  Upload,
  User,
} from "lucide-react";
import { roadmapApi, studentApi } from "../../api/endpoints";
import { DemoDataBanner, GlassCard, MetricCard, StatusBadge } from "../../components/common/UIPrimitives";
import { YouTubeStudySection } from "../../components/common/YouTubeStudySection";
import { extractApiError } from "../../utils/errorHelpers";

const STUDIO_TABS = [
  { id: "overview", label: "Overview & Audit", icon: Sparkles },
  { id: "parsed", label: "Extracted Resume", icon: FileText },
  { id: "careers", label: "Careers & Assessments", icon: Briefcase },
  { id: "courses", label: "Courses & Video Studio", icon: BookOpen },
];

export function ResumeModule() {
  const [profile, setProfile] = useState(null);
  const [loading, setLoading] = useState(true);
  const [activeTab, setActiveTab] = useState("overview");
  const [selectedFile, setSelectedFile] = useState(null);
  const [applyToProfile, setApplyToProfile] = useState(true);
  const [uploading, setUploading] = useState(false);
  const [refreshing, setRefreshing] = useState(false);
  const [syncing, setSyncing] = useState(false);
  const [generatingCareerId, setGeneratingCareerId] = useState("");
  const [courseFilter, setCourseFilter] = useState("all");
  const [showRawText, setShowRawText] = useState(false);
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");
  const navigate = useNavigate();

  const loadProfile = async () => {
    setLoading(true);
    try {
      const res = await studentApi.getProfile();
      setProfile(res.data);
    } catch (err) {
      setError(extractApiError(err, "Unable to load resume profile."));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadProfile();
  }, []);

  const handleUpload = async (e) => {
    e.preventDefault();
    if (!selectedFile) {
      setError("Please choose a PDF, DOCX, TXT, or MD resume file first.");
      return;
    }
    setError("");
    setMessage("");
    setUploading(true);
    try {
      const fd = new FormData();
      fd.append("file", selectedFile);
      fd.append("apply_to_profile", applyToProfile ? "true" : "false");
      const res = await studentApi.uploadResume(fd);
      setProfile(res.data);
      setSelectedFile(null);
      setMessage("Resume analyzed and personalized recommendations generated.");
    } catch (err) {
      setError(extractApiError(err, "Could not upload and analyze resume."));
    } finally {
      setUploading(false);
    }
  };

  const handleRefreshRecommendations = async () => {
    setError("");
    setMessage("");
    setRefreshing(true);
    try {
      const res = await studentApi.getResumeRecommendations();
      setProfile((prev) => (prev ? { ...prev, resume: res.data } : prev));
      setMessage("Resume recommendations refreshed against latest catalog.");
    } catch (err) {
      setError(extractApiError(err, "Could not refresh resume recommendations."));
    } finally {
      setRefreshing(false);
    }
  };

  const handleSyncToProfile = async (options) => {
    setError("");
    setMessage("");
    setSyncing(true);
    try {
      const res = await studentApi.syncResumeToProfile(options);
      setProfile(res.data);
      setMessage("Selected resume details synced to your Student Profile.");
    } catch (err) {
      setError(extractApiError(err, "Unable to sync resume data to profile."));
    } finally {
      setSyncing(false);
    }
  };

  const handleOpenFile = async () => {
    setError("");
    try {
      const res = await studentApi.getResumeFile();
      const url = window.URL.createObjectURL(res.data);
      window.open(url, "_blank", "noopener,noreferrer");
    } catch (err) {
      setError(extractApiError(err, "Unable to open stored resume file."));
    }
  };

  const handleDeleteResume = async () => {
    setError("");
    setMessage("");
    try {
      const res = await studentApi.deleteResume();
      setProfile(res.data);
      setMessage("Resume removed from your profile.");
    } catch (err) {
      setError(extractApiError(err, "Unable to remove resume."));
    }
  };

  const handleBuildRoadmap = async (careerId) => {
    setGeneratingCareerId(careerId);
    setError("");
    try {
      await roadmapApi.generate(careerId);
      navigate("/roadmap");
    } catch (err) {
      setError(extractApiError(err, "Could not generate roadmap from career match."));
    } finally {
      setGeneratingCareerId("");
    }
  };

  if (loading) return <div className="text-sm text-slate-400">Loading Resume Analyzer...</div>;

  const resume = profile?.resume;
  const filteredCourses = (resume?.recommended_courses || []).filter(
    (c) => courseFilter === "all" || c.resource_type === courseFilter
  );
  const videoCourses = filteredCourses
    .filter((c) => c.youtube_url)
    .map((c) => ({
      id: c.resource_id,
      title: c.title,
      provider: c.provider,
      resource_type: c.resource_type,
      difficulty: c.difficulty,
      duration_hours: c.duration_hours,
      url: c.url,
      youtube_url: c.youtube_url,
      theory_notes: c.theory_notes,
      description: c.match_reason,
      skill_names: c.matched_skills,
    }));
  const nonVideoCourses = filteredCourses.filter((c) => !c.youtube_url);

  return (
    <div className="space-y-6">
      <DemoDataBanner isDemo={profile?.is_demo} />

      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h2 className="text-xl font-bold text-white flex items-center gap-2">
            <FileSearch className="w-5 h-5 text-cyan-400" />
            Resume Intelligence Studio
          </h2>
          <p className="text-sm text-slate-400">
            Structured resume extraction, readiness audit, and curated career, assessment, and course pathways.
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          {message && <StatusBadge label={message} variant="success" />}
          {resume?.file_name && (
            <>
              <button
                type="button"
                onClick={handleRefreshRecommendations}
                disabled={refreshing}
                className="btn-secondary text-xs py-2 px-3"
              >
                <RefreshCw className={`w-3.5 h-3.5 ${refreshing ? "animate-spin" : ""}`} />
                Refresh
              </button>
              <button type="button" onClick={handleOpenFile} className="btn-secondary text-xs py-2 px-3">
                Open File <ExternalLink className="w-3.5 h-3.5" />
              </button>
              <button
                type="button"
                onClick={handleDeleteResume}
                className="px-3 py-2 rounded-xl bg-rose-500/15 border border-rose-500/30 text-rose-300 hover:bg-rose-500/25 text-xs inline-flex items-center gap-1.5"
              >
                <Trash2 className="w-3.5 h-3.5" /> Remove
              </button>
            </>
          )}
        </div>
      </div>

      {error && (
        <div className="p-3 rounded-xl bg-rose-500/10 border border-rose-400/30 text-rose-200 text-xs flex items-center gap-2">
          <AlertCircle className="w-4 h-4 shrink-0" />
          <span>{error}</span>
        </div>
      )}

      {/* Upload / Replace Compact Bar */}
      <GlassCard theme="blue">
        <form
          onSubmit={handleUpload}
          className="flex flex-col lg:flex-row lg:items-center justify-between gap-4"
        >
          <div className="flex flex-col sm:flex-row sm:items-center gap-3">
            <div className="w-10 h-10 rounded-xl bg-cyan-500/15 border border-cyan-400/30 flex items-center justify-center shrink-0">
              <FileText className="w-5 h-5 text-cyan-300" />
            </div>
            <div className="space-y-1">
              <p className="text-sm font-semibold text-white">
                {resume?.file_name
                  ? `Active Resume: ${resume.file_name}`
                  : "Upload Your Resume (PDF, DOCX, TXT, MD • max 5 MB)"}
              </p>
              <input
                type="file"
                aria-label="Choose resume file"
                accept=".pdf,.docx,.txt,.md"
                onChange={(e) => {
                  setSelectedFile(e.target.files?.[0] || null);
                  setError("");
                }}
                className="text-xs text-slate-300 file:mr-3 file:py-1 file:px-3 file:rounded-lg file:border-0 file:text-xs file:font-semibold file:bg-cyan-500/20 file:text-cyan-100 hover:file:bg-cyan-500/35"
              />
            </div>
          </div>

          <div className="flex flex-wrap items-center gap-3">
            <label className="inline-flex items-center gap-2 text-xs text-slate-300 cursor-pointer">
              <input
                type="checkbox"
                checked={applyToProfile}
                onChange={(e) => setApplyToProfile(e.target.checked)}
                className="rounded border-slate-600 bg-navy-950 text-cyan-400"
              />
              <span>Auto-sync to Profile</span>
            </label>
            <button type="submit" disabled={uploading} className="btn-primary text-xs py-2 px-4">
              <Upload className="w-4 h-4" />
              {uploading
                ? "Analyzing..."
                : resume?.file_name
                  ? "Replace & Analyze"
                  : "Upload & Analyze"}
            </button>
          </div>
        </form>
      </GlassCard>

      {!resume ? (
        <GlassCard className="text-center py-12 space-y-3">
          <FileText className="w-10 h-10 text-cyan-400 mx-auto opacity-85" />
          <h3 className="text-base font-semibold text-white">No Resume Analyzed Yet</h3>
          <p className="text-xs text-slate-400 max-w-xl mx-auto">
            Upload your resume above to inspect every extracted section, check resume completeness, and unlock tailored
            interests, skill assessments, career paths, and curated courses.
          </p>
        </GlassCard>
      ) : (
        <>
          {/* KPI Summary Strip */}
          <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
            <MetricCard
              title="Resume Completeness"
              value={`${resume.completeness_score ?? 0}%`}
              icon={FileSearch}
              accent="blue"
            />
            <MetricCard
              title="Skills Extracted"
              value={(resume.detected_skills?.length || 0) + (resume.additional_skills?.length || 0)}
              icon={Sparkles}
              accent="purple"
            />
            <MetricCard
              title="Detected Interests"
              value={resume.detected_interests?.length || 0}
              icon={Compass}
              accent="cyan"
            />
            <MetricCard
              title="Curated Courses"
              value={resume.recommended_courses?.length || 0}
              icon={BookOpen}
              accent="emerald"
            />
          </div>

          {/* Pro Segmented Studio Navigation */}
          <div className="flex flex-wrap items-center gap-2 p-1.5 rounded-2xl bg-navy-900/90 border border-slate-800/90">
            {STUDIO_TABS.map((tab) => {
              const Icon = tab.icon;
              const isActive = activeTab === tab.id;
              return (
                <button
                  key={tab.id}
                  type="button"
                  onClick={() => setActiveTab(tab.id)}
                  className={`flex items-center gap-2 px-4 py-2 rounded-xl text-xs font-semibold transition-all ${
                    isActive
                      ? "bg-gradient-to-r from-electric-500 to-cyan-500 text-white shadow-glow"
                      : "text-slate-300 hover:text-white hover:bg-slate-800/60"
                  }`}
                >
                  <Icon className="w-3.5 h-3.5" />
                  <span>{tab.label}</span>
                </button>
              );
            })}
          </div>

          {/* TAB 1: Overview & Audit */}
          {activeTab === "overview" && (
            <div className="grid grid-cols-1 lg:grid-cols-12 gap-5">
              <GlassCard className="lg:col-span-7 space-y-5">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <h3 className="text-base font-semibold text-white flex items-center gap-2">
                    <Sparkles className="w-4 h-4 text-cyan-300" /> Executive Resume Audit
                  </h3>
                  <button
                    type="button"
                    disabled={syncing}
                    onClick={() =>
                      handleSyncToProfile({
                        sync_interests: true,
                        sync_projects: true,
                        sync_certifications: true,
                        sync_career_goal: true,
                        sync_bio: true,
                      })
                    }
                    className="btn-secondary text-xs py-1.5 px-3"
                  >
                    {syncing ? "Syncing..." : "Sync All Extracted Info to Profile"}
                  </button>
                </div>

                {resume.summary && (
                  <div className="p-3.5 rounded-xl bg-cyan-500/10 border border-cyan-400/25 text-xs text-cyan-100 leading-relaxed">
                    {resume.summary}
                  </div>
                )}

                <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                  <div className="p-4 rounded-xl bg-navy-900/75 border border-slate-800 space-y-2.5">
                    <p className="text-xs font-semibold text-emerald-300 uppercase tracking-wider">
                      Strengths Identified
                    </p>
                    {resume.strengths?.length > 0 ? (
                      <ul className="space-y-2 text-xs text-slate-200">
                        {resume.strengths.map((item, idx) => (
                          <li key={idx} className="flex items-start gap-2">
                            <CheckCircle2 className="w-3.5 h-3.5 text-emerald-400 shrink-0 mt-0.5" />
                            <span>{item}</span>
                          </li>
                        ))}
                      </ul>
                    ) : (
                      <p className="text-xs text-slate-400">Upload a richer resume to surface highlights.</p>
                    )}
                  </div>

                  <div className="p-4 rounded-xl bg-navy-900/75 border border-slate-800 space-y-2.5">
                    <p className="text-xs font-semibold text-amber-300 uppercase tracking-wider">
                      Actionable Improvements
                    </p>
                    {resume.improvement_suggestions?.length > 0 ? (
                      <ul className="space-y-2 text-xs text-slate-300">
                        {resume.improvement_suggestions.map((tip, idx) => (
                          <li key={idx} className="flex items-start gap-2">
                            <AlertCircle className="w-3.5 h-3.5 text-amber-400 shrink-0 mt-0.5" />
                            <span>{tip}</span>
                          </li>
                        ))}
                      </ul>
                    ) : (
                      <p className="text-xs text-slate-400">All major resume sections look solid!</p>
                    )}
                  </div>
                </div>

                {/* Quick Jump Cards */}
                <div className="grid grid-cols-1 sm:grid-cols-3 gap-3 pt-1">
                  <button
                    type="button"
                    onClick={() => setActiveTab("parsed")}
                    className="p-3 rounded-xl bg-navy-900/80 border border-slate-800 hover:border-cyan-400/40 text-left transition"
                  >
                    <p className="text-xs font-semibold text-white">Inspect Parsed Sections</p>
                    <p className="text-[11px] text-slate-400 mt-0.5">Projects, education, work &amp; text</p>
                  </button>
                  <button
                    type="button"
                    onClick={() => setActiveTab("careers")}
                    className="p-3 rounded-xl bg-navy-900/80 border border-slate-800 hover:border-cyan-400/40 text-left transition"
                  >
                    <p className="text-xs font-semibold text-white">View Career Matches</p>
                    <p className="text-[11px] text-slate-400 mt-0.5">
                      Top: {resume.suggested_career_goal || "Explore Roles"}
                    </p>
                  </button>
                  <button
                    type="button"
                    onClick={() => setActiveTab("courses")}
                    className="p-3 rounded-xl bg-navy-900/80 border border-slate-800 hover:border-cyan-400/40 text-left transition"
                  >
                    <p className="text-xs font-semibold text-white">Open Video &amp; Course Studio</p>
                    <p className="text-[11px] text-slate-400 mt-0.5">
                      {resume.recommended_courses?.length || 0} tailored lessons ready
                    </p>
                  </button>
                </div>
              </GlassCard>

              <GlassCard className="lg:col-span-5 space-y-3">
                <div className="flex items-center justify-between">
                  <h3 className="text-base font-semibold text-white">Section Completeness Audit</h3>
                  <StatusBadge
                    label={`${resume.completeness_score ?? 0}% Ready`}
                    variant={(resume.completeness_score ?? 0) >= 75 ? "success" : "info"}
                  />
                </div>
                <div className="space-y-2 max-h-[380px] overflow-y-auto pr-1">
                  {(resume.section_checklist || []).map((chk) => (
                    <div
                      key={chk.section}
                      className="p-2.5 rounded-xl bg-navy-900/75 border border-slate-800 flex items-start justify-between gap-2.5"
                    >
                      <div className="min-w-0">
                        <p className="text-xs font-medium text-white">{chk.section}</p>
                        <p className="text-[11px] text-slate-400 truncate">{chk.detail}</p>
                      </div>
                      {chk.present ? (
                        <CheckCircle2 className="w-4 h-4 text-emerald-400 shrink-0" />
                      ) : (
                        <AlertCircle className="w-4 h-4 text-amber-400 shrink-0" />
                      )}
                    </div>
                  ))}
                </div>
              </GlassCard>
            </div>
          )}

          {/* TAB 2: Extracted Resume Dossier */}
          {activeTab === "parsed" && (
            <GlassCard className="space-y-5">
              <div className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-800 pb-3">
                <h3 className="text-base font-semibold text-white flex items-center gap-2">
                  <FileText className="w-4 h-4 text-cyan-400" /> Complete Extracted Resume Dossier
                </h3>
                <button
                  type="button"
                  onClick={() => setShowRawText((prev) => !prev)}
                  className="btn-secondary text-xs py-1.5 px-3"
                >
                  {showRawText ? "Hide Raw Resume Text" : "View Raw Resume Text"}
                </button>
              </div>

              {showRawText && (
                <pre className="p-4 rounded-xl bg-navy-950/90 border border-slate-800 text-xs text-slate-300 whitespace-pre-wrap max-h-80 overflow-y-auto font-mono">
                  {resume.extracted_text || resume.extracted_text_preview}
                </pre>
              )}

              <div className="grid grid-cols-1 lg:grid-cols-12 gap-4">
                <div className="lg:col-span-5 p-4 rounded-xl bg-navy-900/75 border border-slate-800 space-y-3">
                  <p className="text-xs font-semibold text-cyan-300 uppercase tracking-wider">
                    Candidate &amp; Contact
                  </p>
                  <div className="space-y-1.5 text-xs text-slate-200">
                    {resume.candidate_info?.name && (
                      <p className="flex items-center gap-2 font-semibold text-white text-sm">
                        <User className="w-3.5 h-3.5 text-cyan-400" /> {resume.candidate_info.name}
                      </p>
                    )}
                    {resume.candidate_info?.email && (
                      <p className="flex items-center gap-2 text-slate-300">
                        <Mail className="w-3.5 h-3.5 text-slate-400" /> {resume.candidate_info.email}
                      </p>
                    )}
                    {resume.candidate_info?.phone && (
                      <p className="flex items-center gap-2 text-slate-300">
                        <Phone className="w-3.5 h-3.5 text-slate-400" /> {resume.candidate_info.phone}
                      </p>
                    )}
                    {resume.candidate_info?.links?.length > 0 && (
                      <div className="flex flex-wrap gap-2 pt-1">
                        {resume.candidate_info.links.map((lnk) => (
                          <a
                            key={lnk}
                            href={lnk}
                            target="_blank"
                            rel="noreferrer"
                            className="inline-flex items-center gap-1 px-2.5 py-1 rounded-lg bg-slate-800 text-cyan-300 hover:bg-slate-700 text-[11px]"
                          >
                            <Link2 className="w-3 h-3" /> {lnk.replace(/^https?:\/\//, "").slice(0, 34)}
                          </a>
                        ))}
                      </div>
                    )}
                  </div>
                  {resume.resume_objective && (
                    <div className="pt-2.5 border-t border-slate-800 text-xs text-slate-300 leading-relaxed">
                      <span className="font-semibold text-white">Objective / Summary: </span>
                      {resume.resume_objective}
                    </div>
                  )}
                </div>

                <div className="lg:col-span-7 p-4 rounded-xl bg-navy-900/75 border border-slate-800 space-y-4">
                  <div>
                    <div className="flex items-center justify-between gap-2 mb-2">
                      <p className="text-xs font-semibold text-cyan-300 uppercase tracking-wider">
                        Platform-Matched Skills ({resume.detected_skills?.length || 0})
                      </p>
                      <Link to="/assessments" className="text-[11px] text-cyan-300 hover:underline">
                        Verify Scores →
                      </Link>
                    </div>
                    {resume.detected_skills?.length > 0 ? (
                      <div className="flex flex-wrap gap-2">
                        {resume.detected_skills.map((sk) => (
                          <span
                            key={sk.skill_id}
                            className="px-2.5 py-1 rounded-full text-xs bg-electric-500/15 text-cyan-200 border border-electric-400/30"
                          >
                            {sk.skill_name}
                          </span>
                        ))}
                      </div>
                    ) : (
                      <p className="text-xs text-slate-400">No direct platform skills matched.</p>
                    )}
                  </div>

                  {resume.additional_skills?.length > 0 && (
                    <div>
                      <p className="text-xs font-semibold text-purple-300 uppercase tracking-wider mb-2">
                        Additional Tools &amp; Technologies ({resume.additional_skills.length})
                      </p>
                      <div className="flex flex-wrap gap-1.5">
                        {resume.additional_skills.map((tool) => (
                          <span
                            key={tool}
                            className="px-2.5 py-1 rounded-full text-xs bg-purple-500/15 text-purple-200 border border-purple-400/30"
                          >
                            {tool}
                          </span>
                        ))}
                      </div>
                    </div>
                  )}

                  <div>
                    <div className="flex items-center justify-between gap-2 mb-2">
                      <p className="text-xs font-semibold text-emerald-300 uppercase tracking-wider">
                        Interests &amp; Domains ({resume.detected_interests?.length || 0})
                      </p>
                      <button
                        type="button"
                        disabled={syncing}
                        onClick={() => handleSyncToProfile({ sync_interests: true, sync_career_goal: true })}
                        className="text-[11px] text-emerald-300 hover:underline"
                      >
                        Sync to Profile
                      </button>
                    </div>
                    <div className="flex flex-wrap gap-1.5">
                      {(resume.detected_interests || []).map((item) => (
                        <span
                          key={item}
                          className="px-2.5 py-1 rounded-full text-xs bg-emerald-500/15 text-emerald-200 border border-emerald-400/30"
                        >
                          {item}
                        </span>
                      ))}
                    </div>
                  </div>
                </div>
              </div>

              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                <div className="p-4 rounded-xl bg-navy-900/75 border border-slate-800 space-y-2">
                  <p className="text-xs font-semibold text-white flex items-center gap-1.5">
                    <Briefcase className="w-3.5 h-3.5 text-cyan-300" /> Work Experience &amp; Internships
                  </p>
                  {resume.experience?.length > 0 ? (
                    <ul className="space-y-1.5 text-xs text-slate-300 list-disc pl-4">
                      {resume.experience.map((exp, idx) => (
                        <li key={idx}>{exp}</li>
                      ))}
                    </ul>
                  ) : (
                    <p className="text-xs text-slate-500">No Experience/Internship section detected.</p>
                  )}
                </div>

                <div className="p-4 rounded-xl bg-navy-900/75 border border-slate-800 space-y-2">
                  <div className="flex items-center justify-between gap-2">
                    <p className="text-xs font-semibold text-white flex items-center gap-1.5">
                      <FolderGit2 className="w-3.5 h-3.5 text-emerald-300" /> Projects in Resume
                    </p>
                    {resume.extracted_projects?.length > 0 && (
                      <button
                        type="button"
                        disabled={syncing}
                        onClick={() => handleSyncToProfile({ sync_projects: true })}
                        className="text-[11px] text-emerald-300 hover:underline"
                      >
                        Sync to Profile
                      </button>
                    )}
                  </div>
                  {resume.extracted_projects?.length > 0 ? (
                    <div className="space-y-2">
                      {resume.extracted_projects.map((proj, idx) => (
                        <div key={idx} className="p-2.5 rounded-lg bg-navy-950/80 border border-slate-800">
                          <p className="text-xs font-semibold text-white">{proj.title}</p>
                          {proj.summary && <p className="text-[11px] text-slate-400 mt-0.5">{proj.summary}</p>}
                        </div>
                      ))}
                    </div>
                  ) : (
                    <p className="text-xs text-slate-500">No Projects section detected.</p>
                  )}
                </div>

                <div className="p-4 rounded-xl bg-navy-900/75 border border-slate-800 space-y-2">
                  <p className="text-xs font-semibold text-white flex items-center gap-1.5">
                    <GraduationCap className="w-3.5 h-3.5 text-indigo-300" /> Education
                  </p>
                  {resume.education?.length > 0 ? (
                    <ul className="space-y-1.5 text-xs text-slate-300 list-disc pl-4">
                      {resume.education.map((edu, idx) => (
                        <li key={idx}>{edu}</li>
                      ))}
                    </ul>
                  ) : (
                    <p className="text-xs text-slate-500">No Education lines detected.</p>
                  )}
                </div>

                <div className="p-4 rounded-xl bg-navy-900/75 border border-slate-800 space-y-2">
                  <div className="flex items-center justify-between gap-2">
                    <p className="text-xs font-semibold text-white flex items-center gap-1.5">
                      <Award className="w-3.5 h-3.5 text-purple-300" /> Certifications &amp; Achievements
                    </p>
                    {resume.extracted_certifications?.length > 0 && (
                      <button
                        type="button"
                        disabled={syncing}
                        onClick={() => handleSyncToProfile({ sync_certifications: true })}
                        className="text-[11px] text-purple-300 hover:underline"
                      >
                        Sync to Profile
                      </button>
                    )}
                  </div>
                  {resume.extracted_certifications?.length > 0 ? (
                    <ul className="space-y-1.5 text-xs text-slate-300 list-disc pl-4">
                      {resume.extracted_certifications.map((cert, idx) => (
                        <li key={idx}>{cert}</li>
                      ))}
                    </ul>
                  ) : (
                    <p className="text-xs text-slate-500">No Certifications or Achievements section detected.</p>
                  )}
                </div>
              </div>

              {resume.other_sections?.length > 0 && (
                <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                  {resume.other_sections.map((sec) => (
                    <div
                      key={sec.heading}
                      className="p-4 rounded-xl bg-navy-900/75 border border-slate-800 space-y-2"
                    >
                      <p className="text-xs font-semibold text-white">{sec.heading}</p>
                      <ul className="space-y-1 text-xs text-slate-300 list-disc pl-4">
                        {sec.items.map((item, idx) => (
                          <li key={idx}>{item}</li>
                        ))}
                      </ul>
                    </div>
                  ))}
                </div>
              )}
            </GlassCard>
          )}

          {/* TAB 3: Career Matches, Interests & Assessments */}
          {activeTab === "careers" && (
            <div className="space-y-5">
              <div className="grid grid-cols-1 lg:grid-cols-12 gap-5">
                <GlassCard theme="cyan" className="lg:col-span-5 space-y-3">
                  <div className="flex items-center justify-between gap-2">
                    <h3 className="text-base font-semibold text-white">Recommended Interests</h3>
                    {resume.recommended_interests?.length > 0 && (
                      <button
                        type="button"
                        disabled={syncing}
                        onClick={() => handleSyncToProfile({ sync_interests: true })}
                        className="text-xs text-cyan-300 hover:underline"
                      >
                        Add to Profile
                      </button>
                    )}
                  </div>
                  {resume.recommended_interests?.length > 0 ? (
                    <div className="flex flex-wrap gap-2">
                      {resume.recommended_interests.map((item) => (
                        <span
                          key={item}
                          className="px-3 py-1.5 rounded-full text-xs font-medium bg-cyan-500/15 text-cyan-200 border border-cyan-400/30"
                        >
                          + {item}
                        </span>
                      ))}
                    </div>
                  ) : (
                    <p className="text-xs text-slate-400">
                      All resume-detected interests are already synced to your profile!
                    </p>
                  )}
                </GlassCard>

                <GlassCard theme="emerald" className="lg:col-span-7 space-y-3">
                  <div className="flex items-center justify-between gap-2">
                    <h3 className="text-base font-semibold text-white">Recommended Skill Assessments</h3>
                    <Link to="/assessments" className="text-xs text-emerald-300 hover:underline">
                      All Assessments →
                    </Link>
                  </div>
                  {resume.recommended_assessments?.length > 0 ? (
                    <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                      {resume.recommended_assessments.map((ass) => (
                        <Link
                          key={ass.assessment_id}
                          to="/assessments"
                          className="p-3 rounded-xl bg-navy-900/80 border border-slate-800 hover:border-emerald-400/40 transition block space-y-1"
                        >
                          <div className="flex items-center justify-between gap-2">
                            <StatusBadge label={ass.skill_name} variant="info" />
                            <span className="text-[11px] text-slate-400">{ass.duration_minutes} min</span>
                          </div>
                          <p className="text-xs font-semibold text-white">{ass.title}</p>
                          <p className="text-[11px] text-emerald-200/90">{ass.reason}</p>
                        </Link>
                      ))}
                    </div>
                  ) : (
                    <p className="text-xs text-slate-400">
                      Take any Skill Assessment to verify your resume background.
                    </p>
                  )}
                </GlassCard>
              </div>

              {resume.recommended_careers?.length > 0 && (
                <GlassCard className="space-y-4">
                  <div className="flex items-center justify-between gap-2">
                    <h3 className="text-base font-semibold text-white flex items-center gap-2">
                      <Briefcase className="w-4 h-4 text-cyan-400" /> Career Paths Aligned With Your Resume
                    </h3>
                    <Link to="/careers" className="text-xs text-cyan-300 hover:underline">
                      View Full Career Rankings →
                    </Link>
                  </div>

                  <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                    {resume.recommended_careers.map((car) => (
                      <div
                        key={car.career_id}
                        className="p-4 rounded-xl bg-navy-900/80 border border-slate-800 space-y-3"
                      >
                        <div className="flex items-start justify-between gap-3">
                          <div>
                            <span className="text-xs text-cyan-300">{car.domain}</span>
                            <h4 className="text-base font-bold text-white">{car.career_title}</h4>
                          </div>
                          <StatusBadge
                            label={`${car.match_score}% Match`}
                            variant={car.match_score >= 70 ? "success" : "info"}
                          />
                        </div>
                        {car.matched_skills?.length > 0 && (
                          <p className="text-xs text-emerald-300">
                            Matched from resume: {car.matched_skills.join(", ")}
                          </p>
                        )}
                        {car.missing_skills?.length > 0 && (
                          <p className="text-xs text-amber-300">
                            Skills to build next: {car.missing_skills.join(", ")}
                          </p>
                        )}
                        <div className="flex flex-wrap gap-2 pt-1">
                          <Link
                            to={`/skill-gaps?careerId=${car.career_id}`}
                            className="btn-secondary text-xs py-1.5 px-3"
                          >
                            Inspect Gaps <ArrowRight className="w-3.5 h-3.5" />
                          </Link>
                          <button
                            type="button"
                            disabled={generatingCareerId === car.career_id}
                            onClick={() => handleBuildRoadmap(car.career_id)}
                            className="btn-primary text-xs py-1.5 px-3"
                          >
                            <Compass className="w-3.5 h-3.5" />
                            {generatingCareerId === car.career_id ? "Building..." : "Build Learning Roadmap"}
                          </button>
                        </div>
                      </div>
                    ))}
                  </div>
                </GlassCard>
              )}
            </div>
          )}

          {/* TAB 4: Unified Courses & Video Learning Studio (No Duplicate Grids) */}
          {activeTab === "courses" && (
            <GlassCard className="space-y-5">
              <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 border-b border-slate-800 pb-4">
                <div>
                  <h3 className="text-base font-semibold text-white flex items-center gap-2">
                    <BookOpen className="w-4 h-4 text-emerald-400" />
                    Resume-Based Courses &amp; Video Learning Studio
                  </h3>
                  <p className="text-xs text-slate-400 mt-0.5">
                    Curated courses, projects, and certifications matched to your resume skills, interests, and next career steps.
                  </p>
                </div>
                <div className="flex flex-wrap items-center gap-1.5">
                  {["all", "course", "project", "certification", "article"].map((kind) => (
                    <button
                      key={kind}
                      type="button"
                      onClick={() => setCourseFilter(kind)}
                      className={`px-3 py-1.5 rounded-lg text-xs capitalize transition ${
                        courseFilter === kind
                          ? "bg-cyan-500/25 text-cyan-200 border border-cyan-400/50"
                          : "bg-navy-900/70 text-slate-400 border border-slate-800 hover:text-white"
                      }`}
                    >
                      {kind}
                    </button>
                  ))}
                </div>
              </div>

              {videoCourses.length > 0 && (
                <YouTubeStudySection
                  items={videoCourses}
                  heading="Interactive Resume Study Player"
                  subtitle="Select any recommended lesson from the playlist to watch in-page and review core technical concepts."
                />
              )}

              {nonVideoCourses.length > 0 && (
                <div className="space-y-3 pt-2">
                  <p className="text-xs font-semibold text-slate-300 uppercase tracking-wider">
                    Additional Reading &amp; Documentation Guides
                  </p>
                  <div className="grid grid-cols-1 md:grid-cols-2 gap-3.5">
                    {nonVideoCourses.map((course) => (
                      <div
                        key={course.resource_id}
                        className="p-4 rounded-xl bg-navy-900/80 border border-slate-800 flex flex-col justify-between gap-2.5"
                      >
                        <div className="space-y-1">
                          <div className="flex items-center justify-between gap-2">
                            <StatusBadge label={course.resource_type.toUpperCase()} variant="neutral" />
                            <span className="text-xs text-slate-400">
                              {course.difficulty} • {course.duration_hours} hrs
                            </span>
                          </div>
                          <h4 className="text-sm font-semibold text-white">{course.title}</h4>
                          <p className="text-xs text-slate-400">{course.provider}</p>
                          <p className="text-xs text-cyan-200/90">{course.match_reason}</p>
                        </div>
                        {course.url && (
                          <a
                            href={course.url}
                            target="_blank"
                            rel="noreferrer"
                            className="btn-secondary text-xs py-1.5 px-3 self-start"
                          >
                            Open Guide <ExternalLink className="w-3.5 h-3.5" />
                          </a>
                        )}
                      </div>
                    ))}
                  </div>
                </div>
              )}

              {filteredCourses.length === 0 && (
                <p className="text-xs text-slate-400 py-4 text-center">
                  No recommendations match the selected filter.
                </p>
              )}
            </GlassCard>
          )}
        </>
      )}
    </div>
  );
}
