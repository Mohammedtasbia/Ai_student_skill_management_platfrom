import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { AlertTriangle, ArrowRight, Award, BookOpen, Briefcase, CheckCircle2, ChevronDown, ExternalLink, FileText, FolderGit2, Lock, PlayCircle, Plus, Save, ShieldCheck, Sparkles, Trash2, Upload, X } from "lucide-react";
import { roadmapApi, skillsApi, studentApi } from "../../api/endpoints";
import { DemoDataBanner, GlassCard, StatusBadge } from "../../components/common/UIPrimitives";
import { YouTubeModal } from "../../components/common/YouTubeModal";
import { extractApiError } from "../../utils/errorHelpers";

const DUMMY_ROLLS = new Set([
  "01234",
  "12345",
  "012345",
  "123456",
  "1234567",
  "12345678",
  "123456789",
  "987654",
  "9876543",
  "98765432",
  "000000",
  "111111",
]);

function validateAcademicNoInput(rawValue, savedAcademicNo = null) {
  const trimmed = (rawValue || "").trim().toUpperCase();
  if (!trimmed) {
    if (savedAcademicNo) {
      return `Wrong Roll Number! Your registered Academic Roll Number (${savedAcademicNo.toUpperCase()}) cannot be cleared.`;
    }
    return "";
  }
  if (/\s/.test(trimmed)) {
    return "Wrong Roll Number! Spaces are not allowed in an Academic / Roll Number.";
  }
  if (trimmed.length < 5 || trimmed.length > 20) {
    return "Wrong Roll Number! Academic / Roll Number must be 5 to 20 characters (e.g., 22281A0501).";
  }
  if (!/^[A-Z0-9][A-Z0-9-]{3,18}[A-Z0-9]$/.test(trimmed) || trimmed.includes("--")) {
    return "Wrong Roll Number! Only letters (A-Z), numbers (0-9), and hyphens (-) are allowed.";
  }
  const digitCount = (trimmed.match(/\d/g) || []).length;
  if (digitCount < 3) {
    return "Wrong Roll Number! Must include at least 3 numeric digits (e.g., 22281A0501 or 20240012).";
  }
  const compact = trimmed.replaceAll("-", "");
  if (new Set(compact).size <= 1 || DUMMY_ROLLS.has(compact)) {
    return "Wrong Roll Number! That looks like a placeholder or invalid Roll Number.";
  }
  if (savedAcademicNo && trimmed !== savedAcademicNo.toUpperCase()) {
    return `Wrong Roll Number! '${trimmed}' does not match your registered Academic Roll Number (${savedAcademicNo.toUpperCase()}).`;
  }
  return "";
}

const POPULAR_CERTIFICATIONS = [
  { title: "AWS Certified Cloud Practitioner", provider: "Amazon Web Services", url: "https://aws.amazon.com/certification/certified-cloud-practitioner/" },
  { title: "DeepLearning.AI Machine Learning Specialization", provider: "DeepLearning.AI", url: "https://www.deeplearning.ai/courses/machine-learning-specialization/" },
  { title: "Google Data Analytics Professional Certificate", provider: "Google / Coursera", url: "https://www.coursera.org/professional-certificates/google-data-analytics" },
  { title: "Microsoft Azure AI Fundamentals (AI-900)", provider: "Microsoft Learn", url: "https://learn.microsoft.com/en-us/credentials/certifications/azure-ai-fundamentals/" },
  { title: "TensorFlow Developer Certificate", provider: "Google / DeepLearning.AI", url: "https://www.tensorflow.org/certificate" },
  { title: "Docker Certified Associate", provider: "Mirantis / Docker", url: "https://docs.docker.com/get-started/" },
];

export function StudentProfile() {
  const [profile, setProfile] = useState(null);
  const [allSkills, setAllSkills] = useState([]);
  const [certCatalog, setCertCatalog] = useState(POPULAR_CERTIFICATIONS);
  const [certPickerOpen, setCertPickerOpen] = useState(false);
  const [certUploadOpen, setCertUploadOpen] = useState(false);
  const [certUploadForm, setCertUploadForm] = useState({
    title: "",
    issuer: "",
    credential_url: "",
    file: null,
  });
  const [uploadingCert, setUploadingCert] = useState(false);
  const [certError, setCertError] = useState("");
  const [resumeFile, setResumeFile] = useState(null);
  const [applyResumeToProfile, setApplyResumeToProfile] = useState(true);
  const [uploadingResume, setUploadingResume] = useState(false);
  const [resumeError, setResumeError] = useState("");
  const [activeVideo, setActiveVideo] = useState(null);
  const [form, setForm] = useState({});
  const [certifications, setCertifications] = useState([]);
  const [interests, setInterests] = useState([]);
  const [projects, setProjects] = useState([]);
  const [certInput, setCertInput] = useState("");
  const [interestInput, setInterestInput] = useState("");
  const [projectInput, setProjectInput] = useState({ title: "", summary: "" });
  const [newCourse, setNewCourse] = useState({
    course_code: "",
    course_name: "",
    semester: "Sem 6",
    grade: "A",
    credits: 4,
    score_percent: 85,
  });
  const [message, setMessage] = useState("");
  const [profileError, setProfileError] = useState("");
  const [academicNoError, setAcademicNoError] = useState("");
  const [verifyRollInput, setVerifyRollInput] = useState("");
  const [verifyRollStatus, setVerifyRollStatus] = useState(null);
  const [verifyingRoll, setVerifyingRoll] = useState(false);

  const loadData = async () => {
    const [pRes, sRes, certRes] = await Promise.all([
      studentApi.getProfile(),
      skillsApi.list(),
      roadmapApi.listResources("certification").catch(() => ({ data: [] })),
    ]);
    const p = pRes.data;
    setProfile(p);
    setAllSkills(sRes.data);
    const catalogFromDb = (certRes.data || []).map((c) => ({
      title: c.title,
      provider: c.provider,
      url: c.url,
    }));
    const merged = [...catalogFromDb];
    POPULAR_CERTIFICATIONS.forEach((pop) => {
      if (!merged.some((m) => m.title.toLowerCase() === pop.title.toLowerCase())) {
        merged.push(pop);
      }
    });
    setCertCatalog(merged);
    setForm({
      full_name: p.full_name || "",
      academic_no: p.academic_no || "",
      university: p.university || "",
      degree: p.degree || "",
      major: p.major || "",
      graduation_year: p.graduation_year || 2027,
      cgpa: p.cgpa ?? "",
      career_goal: p.career_goal || "",
      bio: p.bio || "",
    });
    setAcademicNoError("");
    setProfileError("");
    setCertifications(p.certifications || []);
    setInterests(p.interests || []);
    setProjects(p.projects || []);
  };

  useEffect(() => {
    loadData();
  }, []);

  const saveProfile = async (e) => {
    e.preventDefault();
    setMessage("");
    setProfileError("");
    const rollCheckErr = validateAcademicNoInput(form.academic_no, profile?.academic_no);
    if (rollCheckErr) {
      setAcademicNoError(rollCheckErr);
      setProfileError(rollCheckErr);
      return;
    }
    setAcademicNoError("");
    try {
      await studentApi.updateProfile({
        full_name: form.full_name,
        academic_no: form.academic_no ? form.academic_no.trim().toUpperCase() : "",
        university: form.university,
        degree: form.degree,
        major: form.major,
        graduation_year: form.graduation_year ? Number(form.graduation_year) : null,
        cgpa: form.cgpa !== "" ? Number(form.cgpa) : null,
        interests,
        certifications,
        projects,
        career_goal: form.career_goal,
        bio: form.bio,
      });
      setMessage("Profile saved successfully.");
      setVerifyRollStatus(null);
      await loadData();
    } catch (err) {
      const errMsg = extractApiError(err, "Could not save profile. Please check your details.");
      setProfileError(errMsg);
      if (errMsg.toLowerCase().includes("roll number") || errMsg.toLowerCase().includes("academic")) {
        setAcademicNoError(errMsg);
      }
    }
  };

  const handleVerifyRollNo = async () => {
    setVerifyRollStatus(null);
    const localErr = validateAcademicNoInput(verifyRollInput);
    if (!verifyRollInput.trim()) {
      setVerifyRollStatus({
        ok: false,
        text: "Wrong Roll Number! Please enter a Roll Number to check.",
      });
      return;
    }
    if (localErr) {
      setVerifyRollStatus({ ok: false, text: localErr });
      return;
    }
    setVerifyingRoll(true);
    try {
      const res = await studentApi.verifyAcademicNo(verifyRollInput.trim().toUpperCase());
      setVerifyRollStatus({
        ok: true,
        text: res.data.message || "Academic Roll Number verified!",
      });
    } catch (err) {
      setVerifyRollStatus({
        ok: false,
        text: extractApiError(
          err,
          "Wrong Roll Number! Entered Roll Number does not match your Academic Record."
        ),
      });
    } finally {
      setVerifyingRoll(false);
    }
  };

  const persistProfileLists = async (nextCerts, nextInterests, nextProjects, msg) => {
    await studentApi.updateProfile({
      certifications: nextCerts,
      interests: nextInterests,
      projects: nextProjects,
    });
    setMessage(msg);
  };

  const addCertificationValue = async (rawValue, extra = {}) => {
    const val = rawValue.trim();
    if (!val || certifications.some((c) => c.title.toLowerCase() === val.toLowerCase())) return;
    const next = [
      ...certifications,
      {
        title: val,
        issuer: extra.issuer || "",
        credential_url: extra.credential_url || "",
        file_name: "",
        stored_file: "",
      },
    ];
    setCertifications(next);
    setCertInput("");
    setCertError("");
    await persistProfileLists(next, interests, projects, "Certification added.");
  };

  const handleAddCertification = async (e) => {
    e.preventDefault();
    await addCertificationValue(certInput);
  };

  const handleUploadCertification = async (e) => {
    e.preventDefault();
    if (!certUploadForm.file) {
      setCertError("Please choose a PDF or image certificate file to keep.");
      return;
    }
    setCertError("");
    setUploadingCert(true);
    try {
      const fd = new FormData();
      fd.append("file", certUploadForm.file);
      fd.append("title", certUploadForm.title || certUploadForm.file.name);
      fd.append("issuer", certUploadForm.issuer || "");
      fd.append("credential_url", certUploadForm.credential_url || "");
      const res = await studentApi.uploadCertification(fd);
      setCertifications(res.data.certifications || []);
      setCertUploadForm({ title: "", issuer: "", credential_url: "", file: null });
      setCertUploadOpen(false);
      setMessage("Certificate uploaded and saved.");
    } catch (err) {
      setCertError(extractApiError(err, "Could not upload certificate."));
    } finally {
      setUploadingCert(false);
    }
  };

  const openStoredCertificate = async (cert) => {
    if (cert.stored_file) {
      const res = await studentApi.getCertificationFile(cert.stored_file);
      const url = window.URL.createObjectURL(res.data);
      window.open(url, "_blank", "noopener,noreferrer");
      return;
    }
    const fallbackUrl =
      cert.credential_url || certCatalog.find((c) => c.title === cert.title)?.url;
    if (fallbackUrl) {
      window.open(fallbackUrl, "_blank", "noopener,noreferrer");
    }
  };

  const handleUploadResume = async (e) => {
    e.preventDefault();
    if (!resumeFile) {
      setResumeError("Please select a PDF, DOCX, or TXT resume file.");
      return;
    }
    setResumeError("");
    setUploadingResume(true);
    try {
      const fd = new FormData();
      fd.append("file", resumeFile);
      fd.append("apply_to_profile", applyResumeToProfile ? "true" : "false");
      const res = await studentApi.uploadResume(fd);
      setProfile(res.data);
      setInterests(res.data.interests || []);
      setForm((prev) => ({
        ...prev,
        career_goal: res.data.career_goal || prev.career_goal,
        bio: res.data.bio || prev.bio,
      }));
      setResumeFile(null);
      setMessage("Resume analyzed and personalized recommendations updated.");
    } catch (err) {
      setResumeError(err.response?.data?.detail || "Could not upload and analyze resume.");
    } finally {
      setUploadingResume(false);
    }
  };

  const handleOpenResume = async () => {
    try {
      const res = await studentApi.getResumeFile();
      const url = window.URL.createObjectURL(res.data);
      window.open(url, "_blank", "noopener,noreferrer");
    } catch (err) {
      setResumeError(err.response?.data?.detail || "Unable to open resume file.");
    }
  };

  const handleDeleteResume = async () => {
    setResumeError("");
    try {
      const res = await studentApi.deleteResume();
      setProfile(res.data);
      setMessage("Resume removed.");
    } catch (err) {
      setResumeError(err.response?.data?.detail || "Unable to remove resume.");
    }
  };

  const handleRemoveCertification = async (idx) => {
    const next = certifications.filter((_, i) => i !== idx);
    setCertifications(next);
    await persistProfileLists(next, interests, projects, "Certification removed.");
  };

  const handleAddInterest = async (e) => {
    e.preventDefault();
    const val = interestInput.trim();
    if (!val || interests.includes(val)) return;
    const next = [...interests, val];
    setInterests(next);
    setInterestInput("");
    await persistProfileLists(certifications, next, projects, "Interest added.");
  };

  const handleRemoveInterest = async (idx) => {
    const next = interests.filter((_, i) => i !== idx);
    setInterests(next);
    await persistProfileLists(certifications, next, projects, "Interest removed.");
  };

  const handleAddProject = async (e) => {
    e.preventDefault();
    const title = projectInput.title.trim();
    const summary = projectInput.summary.trim();
    if (!title) return;
    const next = [...projects, { title, summary }];
    setProjects(next);
    setProjectInput({ title: "", summary: "" });
    await persistProfileLists(certifications, interests, next, "Project added.");
  };

  const handleRemoveProject = async (idx) => {
    const next = projects.filter((_, i) => i !== idx);
    setProjects(next);
    await persistProfileLists(certifications, interests, next, "Project removed.");
  };

  const addCourse = async (e) => {
    e.preventDefault();
    await studentApi.addAcademic({
      ...newCourse,
      credits: Number(newCourse.credits),
      score_percent: Number(newCourse.score_percent),
    });
    setNewCourse({
      course_code: "",
      course_name: "",
      semester: "Sem 6",
      grade: "A",
      credits: 4,
      score_percent: 85,
    });
    await loadData();
  };

  const removeCourse = async (id) => {
    await studentApi.deleteAcademic(id);
    await loadData();
  };

  if (!profile) return <div className="text-sm text-slate-400">Loading profile...</div>;

  return (
    <div className="space-y-6">
      <DemoDataBanner isDemo={profile.is_demo} />

      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-xl font-bold text-white">Student Profile & Academic Records</h2>
          <p className="text-sm text-slate-400">
            Maintain your academic profile, interests, and baseline skill ratings.
          </p>
        </div>
        {message && <StatusBadge label={message} variant="success" />}
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        <GlassCard className="lg:col-span-7">
          <div className="flex flex-wrap items-center justify-between gap-2 mb-4">
            <h3 className="text-base font-semibold text-white">Personal &amp; Academic Details</h3>
            {profile.academic_no && (
              <span
                className={`inline-flex items-center gap-1.5 text-[11px] px-2.5 py-1 rounded-full border ${
                  profile.academic_no_verified
                    ? "bg-emerald-500/15 border-emerald-400/35 text-emerald-300"
                    : "bg-cyan-500/15 border-cyan-400/35 text-cyan-300"
                }`}
              >
                <ShieldCheck className="w-3.5 h-3.5" />
                {profile.academic_no_verified
                  ? `Official Verified: ${profile.academic_no}`
                  : `Academic No: ${profile.academic_no}`}
              </span>
            )}
          </div>
          {profileError && (
            <div
              role="alert"
              className="mb-4 p-3 rounded-xl bg-rose-500/15 border border-rose-500/40 text-rose-200 text-xs flex items-start gap-2"
            >
              <AlertTriangle className="w-4 h-4 text-rose-400 shrink-0 mt-0.5" />
              <span>{profileError}</span>
            </div>
          )}
          <form onSubmit={saveProfile} className="space-y-4">
            <div className="grid sm:grid-cols-2 gap-3">
              <div>
                <label className="text-xs text-slate-300">Full Name</label>
                <input
                  className="input-field mt-1"
                  value={form.full_name}
                  onChange={(e) => setForm({ ...form, full_name: e.target.value })}
                />
              </div>
              <div>
                <label className="text-xs text-slate-300">Career Goal</label>
                <input
                  className="input-field mt-1"
                  value={form.career_goal}
                  onChange={(e) => setForm({ ...form, career_goal: e.target.value })}
                  placeholder="e.g., AI/ML Engineer"
                />
              </div>
            </div>
            <div className="grid sm:grid-cols-2 gap-3">
              <div>
                <div className="flex items-center justify-between gap-2">
                  <label htmlFor="academic-no-input" className="text-xs text-slate-300">
                    Academic No / Roll No
                  </label>
                  {profile.academic_no_locked && (
                    <span className="inline-flex items-center gap-1 text-[10px] text-purple-300">
                      <Lock className="w-3 h-3" /> Official Locked
                    </span>
                  )}
                </div>
                <input
                  id="academic-no-input"
                  className={`input-field mt-1 uppercase ${
                    academicNoError ? "border-rose-500/70 focus:border-rose-400" : ""
                  }`}
                  value={form.academic_no}
                  onChange={(e) => {
                    const nextVal = e.target.value.toUpperCase();
                    setForm({ ...form, academic_no: nextVal });
                    setProfileError("");
                    setAcademicNoError(validateAcademicNoInput(nextVal, profile?.academic_no));
                  }}
                  placeholder="e.g., 22281A0501"
                />
                {academicNoError && (
                  <p className="mt-1 text-[11px] text-rose-300 flex items-center gap-1">
                    <AlertTriangle className="w-3 h-3 shrink-0" />
                    <span>{academicNoError}</span>
                  </p>
                )}
              </div>
              <div>
                <label className="text-xs text-slate-300">Major / Branch</label>
                <input
                  className="input-field mt-1"
                  value={form.major}
                  onChange={(e) => setForm({ ...form, major: e.target.value })}
                  placeholder="e.g., Computer Science"
                />
              </div>
            </div>
            {profile.academic_no && (
              <div className="p-3 rounded-xl bg-navy-900/70 border border-slate-800 space-y-2">
                <div className="flex flex-col sm:flex-row sm:items-center gap-2">
                  <label
                    htmlFor="verify-roll-input"
                    className="text-xs text-slate-300 shrink-0 font-medium"
                  >
                    Verify Roll No:
                  </label>
                  <input
                    id="verify-roll-input"
                    className="input-field text-xs py-1.5 uppercase flex-1"
                    value={verifyRollInput}
                    onChange={(e) => {
                      setVerifyRollInput(e.target.value.toUpperCase());
                      setVerifyRollStatus(null);
                    }}
                    placeholder={`Re-enter roll no to verify (${profile.academic_no})`}
                  />
                  <button
                    type="button"
                    onClick={handleVerifyRollNo}
                    disabled={verifyingRoll}
                    className="btn-secondary text-xs py-1.5 px-3 shrink-0"
                  >
                    {verifyingRoll ? "Checking..." : "Check Roll No"}
                  </button>
                </div>
                {verifyRollStatus && (
                  <div
                    role="status"
                    className={`p-2 rounded-lg text-xs flex items-center gap-1.5 border ${
                      verifyRollStatus.ok
                        ? "bg-emerald-500/10 border-emerald-500/30 text-emerald-200"
                        : "bg-rose-500/15 border-rose-500/40 text-rose-200"
                    }`}
                  >
                    {verifyRollStatus.ok ? (
                      <CheckCircle2 className="w-3.5 h-3.5 text-emerald-400 shrink-0" />
                    ) : (
                      <AlertTriangle className="w-3.5 h-3.5 text-rose-400 shrink-0" />
                    )}
                    <span>{verifyRollStatus.text}</span>
                  </div>
                )}
              </div>
            )}
            <div className="grid sm:grid-cols-3 gap-3">
              <div>
                <label className="text-xs text-slate-300">University</label>
                <input
                  className="input-field mt-1"
                  value={form.university}
                  onChange={(e) => setForm({ ...form, university: e.target.value })}
                />
              </div>
              <div>
                <label className="text-xs text-slate-300">Degree</label>
                <input
                  className="input-field mt-1"
                  value={form.degree}
                  onChange={(e) => setForm({ ...form, degree: e.target.value })}
                />
              </div>
              <div>
                <label className="text-xs text-slate-300">CGPA (0-10)</label>
                <input
                  type="number"
                  step="0.01"
                  className="input-field mt-1"
                  value={form.cgpa}
                  onChange={(e) => setForm({ ...form, cgpa: e.target.value })}
                />
              </div>
            </div>
            <div>
              <label className="text-xs text-slate-300">Bio / Summary</label>
              <textarea
                rows={3}
                className="input-field mt-1"
                value={form.bio}
                onChange={(e) => setForm({ ...form, bio: e.target.value })}
              />
            </div>
            <button type="submit" className="btn-primary">
              <Save className="w-4 h-4" /> Save Profile
            </button>
          </form>
        </GlassCard>

        <GlassCard className="lg:col-span-5">
          <div className="flex flex-wrap items-center justify-between gap-2 mb-2">
            <h3 className="text-base font-semibold text-white">Verified Skill Scores</h3>
            <span className="inline-flex items-center gap-1 text-[11px] text-cyan-300 bg-cyan-500/10 border border-cyan-400/25 px-2.5 py-1 rounded-full">
              <Lock className="w-3 h-3" /> Auto-generated from Assessments
            </span>
          </div>
          <p className="text-xs text-slate-400 mb-4">
            Skill percentages cannot be edited manually — complete assessments to generate and update your verified scores automatically.
          </p>
          <div className="space-y-3 max-h-[340px] overflow-y-auto pr-1">
            {allSkills.map((sk) => {
              const studentSkill = profile.skills?.find((s) => s.skill_id === sk.id);
              const score = Math.round(studentSkill?.assessed_score ?? studentSkill?.combined_score ?? 0);
              const hasAssessed = studentSkill?.assessed_score !== null && studentSkill?.assessed_score !== undefined;
              return (
                <div key={sk.id} className="p-2.5 rounded-xl bg-navy-900/70 border border-slate-800 space-y-1.5">
                  <div className="flex justify-between items-center text-xs gap-2">
                    <span className="text-slate-200 font-medium truncate">{sk.name}</span>
                    <div className="flex items-center gap-2 shrink-0">
                      <span className="inline-flex items-center gap-1 text-[11px] text-slate-400">
                        {hasAssessed ? (
                          <CheckCircle2 className="w-3 h-3 text-emerald-400" />
                        ) : (
                          <Lock className="w-3 h-3 text-slate-500" />
                        )}
                        {hasAssessed ? "Assessed" : "Pending"}
                      </span>
                      <span className="text-cyan-300 font-semibold">{score}%</span>
                    </div>
                  </div>
                  <div className="w-full h-2 rounded-full bg-slate-800 overflow-hidden">
                    <div
                      className="h-full rounded-full bg-gradient-to-r from-cyan-400 to-electric-500 transition-all duration-300"
                      style={{ width: `${Math.min(100, Math.max(0, score))}%` }}
                    />
                  </div>
                </div>
              );
            })}
          </div>
          <Link
            to="/assessments"
            className="mt-4 w-full btn-secondary text-xs justify-center"
          >
            Take Skill Assessments to Update Scores <ArrowRight className="w-3.5 h-3.5" />
          </Link>
        </GlassCard>
      </div>

      {/* Resume Upload & Resume-Based Recommendations */}
      <div className="space-y-5">
        <GlassCard theme="blue">
          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 mb-3">
            <div>
              <h3 className="text-base font-semibold text-white flex items-center gap-2">
                <FileText className="w-4 h-4 text-cyan-300" /> Resume &amp; Personalized Recommendations
              </h3>
              <p className="text-xs text-slate-400 mt-0.5">
                Upload your resume (PDF, DOCX, TXT) to detect skills &amp; interests and get tailored careers, courses, and study videos.
              </p>
            </div>
            <div className="flex flex-wrap items-center gap-2">
              <Link to="/resume" className="btn-primary text-xs py-1.5 px-3">
                Open Resume Module <ArrowRight className="w-3.5 h-3.5" />
              </Link>
              {profile.resume?.file_name && (
                <>
                  <button
                    type="button"
                    onClick={handleOpenResume}
                    className="btn-secondary text-xs py-1.5 px-3"
                  >
                    Open Resume <ExternalLink className="w-3.5 h-3.5" />
                  </button>
                  <button
                    type="button"
                    onClick={handleDeleteResume}
                    className="px-2.5 py-1.5 rounded-xl bg-rose-500/15 border border-rose-500/30 text-rose-300 hover:bg-rose-500/25 text-xs inline-flex items-center gap-1"
                  >
                    <Trash2 className="w-3.5 h-3.5" /> Remove
                  </button>
                </>
              )}
            </div>
          </div>

          {resumeError && (
            <div className="mb-3 p-2.5 rounded-xl bg-rose-500/10 border border-rose-500/30 text-rose-200 text-xs">
              {resumeError}
            </div>
          )}

          <form
            onSubmit={handleUploadResume}
            className="p-3.5 rounded-xl bg-navy-900/80 border border-slate-800 flex flex-col lg:flex-row lg:items-center justify-between gap-3"
          >
            <div className="flex flex-col sm:flex-row sm:items-center gap-3">
              <input
                type="file"
                aria-label="Upload resume file"
                accept=".pdf,.docx,.txt,.md"
                onChange={(e) => {
                  setResumeFile(e.target.files?.[0] || null);
                  setResumeError("");
                }}
                className="text-xs text-slate-300 file:mr-3 file:py-1.5 file:px-3 file:rounded-lg file:border-0 file:text-xs file:font-semibold file:bg-cyan-500/25 file:text-cyan-100 hover:file:bg-cyan-500/40"
              />
              {profile.resume?.file_name && !resumeFile && (
                <span className="text-xs text-emerald-300">
                  Saved: <strong>{profile.resume.file_name}</strong>
                </span>
              )}
            </div>

            <div className="flex flex-wrap items-center gap-3">
              <label className="inline-flex items-center gap-2 text-xs text-slate-300 cursor-pointer">
                <input
                  type="checkbox"
                  checked={applyResumeToProfile}
                  onChange={(e) => setApplyResumeToProfile(e.target.checked)}
                  className="rounded border-slate-600 bg-navy-950 text-cyan-400"
                />
                <span>Sync detected interests to profile</span>
              </label>
              <button
                type="submit"
                disabled={uploadingResume}
                className="btn-primary text-xs py-2 px-3.5"
              >
                <Upload className="w-3.5 h-3.5" />
                {uploadingResume
                  ? "Analyzing Resume..."
                  : profile.resume?.file_name
                    ? "Replace & Analyze Resume"
                    : "Upload & Analyze Resume"}
              </button>
            </div>
          </form>

          {profile.resume && (
            <div className="mt-4 space-y-4">
              {profile.resume.summary && (
                <div className="p-3 rounded-xl bg-cyan-500/10 border border-cyan-400/25 text-xs text-cyan-100">
                  <span className="font-semibold text-cyan-300">Resume Insight: </span>
                  {profile.resume.summary}
                </div>
              )}

              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                <div className="p-3.5 rounded-xl bg-navy-900/70 border border-slate-800 space-y-2">
                  <div className="flex items-center justify-between">
                    <p className="text-xs font-semibold text-white">Detected Resume Skills</p>
                    <Link to="/assessments" className="text-[11px] text-cyan-300 hover:underline">
                      Verify via Assessment →
                    </Link>
                  </div>
                  {profile.resume.detected_skills?.length > 0 ? (
                    <div className="flex flex-wrap gap-2">
                      {profile.resume.detected_skills.map((sk) => (
                        <span
                          key={sk.skill_id}
                          className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs bg-electric-500/15 text-cyan-200 border border-electric-400/30"
                        >
                          {sk.skill_name}
                        </span>
                      ))}
                    </div>
                  ) : (
                    <p className="text-xs text-slate-400">
                      No direct skill matches detected yet. Add technical keywords to your resume or upload a detailed CV.
                    </p>
                  )}
                </div>

                <div className="p-3.5 rounded-xl bg-navy-900/70 border border-slate-800 space-y-2">
                  <p className="text-xs font-semibold text-white">Interests Extracted from Resume</p>
                  {profile.resume.detected_interests?.length > 0 ? (
                    <div className="flex flex-wrap gap-2">
                      {profile.resume.detected_interests.map((item) => (
                        <span
                          key={item}
                          className="inline-flex items-center px-2.5 py-1 rounded-full text-xs bg-cyan-500/15 text-cyan-200 border border-cyan-400/30"
                        >
                          {item}
                        </span>
                      ))}
                    </div>
                  ) : (
                    <p className="text-xs text-slate-400">No explicit interest domains detected.</p>
                  )}
                </div>
              </div>

              {profile.resume.recommended_careers?.length > 0 && (
                <div className="space-y-2">
                  <p className="text-xs font-semibold text-white flex items-center gap-1.5">
                    <Briefcase className="w-3.5 h-3.5 text-cyan-300" /> Top Career Matches Based on Your Resume
                  </p>
                  <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3">
                    {profile.resume.recommended_careers.map((car) => (
                      <Link
                        key={car.career_id}
                        to={`/skill-gaps?careerId=${car.career_id}`}
                        className="p-3 rounded-xl bg-navy-900/80 border border-slate-800 hover:border-cyan-400/50 transition block"
                      >
                        <div className="flex items-center justify-between gap-2">
                          <span className="text-[11px] text-cyan-300 truncate">{car.domain}</span>
                          <StatusBadge label={`${car.match_score}% Match`} variant="info" />
                        </div>
                        <p className="text-sm font-semibold text-white mt-1">{car.career_title}</p>
                        {car.matched_skills?.length > 0 && (
                          <p className="text-[11px] text-slate-400 mt-1 truncate">
                            Matches: {car.matched_skills.slice(0, 3).join(", ")}
                          </p>
                        )}
                      </Link>
                    ))}
                  </div>
                </div>
              )}

              {profile.resume.recommended_courses?.length > 0 && (
                <div className="space-y-2.5">
                  <div className="flex items-center justify-between gap-2">
                    <p className="text-xs font-semibold text-white flex items-center gap-1.5">
                      <BookOpen className="w-3.5 h-3.5 text-emerald-300" /> Recommended Courses, Projects &amp; Videos Based on Your Resume
                    </p>
                    <Link to="/roadmap" className="text-[11px] text-cyan-300 hover:underline">
                      Open Learning Roadmap →
                    </Link>
                  </div>
                  <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
                    {profile.resume.recommended_courses.map((course) => (
                      <div
                        key={course.resource_id}
                        className="p-3.5 rounded-xl bg-navy-900/80 border border-slate-800 flex flex-col justify-between gap-2.5"
                      >
                        <div className="space-y-1">
                          <div className="flex items-center justify-between gap-2">
                            <StatusBadge label={course.resource_type.toUpperCase()} variant="neutral" />
                            <span className="text-[11px] text-slate-400">
                              {course.difficulty} • {course.duration_hours} hrs
                            </span>
                          </div>
                          <h4 className="text-sm font-semibold text-white">{course.title}</h4>
                          <p className="text-[11px] text-slate-400">{course.provider}</p>
                          <p className="text-xs text-cyan-200/90">{course.match_reason}</p>
                        </div>
                        <div className="flex flex-wrap items-center gap-2 pt-1">
                          {course.url && (
                            <a
                              href={course.url}
                              target="_blank"
                              rel="noreferrer"
                              className="inline-flex items-center gap-1 text-xs px-2.5 py-1 rounded-lg bg-cyan-500/15 border border-cyan-400/30 text-cyan-200 hover:bg-cyan-500/25"
                            >
                              Open Course <ExternalLink className="w-3 h-3" />
                            </a>
                          )}
                          {course.youtube_url && (
                            <button
                              type="button"
                              onClick={() =>
                                setActiveVideo({
                                  title: course.title,
                                  subtitle: course.provider,
                                  youtubeUrl: course.youtube_url,
                                })
                              }
                              className="inline-flex items-center gap-1 text-xs px-2.5 py-1 rounded-lg bg-rose-500/15 border border-rose-400/30 text-rose-200 hover:bg-rose-500/25"
                            >
                              <PlayCircle className="w-3.5 h-3.5" /> Watch Video
                            </button>
                          )}
                        </div>
                      </div>
                    ))}
                  </div>
                </div>
              )}
            </div>
          )}
        </GlassCard>

      {/* Certifications, Interests, and Projects Cards */}
        <GlassCard theme="purple">
          <div className="flex flex-wrap items-center justify-between gap-2 mb-3">
            <h3 className="text-base font-semibold text-white flex items-center gap-2">
              <Award className="w-4 h-4 text-purple-300" /> Certifications
            </h3>
            <div className="flex flex-wrap items-center gap-2">
              <Link to="/certifications" className="btn-secondary text-xs py-1.5 px-3">
                Open Certifications Vault <ArrowRight className="w-3.5 h-3.5" />
              </Link>
              <button
                type="button"
                onClick={() => {
                  setCertUploadOpen((prev) => !prev);
                  setCertPickerOpen(false);
                }}
                className="btn-primary text-xs py-1.5 px-3"
              >
                <Upload className="w-3.5 h-3.5" />
                <span>{certUploadOpen ? "Close Upload" : "Upload Certificate"}</span>
              </button>
              <button
                type="button"
                onClick={() => {
                  setCertPickerOpen((prev) => !prev);
                  setCertUploadOpen(false);
                }}
                className="btn-secondary text-xs py-1.5 px-2.5"
              >
                <span>{certPickerOpen ? "Close List" : "Browse & Add"}</span>
                <ChevronDown
                  className={`w-3.5 h-3.5 transition-transform ${certPickerOpen ? "rotate-180" : ""}`}
                />
              </button>
            </div>
          </div>
          {certError && (
            <div className="mb-3 p-2.5 rounded-xl bg-rose-500/10 border border-rose-500/30 text-rose-200 text-xs">
              {certError}
            </div>
          )}
          <form onSubmit={handleAddCertification} className="flex gap-2.5">
            <input
              value={certInput}
              onFocus={() => {
                if (!certUploadOpen) setCertPickerOpen(true);
              }}
              onChange={(e) => {
                setCertInput(e.target.value);
                setCertPickerOpen(true);
              }}
              placeholder="Click to browse or type a certification..."
              className="input-field flex-1"
            />
            <button
              type="submit"
              aria-label="Add certification"
              className="w-11 h-10 rounded-xl bg-gradient-to-r from-purple-500 to-electric-500 hover:from-purple-400 hover:to-electric-400 text-white flex items-center justify-center shrink-0 shadow-glow transition"
            >
              <Plus className="w-5 h-5" />
            </button>
          </form>

          {certUploadOpen && (
            <form
              onSubmit={handleUploadCertification}
              className="mt-3 p-4 rounded-xl bg-navy-900/95 border border-purple-400/40 space-y-3"
            >
              <p className="text-xs font-semibold text-purple-200">
                Keep Your Certificate File (PDF, PNG, JPG, WEBP • max 5 MB)
              </p>
              <div className="grid sm:grid-cols-3 gap-2.5">
                <input
                  required
                  value={certUploadForm.title}
                  onChange={(e) =>
                    setCertUploadForm({ ...certUploadForm, title: e.target.value })
                  }
                  placeholder="Certification Title *"
                  className="input-field"
                />
                <input
                  value={certUploadForm.issuer}
                  onChange={(e) =>
                    setCertUploadForm({ ...certUploadForm, issuer: e.target.value })
                  }
                  placeholder="Issuer (e.g., AWS, Coursera)"
                  className="input-field"
                />
                <input
                  type="url"
                  value={certUploadForm.credential_url}
                  onChange={(e) =>
                    setCertUploadForm({ ...certUploadForm, credential_url: e.target.value })
                  }
                  placeholder="Verify URL (optional)"
                  className="input-field"
                />
              </div>
              <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
                <input
                  type="file"
                  accept=".pdf,.png,.jpg,.jpeg,.webp"
                  onChange={(e) => {
                    const f = e.target.files?.[0] || null;
                    setCertUploadForm((prev) => ({
                      ...prev,
                      file: f,
                      title: prev.title || (f ? f.name.replace(/\.[^/.]+$/, "") : ""),
                    }));
                  }}
                  className="text-xs text-slate-300 file:mr-3 file:py-1.5 file:px-3 file:rounded-lg file:border-0 file:text-xs file:font-semibold file:bg-purple-500/25 file:text-purple-100 hover:file:bg-purple-500/40"
                />
                <button type="submit" disabled={uploadingCert} className="btn-primary text-xs py-2">
                  <Upload className="w-3.5 h-3.5" />
                  {uploadingCert ? "Saving..." : "Save Certificate"}
                </button>
              </div>
            </form>
          )}

          {certPickerOpen && (
            <div className="mt-3 p-3 rounded-xl bg-navy-900/95 border border-purple-400/35 space-y-2 max-h-60 overflow-y-auto">
              <p className="text-[11px] uppercase tracking-wider text-purple-300 font-semibold">
                Select a Certification to Add (or type custom above)
              </p>
              {certCatalog
                .filter(
                  (c) =>
                    !certInput.trim() ||
                    c.title.toLowerCase().includes(certInput.toLowerCase()) ||
                    c.provider.toLowerCase().includes(certInput.toLowerCase())
                )
                .map((c) => {
                  const alreadyAdded = certifications.some(
                    (item) => item.title.toLowerCase() === c.title.toLowerCase()
                  );
                  return (
                    <div
                      key={c.title}
                      className="p-2.5 rounded-lg bg-navy-850/90 border border-slate-700/60 flex items-center justify-between gap-3"
                    >
                      <div className="min-w-0">
                        <p className="text-xs font-semibold text-white truncate">{c.title}</p>
                        <p className="text-[11px] text-slate-400">{c.provider}</p>
                      </div>
                      <div className="flex items-center gap-2 shrink-0">
                        {c.url && (
                          <a
                            href={c.url}
                            target="_blank"
                            rel="noreferrer"
                            className="p-1.5 rounded-lg text-cyan-300 hover:bg-cyan-500/15"
                            title="Open certification page"
                          >
                            <ExternalLink className="w-3.5 h-3.5" />
                          </a>
                        )}
                        <button
                          type="button"
                          disabled={alreadyAdded}
                          onClick={() =>
                            addCertificationValue(c.title, {
                              issuer: c.provider,
                              credential_url: c.url,
                            })
                          }
                          className={`px-2.5 py-1 rounded-lg text-xs font-medium transition ${
                            alreadyAdded
                              ? "bg-emerald-500/15 text-emerald-300 border border-emerald-500/30 cursor-default"
                              : "bg-purple-500/25 hover:bg-purple-500/40 text-purple-100 border border-purple-400/40"
                          }`}
                        >
                          {alreadyAdded ? "Added" : "+ Add"}
                        </button>
                      </div>
                    </div>
                  );
                })}
            </div>
          )}

          {certifications.length > 0 && (
            <div className="flex flex-wrap gap-2.5 mt-3.5">
              {certifications.map((cert, idx) => {
                const catalogMatch = certCatalog.find(
                  (c) => c.title.toLowerCase() === cert.title.toLowerCase()
                );
                const canOpen = Boolean(
                  cert.stored_file || cert.credential_url || catalogMatch?.url
                );
                return (
                  <div
                    key={`${cert.title}-${idx}`}
                    className="inline-flex items-center gap-2 px-3 py-1.5 rounded-xl text-xs font-medium bg-purple-500/15 text-purple-100 border border-purple-400/35"
                  >
                    {cert.stored_file ? (
                      <FileText className="w-3.5 h-3.5 text-emerald-300 shrink-0" />
                    ) : (
                      <Award className="w-3.5 h-3.5 text-purple-300 shrink-0" />
                    )}
                    <span>{cert.title}</span>
                    {cert.issuer && (
                      <span className="text-[11px] text-purple-300/80">• {cert.issuer}</span>
                    )}
                    {canOpen && (
                      <button
                        type="button"
                        onClick={() => openStoredCertificate(cert)}
                        className="inline-flex items-center gap-1 px-1.5 py-0.5 rounded bg-cyan-500/20 text-cyan-200 hover:bg-cyan-500/35 text-[11px]"
                        title="Open certificate"
                      >
                        Open <ExternalLink className="w-3 h-3" />
                      </button>
                    )}
                    <button
                      type="button"
                      onClick={() => handleRemoveCertification(idx)}
                      className="text-purple-300 hover:text-white"
                      aria-label={`Remove ${cert.title}`}
                    >
                      <X className="w-3.5 h-3.5" />
                    </button>
                  </div>
                );
              })}
            </div>
          )}
        </GlassCard>

        <GlassCard theme="cyan">
          <h3 className="text-base font-semibold text-white mb-3 flex items-center gap-2">
            <Sparkles className="w-4 h-4 text-cyan-300" /> Interests
          </h3>
          <form onSubmit={handleAddInterest} className="flex gap-2.5">
            <input
              value={interestInput}
              onChange={(e) => setInterestInput(e.target.value)}
              placeholder="e.g. GenAI, Cloud, React..."
              className="input-field flex-1"
            />
            <button
              type="submit"
              aria-label="Add interest"
              className="w-11 h-10 rounded-xl bg-gradient-to-r from-cyan-500 to-electric-500 hover:from-cyan-400 hover:to-electric-400 text-white flex items-center justify-center shrink-0 shadow-glow transition"
            >
              <Plus className="w-5 h-5" />
            </button>
          </form>
          {interests.length > 0 && (
            <div className="flex flex-wrap gap-2 mt-3.5">
              {interests.map((item, idx) => (
                <span
                  key={`${item}-${idx}`}
                  className="inline-flex items-center gap-2 px-3 py-1.5 rounded-full text-xs font-medium bg-cyan-500/15 text-cyan-200 border border-cyan-400/35"
                >
                  <span>{item}</span>
                  <button
                    type="button"
                    onClick={() => handleRemoveInterest(idx)}
                    className="text-cyan-300 hover:text-white"
                    aria-label={`Remove ${item}`}
                  >
                    <X className="w-3.5 h-3.5" />
                  </button>
                </span>
              ))}
            </div>
          )}
        </GlassCard>

        <GlassCard theme="emerald">
          <h3 className="text-base font-semibold text-white mb-3 flex items-center gap-2">
            <FolderGit2 className="w-4 h-4 text-emerald-300" /> Projects
          </h3>
          <form onSubmit={handleAddProject} className="flex flex-col sm:flex-row gap-2.5">
            <input
              value={projectInput.title}
              onChange={(e) => setProjectInput({ ...projectInput, title: e.target.value })}
              placeholder="Project title"
              className="input-field sm:flex-1"
            />
            <input
              value={projectInput.summary}
              onChange={(e) => setProjectInput({ ...projectInput, summary: e.target.value })}
              placeholder="Short summary"
              className="input-field sm:flex-1"
            />
            <button
              type="submit"
              aria-label="Add project"
              className="w-full sm:w-11 h-10 rounded-xl bg-gradient-to-r from-emerald-500 to-cyan-500 hover:from-emerald-400 hover:to-cyan-400 text-white flex items-center justify-center shrink-0 shadow-glow transition"
            >
              <Plus className="w-5 h-5" />
            </button>
          </form>
          {projects.length > 0 && (
            <div className="grid sm:grid-cols-2 gap-3 mt-4">
              {projects.map((proj, idx) => (
                <div
                  key={`${proj.title}-${idx}`}
                  className="p-3.5 rounded-xl bg-navy-900/75 border border-emerald-500/25 flex items-start justify-between gap-3"
                >
                  <div>
                    <p className="text-sm font-semibold text-white">{proj.title}</p>
                    {proj.summary && (
                      <p className="text-xs text-slate-300 mt-1">{proj.summary}</p>
                    )}
                  </div>
                  <button
                    type="button"
                    onClick={() => handleRemoveProject(idx)}
                    className="text-rose-400 hover:text-rose-300 p-1 shrink-0"
                    aria-label={`Remove ${proj.title}`}
                  >
                    <Trash2 className="w-4 h-4" />
                  </button>
                </div>
              ))}
            </div>
          )}
        </GlassCard>
      </div>

      <GlassCard>
        <h3 className="text-base font-semibold text-white mb-4">Academic Coursework Records</h3>
        <form onSubmit={addCourse} className="grid grid-cols-2 sm:grid-cols-6 gap-2.5 mb-5">
          <input
            required
            placeholder="Code (CS401)"
            className="input-field"
            value={newCourse.course_code}
            onChange={(e) => setNewCourse({ ...newCourse, course_code: e.target.value })}
          />
          <input
            required
            placeholder="Course Name"
            className="input-field sm:col-span-2"
            value={newCourse.course_name}
            onChange={(e) => setNewCourse({ ...newCourse, course_name: e.target.value })}
          />
          <input
            required
            placeholder="Semester"
            className="input-field"
            value={newCourse.semester}
            onChange={(e) => setNewCourse({ ...newCourse, semester: e.target.value })}
          />
          <input
            required
            type="number"
            min="0"
            max="100"
            placeholder="Score %"
            className="input-field"
            value={newCourse.score_percent}
            onChange={(e) => setNewCourse({ ...newCourse, score_percent: e.target.value })}
          />
          <button type="submit" className="btn-primary">
            <Plus className="w-4 h-4" /> Add
          </button>
        </form>

        <div className="overflow-x-auto">
          <table className="w-full text-left text-sm">
            <thead className="text-xs text-slate-400 border-b border-slate-800">
              <tr>
                <th className="py-2">Code</th>
                <th>Course</th>
                <th>Semester</th>
                <th>Grade</th>
                <th>Score</th>
                <th className="text-right">Action</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800/60">
              {profile.academic_records.map((rec) => (
                <tr key={rec.id} className="text-slate-200">
                  <td className="py-2.5 font-mono text-xs text-cyan-300">{rec.course_code}</td>
                  <td>{rec.course_name}</td>
                  <td className="text-slate-400">{rec.semester}</td>
                  <td><StatusBadge label={rec.grade} variant="info" /></td>
                  <td>{rec.score_percent}%</td>
                  <td className="text-right">
                    <button
                      onClick={() => removeCourse(rec.id)}
                      className="text-rose-400 hover:text-rose-300 p-1"
                    >
                      <Trash2 className="w-4 h-4" />
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </GlassCard>

      <YouTubeModal video={activeVideo} onClose={() => setActiveVideo(null)} />
    </div>
  );
}
