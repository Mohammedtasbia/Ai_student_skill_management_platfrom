import { useEffect, useRef, useState } from "react";
import { Link } from "react-router-dom";
import {
  AlertTriangle,
  ArrowLeft,
  ArrowRight,
  Award,
  Camera,
  CheckCircle2,
  Clock,
  Download,
  ExternalLink,
  Eye,
  Lock,
  Maximize2,
  PlayCircle,
  RotateCcw,
  ShieldAlert,
  ShieldCheck,
  Unlock,
  XCircle,
} from "lucide-react";
import { assessmentApi } from "../../api/endpoints";
import { GlassCard, StatusBadge } from "../../components/common/UIPrimitives";
import { extractApiError } from "../../utils/errorHelpers";
import { detectFaceInVideo, ensureFaceModelsLoaded } from "../../utils/faceDetector";

const MAX_PROCTOR_VIOLATIONS = 3;

export function SkillAssessment() {
  const [assessments, setAssessments] = useState([]);
  const [attempts, setAttempts] = useState([]);
  const [pendingLaunch, setPendingLaunch] = useState(null); // { assessment, moduleNumber }
  const [detectorStatus, setDetectorStatus] = useState({
    camera: "pending", // pending | granted | unavailable | denied
    fullscreen: false,
    message: "",
  });
  const [launching, setLaunching] = useState(false);

  const [activeTest, setActiveTest] = useState(null);
  const [currentIndex, setCurrentIndex] = useState(0);
  const [answers, setAnswers] = useState({});
  const [result, setResult] = useState(null);
  const [resultIndex, setResultIndex] = useState(0);
  const [submitError, setSubmitError] = useState("");
  const [pageError, setPageError] = useState("");
  const [loading, setLoading] = useState(true);

  // Live proctor / integrity detector state
  const [proctorEvents, setProctorEvents] = useState([]);
  const [proctorToast, setProctorToast] = useState("");
  const [cameraStream, setCameraStream] = useState(null);
  const [faceStatus, setFaceStatus] = useState({ ok: true, code: "initializing", reason: "Camera standby" });

  const videoRef = useRef(null);
  const canvasRef = useRef(null);
  const streamRef = useRef(null);
  const fullscreenActiveRef = useRef(false);
  const answersRef = useRef(answers);
  const activeTestRef = useRef(activeTest);
  const proctorEventsRef = useRef(proctorEvents);
  const autoSubmittedRef = useRef(false);
  const missingFaceStreakRef = useRef(0);
  const faceBaselineRef = useRef(null);

  answersRef.current = answers;
  activeTestRef.current = activeTest;
  proctorEventsRef.current = proctorEvents;

  const stopCameraAndFullscreen = () => {
    fullscreenActiveRef.current = false;
    missingFaceStreakRef.current = 0;
    faceBaselineRef.current = null;
    if (streamRef.current) {
      streamRef.current.getTracks().forEach((track) => track.stop());
      streamRef.current = null;
    }
    setCameraStream(null);
    setFaceStatus({ ok: true, code: "initializing", reason: "Camera standby" });
    if (document.fullscreenElement && document.exitFullscreen) {
      document.exitFullscreen().catch(() => {});
    }
  };

  useEffect(() => {
    if (videoRef.current && cameraStream) {
      videoRef.current.srcObject = cameraStream;
      videoRef.current.play?.().catch(() => {});
    }
  }, [cameraStream, activeTest]);

  useEffect(() => () => stopCameraAndFullscreen(), []);

  const loadAll = async () => {
    const [listRes, attRes] = await Promise.all([
      assessmentApi.list(),
      assessmentApi.myAttempts(),
    ]);
    setAssessments(listRes.data);
    setAttempts(attRes.data);
    setLoading(false);
  };

  useEffect(() => {
    loadAll();
  }, []);

  const submitAssessmentPayload = async (testObj, ansMap, eventsList, camOn) => {
    const res = await assessmentApi.submit(testObj.id, ansMap, testObj.module_number || 1, {
      proctor_violations: eventsList.length,
      proctor_events: eventsList,
      camera_enabled: camOn,
    });
    stopCameraAndFullscreen();
    setResult(res.data);
    setResultIndex(0);
    setActiveTest(null);
    setProctorEvents([]);
    setProctorToast("");
    await loadAll();
  };

  // Live integrity detector listeners while an assessment module is active
  useEffect(() => {
    if (!activeTest) return undefined;
    autoSubmittedRef.current = false;

    const recordViolation = (type, detail) => {
      if (!activeTestRef.current || autoSubmittedRef.current) return;
      const entry = { type, detail, at: new Date().toISOString() };
      const next = [...proctorEventsRef.current, entry];
      proctorEventsRef.current = next;
      setProctorEvents(next);
      setProctorToast(
        `Integrity Detector Warning (${next.length}/${MAX_PROCTOR_VIOLATIONS}): ${detail}`
      );

      if (next.length >= MAX_PROCTOR_VIOLATIONS) {
        autoSubmittedRef.current = true;
        submitAssessmentPayload(
          activeTestRef.current,
          answersRef.current,
          next,
          Boolean(streamRef.current)
        ).catch(() => {});
      }
    };

    const onVisibility = () => {
      if (document.hidden) {
        recordViolation("tab_switch", "Switched browser tab during active assessment.");
      }
    };
    const onBlur = () => {
      recordViolation("window_blur", "Moved focus outside assessment window.");
    };
    const onFullscreenChange = () => {
      if (!document.fullscreenElement && fullscreenActiveRef.current) {
        recordViolation("fullscreen_exit", "Exited fullscreen mode during assessment.");
      }
    };
    const onCopyPaste = (e) => {
      e.preventDefault();
      recordViolation("clipboard_blocked", `Attempted ${e.type} action during assessment.`);
    };
    const onContextMenu = (e) => {
      e.preventDefault();
    };

    document.addEventListener("visibilitychange", onVisibility);
    window.addEventListener("blur", onBlur);
    document.addEventListener("fullscreenchange", onFullscreenChange);
    document.addEventListener("copy", onCopyPaste);
    document.addEventListener("cut", onCopyPaste);
    document.addEventListener("paste", onCopyPaste);
    document.addEventListener("contextmenu", onContextMenu);

    return () => {
      document.removeEventListener("visibilitychange", onVisibility);
      window.removeEventListener("blur", onBlur);
      document.removeEventListener("fullscreenchange", onFullscreenChange);
      document.removeEventListener("copy", onCopyPaste);
      document.removeEventListener("cut", onCopyPaste);
      document.removeEventListener("paste", onCopyPaste);
      document.removeEventListener("contextmenu", onContextMenu);
    };
  }, [activeTest]);

  // Continuous live face presence & alignment monitoring when camera is active
  useEffect(() => {
    if (!activeTest || !cameraStream) {
      missingFaceStreakRef.current = 0;
      return undefined;
    }

    let cancelled = false;
    const checkFace = async () => {
      if (cancelled || !activeTestRef.current || autoSubmittedRef.current) return;
      const check = await detectFaceInVideo(
        videoRef.current,
        canvasRef.current,
        faceBaselineRef.current
      );
      if (cancelled) return;
      setFaceStatus(check);

      if (check.ok && check.metrics && !faceBaselineRef.current) {
        faceBaselineRef.current = check.metrics;
      }

      if (!check.ok) {
        missingFaceStreakRef.current += 1;
        // Require 2 consecutive failed checks (~2s) before logging a formal integrity warning
        if (missingFaceStreakRef.current === 2) {
          missingFaceStreakRef.current = 0;
          const entry = {
            type: check.code || "face_not_detected",
            detail: check.reason,
            at: new Date().toISOString(),
          };
          const next = [...proctorEventsRef.current, entry];
          proctorEventsRef.current = next;
          setProctorEvents(next);
          setProctorToast(
            `Face Detector Warning (${next.length}/${MAX_PROCTOR_VIOLATIONS}): ${check.reason}`
          );
          if (next.length >= MAX_PROCTOR_VIOLATIONS) {
            autoSubmittedRef.current = true;
            submitAssessmentPayload(
              activeTestRef.current,
              answersRef.current,
              next,
              Boolean(streamRef.current)
            ).catch(() => {});
          }
        }
      } else {
        missingFaceStreakRef.current = 0;
      }
    };

    const initialTimer = setTimeout(checkFace, 700);
    const intervalId = setInterval(checkFace, 1100);
    return () => {
      cancelled = true;
      clearTimeout(initialTimer);
      clearInterval(intervalId);
    };
  }, [activeTest, cameraStream]);

  const requestStartModule = (assessmentObj, moduleNumber = 1) => {
    setPageError("");
    setDetectorStatus({ camera: "pending", fullscreen: false, message: "" });
    setPendingLaunch({ assessment: assessmentObj, moduleNumber });
    ensureFaceModelsLoaded().catch(() => {});
  };

  const launchWithDetectorAccess = async (requireCamera = true) => {
    if (!pendingLaunch) return;
    setLaunching(true);
    setPageError("");
    let camGranted = false;
    let fsGranted = false;

    if (requireCamera) {
      if (navigator.mediaDevices?.getUserMedia) {
        try {
          const stream = await navigator.mediaDevices.getUserMedia({ video: true });
          streamRef.current = stream;
          setCameraStream(stream);
          camGranted = true;
          setDetectorStatus((prev) => ({
            ...prev,
            camera: "granted",
            message: "Camera proctor access granted.",
          }));
        } catch (err) {
          const isMissing = err?.name === "NotFoundError" || err?.name === "DevicesNotFoundError";
          setDetectorStatus((prev) => ({
            ...prev,
            camera: isMissing ? "unavailable" : "denied",
            message: isMissing
              ? "No webcam detected on this device. You can proceed with Browser Focus & Tab Detector."
              : "Camera permission was denied. Grant permission in browser settings or continue with Browser Focus Detector.",
          }));
          setLaunching(false);
          return;
        }
      } else {
        setDetectorStatus((prev) => ({
          ...prev,
          camera: "unavailable",
          message: "Camera API is unavailable here. Use Browser Focus & Tab Detector below.",
        }));
        setLaunching(false);
        return;
      }
    }

    if (document.documentElement?.requestFullscreen) {
      try {
        await document.documentElement.requestFullscreen();
        fsGranted = true;
      } catch {
        fsGranted = false;
      }
    }
    fullscreenActiveRef.current = fsGranted;
    setDetectorStatus((prev) => ({
      ...prev,
      camera: camGranted ? "granted" : prev.camera,
      fullscreen: fsGranted,
    }));

    try {
      const res = await assessmentApi.getDetail(
        pendingLaunch.assessment.id,
        pendingLaunch.moduleNumber
      );
      setResult(null);
      setResultIndex(0);
      setCurrentIndex(0);
      setSubmitError("");
      setAnswers({});
      setProctorEvents([]);
      setProctorToast("");
      setActiveTest(res.data);
      setPendingLaunch(null);
    } catch (err) {
      stopCameraAndFullscreen();
      setPageError(extractApiError(err, `Unable to open Module ${pendingLaunch.moduleNumber}.`));
      setPendingLaunch(null);
    } finally {
      setLaunching(false);
    }
  };

  const cancelActiveAssessment = () => {
    stopCameraAndFullscreen();
    setActiveTest(null);
    setProctorEvents([]);
    setProctorToast("");
  };

  const submitTest = async (e) => {
    e.preventDefault();
    if (!activeTest) return;
    const firstUnanswered = activeTest.questions.findIndex((q) => !answers[q.id]);
    if (firstUnanswered !== -1) {
      setCurrentIndex(firstUnanswered);
      setSubmitError(`Please answer Question ${firstUnanswered + 1} before submitting.`);
      return;
    }
    setSubmitError("");
    setPageError("");
    try {
      await submitAssessmentPayload(
        activeTest,
        answers,
        proctorEvents,
        Boolean(streamRef.current)
      );
    } catch (err) {
      setSubmitError(extractApiError(err, "Unable to submit assessment."));
    }
  };

  const handleOpenCertificate = async (assessmentId, fileName = "SkillVista_Certificate.pdf", download = false) => {
    setPageError("");
    try {
      const res = await assessmentApi.downloadCertificate(assessmentId);
      const blob = new Blob([res.data], { type: "application/pdf" });
      const url = window.URL.createObjectURL(blob);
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
    } catch (err) {
      setPageError(extractApiError(err, "Unable to load assessment certificate."));
    }
  };

  if (loading) return <div className="text-sm text-slate-400">Loading assessments...</div>;

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-xl font-bold text-white">Skill Assessments</h2>
        <p className="text-sm text-slate-400">
          Each skill includes 2 modules (10 questions each) with live Integrity Detector monitoring. Pass Module 1 (60%+) to unlock Module 2.
        </p>
      </div>

      {pageError && (
        <div className="p-3 rounded-xl bg-rose-500/10 border border-rose-400/30 text-rose-200 text-xs">
          {pageError}
        </div>
      )}

      {/* Pre-Start Proctor & Detector Access Gate */}
      {pendingLaunch && !activeTest && (
        <GlassCard theme="blue" className="border-cyan-400/50 shadow-glow space-y-4">
          <div className="flex items-start justify-between gap-3">
            <div className="flex items-start gap-3">
              <div className="w-10 h-10 rounded-xl bg-cyan-500/20 border border-cyan-400/40 flex items-center justify-center shrink-0">
                <ShieldCheck className="w-5 h-5 text-cyan-300" />
              </div>
              <div>
                <h3 className="text-base font-bold text-white">
                  Assessment Detector &amp; Access Permission
                </h3>
                <p className="text-xs text-slate-300 mt-0.5">
                  {pendingLaunch.assessment.title} • Module {pendingLaunch.moduleNumber}
                </p>
              </div>
            </div>
            <button
              type="button"
              onClick={() => setPendingLaunch(null)}
              className="btn-secondary text-xs py-1.5 px-3"
            >
              Cancel
            </button>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-3 gap-3 text-xs">
            <div className="p-3 rounded-xl bg-navy-900/80 border border-slate-800 space-y-1">
              <p className="font-semibold text-cyan-300 flex items-center gap-1.5">
                <Camera className="w-3.5 h-3.5" /> Camera &amp; Face Presence
              </p>
              <p className="text-slate-400">
                Your face must appear clearly centered in the webcam feed. Missing, covered, or multiple faces trigger warnings.
              </p>
            </div>
            <div className="p-3 rounded-xl bg-navy-900/80 border border-slate-800 space-y-1">
              <p className="font-semibold text-purple-300 flex items-center gap-1.5">
                <Eye className="w-3.5 h-3.5" /> Tab &amp; Copy Detector
              </p>
              <p className="text-slate-400">
                Detects tab switches, window focus leaves, and blocks copy/paste actions (3 warnings auto-flag).
              </p>
            </div>
            <div className="p-3 rounded-xl bg-navy-900/80 border border-slate-800 space-y-1">
              <p className="font-semibold text-emerald-300 flex items-center gap-1.5">
                <Maximize2 className="w-3.5 h-3.5" /> Fullscreen Focus Mode
              </p>
              <p className="text-slate-400">
                Enters distraction-free fullscreen assessment mode automatically when supported.
              </p>
            </div>
          </div>

          {detectorStatus.message && (
            <div className="p-3 rounded-xl bg-amber-500/10 border border-amber-400/35 text-amber-200 text-xs flex items-center gap-2">
              <AlertTriangle className="w-4 h-4 shrink-0" />
              <span>{detectorStatus.message}</span>
            </div>
          )}

          <div className="flex flex-wrap items-center gap-3">
            <button
              type="button"
              disabled={launching}
              onClick={() => launchWithDetectorAccess(true)}
              className="btn-primary text-xs py-2 px-4"
            >
              <Camera className="w-3.5 h-3.5" />
              {launching ? "Requesting Access..." : "Grant Camera & Detector Access"}
            </button>
            <button
              type="button"
              disabled={launching}
              onClick={() => launchWithDetectorAccess(false)}
              className="btn-secondary text-xs py-2 px-4"
            >
              <ShieldCheck className="w-3.5 h-3.5" />
              Start with Focus &amp; Tab Detector
            </button>
          </div>
        </GlassCard>
      )}

      {result && (
        <GlassCard theme="purple" className="border-cyan-500/40 space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div>
              <div className="flex flex-wrap items-center gap-2">
                <StatusBadge label={`Module ${result.module_number || 1}`} variant="info" />
                <StatusBadge
                  label={
                    result.integrity_status === "flagged"
                      ? `Integrity Flagged (${result.proctor_violations} warnings)`
                      : result.proctor_violations > 0
                        ? `${result.proctor_violations} Detector Warning(s)`
                        : "Proctor Clean"
                  }
                  variant={
                    result.integrity_status === "flagged"
                      ? "danger"
                      : result.proctor_violations > 0
                        ? "warning"
                        : "success"
                  }
                />
                <h3 className="text-lg font-bold text-white">
                  Result: {result.assessment_title}
                </h3>
              </div>
              <p className="text-sm text-slate-300 mt-1">
                Score: <span className="font-bold text-cyan-300">{result.score_percent}%</span>
              </p>
            </div>
            <div className="flex flex-wrap items-center gap-2">
              <StatusBadge
                label={
                  result.integrity_status === "flagged"
                    ? "FLAGGED"
                    : result.passed
                      ? "PASSED"
                      : "NEEDS PRACTICE"
                }
                variant={
                  result.integrity_status === "flagged"
                    ? "danger"
                    : result.passed
                      ? "success"
                      : "warning"
                }
              />
              {result.module_number === 1 && result.passed && result.next_module_unlocked && (
                <button
                  type="button"
                  onClick={() =>
                    requestStartModule(
                      assessments.find((item) => item.id === result.assessment_id) || {
                        id: result.assessment_id,
                        title: result.assessment_title,
                      },
                      2
                    )
                  }
                  className="btn-primary text-xs py-1.5 px-3"
                >
                  <Unlock className="w-3.5 h-3.5" /> Start Module 2 Now <ArrowRight className="w-3.5 h-3.5" />
                </button>
              )}
              {!result.passed && (
                <button
                  type="button"
                  onClick={() =>
                    requestStartModule(
                      assessments.find((item) => item.id === result.assessment_id) || {
                        id: result.assessment_id,
                        title: result.assessment_title,
                      },
                      result.module_number || 1
                    )
                  }
                  className="btn-secondary text-xs py-1.5 px-3"
                >
                  <RotateCcw className="w-3.5 h-3.5" /> Retake Module {result.module_number || 1}
                </button>
              )}
            </div>
          </div>

          {result.integrity_status === "flagged" && (
            <div className="p-3 rounded-xl bg-rose-500/15 border border-rose-400/40 text-rose-200 text-xs flex items-center gap-2">
              <ShieldAlert className="w-4 h-4 shrink-0" />
              <span>
                This attempt was flagged after reaching {result.proctor_violations} integrity detector violations (tab switching/focus loss/copy attempts). Please retake the module cleanly without leaving the exam window.
              </span>
            </div>
          )}

          {result.module_number === 1 && !result.certificate && result.integrity_status !== "flagged" && (
            <div
              className={`p-3 rounded-xl border text-xs ${
                result.passed && result.next_module_unlocked
                  ? "bg-emerald-500/10 border-emerald-400/30 text-emerald-200"
                  : "bg-amber-500/10 border-amber-400/30 text-amber-200"
              }`}
            >
              {result.passed && result.next_module_unlocked
                ? "Module 1 passed! Module 2 (10 advanced questions) is now unlocked — pass Module 2 to earn your verified PDF certificate."
                : "Module 2 remains locked until you score at least 60% in Module 1."}
            </div>
          )}

          {result.certificate && (
            <div className="p-4 rounded-xl bg-gradient-to-r from-emerald-500/15 via-cyan-500/10 to-purple-500/15 border border-emerald-400/40 flex flex-col sm:flex-row sm:items-center justify-between gap-3">
              <div className="flex items-start gap-3">
                <Award className="w-6 h-6 text-emerald-300 shrink-0 mt-0.5" />
                <div>
                  <p className="text-sm font-bold text-white">{result.certificate.title}</p>
                  <p className="text-[11px] text-amber-200 font-semibold">
                    {result.certificate.issuer || "SKILLVISTA AI – ASSESSMENT BOARD"}
                  </p>
                  <p className="text-xs text-emerald-200">
                    Certificate ID: <span className="font-mono">{result.certificate.certificate_id}</span> • Verified Score: {result.certificate.score_percent}% • Saved to your Certifications Vault
                  </p>
                </div>
              </div>
              <div className="flex flex-wrap items-center gap-2 shrink-0">
                <button
                  type="button"
                  onClick={() => handleOpenCertificate(result.assessment_id, result.certificate.file_name, false)}
                  className="btn-secondary text-xs py-1.5 px-3"
                >
                  View PDF <ExternalLink className="w-3.5 h-3.5" />
                </button>
                <button
                  type="button"
                  onClick={() => handleOpenCertificate(result.assessment_id, result.certificate.file_name, true)}
                  className="btn-primary text-xs py-1.5 px-3"
                >
                  <Download className="w-3.5 h-3.5" /> Download Certificate
                </button>
                <Link
                  to={`/verify/${encodeURIComponent(result.certificate.certificate_id)}`}
                  className="btn-secondary text-xs py-1.5 px-3"
                >
                  Verify QR Link
                </Link>
                <Link to="/certifications" className="text-xs text-cyan-300 hover:underline px-1">
                  Certifications Vault →
                </Link>
              </div>
            </div>
          )}

          {result.question_results?.length > 0 && (() => {
            const qr = result.question_results[resultIndex] || result.question_results[0];
            return (
              <div className="space-y-3">
                <div className="flex items-center justify-between text-xs text-slate-400">
                  <span>
                    Review Slide {resultIndex + 1} of {result.question_results.length}
                  </span>
                  <div className="flex gap-1.5">
                    {result.question_results.map((item, i) => (
                      <button
                        key={item.question_id}
                        type="button"
                        onClick={() => setResultIndex(i)}
                        className={`w-7 h-7 rounded-lg text-xs font-semibold border transition ${
                          i === resultIndex
                            ? "ring-2 ring-cyan-400 border-white text-white"
                            : "border-transparent"
                        } ${
                          item.is_correct
                            ? "bg-emerald-500/25 text-emerald-200"
                            : "bg-rose-500/25 text-rose-200"
                        }`}
                      >
                        {i + 1}
                      </button>
                    ))}
                  </div>
                </div>

                <div className="p-4 rounded-xl bg-navy-900/80 border border-slate-700/70 text-sm space-y-2">
                  <div className="flex items-start gap-2.5">
                    {qr.is_correct ? (
                      <CheckCircle2 className="w-5 h-5 text-emerald-400 shrink-0 mt-0.5" />
                    ) : (
                      <XCircle className="w-5 h-5 text-rose-400 shrink-0 mt-0.5" />
                    )}
                    <p className="text-slate-100 font-medium">
                      {resultIndex + 1}. {qr.question_text}
                    </p>
                  </div>
                  <p className="text-xs text-slate-300 pl-7">
                    Your answer:{" "}
                    <span className={qr.is_correct ? "text-emerald-300 font-semibold" : "text-rose-300 font-semibold"}>
                      {qr.selected_answer || "None"}
                    </span>{" "}
                    • Correct: <span className="text-cyan-300 font-semibold">{qr.correct_answer}</span>
                  </p>
                  {qr.explanation && (
                    <p className="text-xs text-cyan-200/85 pl-7">{qr.explanation}</p>
                  )}
                </div>

                <div className="flex justify-between">
                  <button
                    type="button"
                    disabled={resultIndex === 0}
                    onClick={() => setResultIndex((i) => Math.max(0, i - 1))}
                    className="btn-secondary text-xs py-1.5 disabled:opacity-40"
                  >
                    <ArrowLeft className="w-3.5 h-3.5" /> Previous
                  </button>
                  <button
                    type="button"
                    disabled={resultIndex >= result.question_results.length - 1}
                    onClick={() =>
                      setResultIndex((i) => Math.min(result.question_results.length - 1, i + 1))
                    }
                    className="btn-secondary text-xs py-1.5 disabled:opacity-40"
                  >
                    Next <ArrowRight className="w-3.5 h-3.5" />
                  </button>
                </div>
              </div>
            );
          })()}
        </GlassCard>
      )}

      {activeTest ? (() => {
        const total = activeTest.questions.length;
        const q = activeTest.questions[currentIndex] || activeTest.questions[0];
        const answeredCount = activeTest.questions.filter((item) => Boolean(answers[item.id])).length;
        const progressPct = total > 0 ? Math.round(((currentIndex + 1) / total) * 100) : 0;

        return (
          <GlassCard theme="blue" className="border-cyan-400/40 space-y-5">
            <div className="flex flex-wrap items-center justify-between gap-3">
              <div>
                <div className="flex flex-wrap items-center gap-2 mb-1">
                  <StatusBadge
                    label={`Module ${activeTest.module_number || 1} of ${activeTest.total_modules || 1}`}
                    variant="info"
                  />
                  <span className="text-xs text-cyan-300 font-medium">{activeTest.module_title}</span>
                </div>
                <h3 className="text-lg font-bold text-white">{activeTest.title}</h3>
                <p className="text-xs text-slate-300">
                  {activeTest.skill_name} • Question {currentIndex + 1} of {total} •{" "}
                  {answeredCount}/{total} answered • {activeTest.duration_minutes} mins
                </p>
              </div>

              <div className="flex items-center gap-3">
                {cameraStream && (
                  <div className="relative w-32 h-24 rounded-xl overflow-hidden border-2 bg-black shrink-0 transition-colors"
                    style={{
                      borderColor: faceStatus.ok ? "rgba(52, 211, 153, 0.75)" : "rgba(251, 113, 133, 0.9)",
                    }}
                  >
                    <video
                      ref={videoRef}
                      autoPlay
                      muted
                      playsInline
                      className="w-full h-full object-cover"
                    />
                    <canvas ref={canvasRef} className="hidden" />
                    {/* Subtle centered face guide oval */}
                    <div className="pointer-events-none absolute inset-0 flex items-center justify-center">
                      <div
                        className={`w-12 h-16 rounded-full border border-dashed ${
                          faceStatus.ok ? "border-emerald-300/60" : "border-rose-400/90"
                        }`}
                      />
                    </div>
                    <div
                      className={`absolute bottom-0 inset-x-0 px-1.5 py-0.5 text-[10px] font-semibold text-center truncate ${
                        faceStatus.ok
                          ? "bg-emerald-950/85 text-emerald-200"
                          : "bg-rose-950/90 text-rose-200"
                      }`}
                    >
                      {faceStatus.ok ? "Face Verified" : "Face Warning!"}
                    </div>
                  </div>
                )}
                <div className="flex flex-col items-end gap-1">
                  <span
                    className={`inline-flex items-center gap-1.5 text-[11px] font-semibold px-2.5 py-1 rounded-full border ${
                      proctorEvents.length === 0 && faceStatus.ok
                        ? "bg-emerald-500/15 border-emerald-400/35 text-emerald-200"
                        : "bg-amber-500/15 border-amber-400/40 text-amber-200"
                    }`}
                  >
                    <ShieldCheck className="w-3.5 h-3.5" />
                    Detector Active • Warnings {proctorEvents.length}/{MAX_PROCTOR_VIOLATIONS}
                  </span>
                  {cameraStream && !faceStatus.ok && (
                    <span className="text-[11px] text-rose-300 max-w-[210px] text-right">
                      {faceStatus.reason}
                    </span>
                  )}
                  <button type="button" onClick={cancelActiveAssessment} className="btn-secondary text-xs py-1 px-2.5">
                    Cancel
                  </button>
                </div>
              </div>
            </div>

            {proctorToast && (
              <div className="p-3 rounded-xl bg-rose-500/15 border border-rose-400/40 text-rose-200 text-xs flex items-center gap-2">
                <ShieldAlert className="w-4 h-4 shrink-0" />
                <span>{proctorToast}</span>
              </div>
            )}

            <div className="space-y-2">
              <div className="h-2 w-full rounded-full bg-navy-950 overflow-hidden border border-slate-800">
                <div
                  className="h-full rounded-full bg-gradient-to-r from-electric-500 via-purple-500 to-cyan-400 transition-all duration-300"
                  style={{ width: `${progressPct}%` }}
                />
              </div>
              <p className="text-[11px] text-slate-400">
                Complete the current question to unlock the next one. Stay on this tab until submission.
              </p>
            </div>

            {submitError && (
              <div className="p-3 rounded-xl bg-amber-500/10 border border-amber-400/35 text-amber-200 text-xs">
                {submitError}
              </div>
            )}

            <form onSubmit={submitTest} className="space-y-5">
              {q && (
                <div className="p-5 rounded-2xl bg-navy-900/85 border border-indigo-400/25 space-y-4 select-none">
                  <p className="text-base font-semibold text-white">
                    {currentIndex + 1}. {q.question_text}
                  </p>
                  <div className="grid sm:grid-cols-2 gap-3">
                    {q.options.map((opt) => (
                      <label
                        key={opt}
                        className={`p-3.5 rounded-xl border text-sm cursor-pointer transition flex items-center gap-3 ${
                          answers[q.id] === opt
                            ? "bg-electric-500/25 border-cyan-400 text-white shadow-glow"
                            : "bg-navy-850/90 border-slate-700/60 text-slate-300 hover:border-cyan-400/40"
                        }`}
                      >
                        <input
                          type="radio"
                          name={q.id}
                          value={opt}
                          checked={answers[q.id] === opt}
                          onChange={() => {
                            setAnswers({ ...answers, [q.id]: opt });
                            setSubmitError("");
                          }}
                          className="accent-cyan-400"
                        />
                        <span>{opt}</span>
                      </label>
                    ))}
                  </div>
                </div>
              )}

              <div className="flex items-center justify-between gap-3 pt-1">
                <button
                  type="button"
                  disabled={currentIndex === 0}
                  onClick={() => setCurrentIndex((i) => Math.max(0, i - 1))}
                  className="btn-secondary text-xs disabled:opacity-40"
                >
                  <ArrowLeft className="w-4 h-4" /> Previous
                </button>

                {currentIndex < total - 1 ? (
                  <button
                    type="button"
                    disabled={!q || !answers[q.id]}
                    onClick={() => {
                      if (!q || !answers[q.id]) {
                        setSubmitError("Please select an answer before moving to the next question.");
                        return;
                      }
                      setSubmitError("");
                      setCurrentIndex((i) => Math.min(total - 1, i + 1));
                    }}
                    className="btn-primary text-xs"
                  >
                    Next Question <ArrowRight className="w-4 h-4" />
                  </button>
                ) : (
                  <button
                    type="submit"
                    disabled={!q || !answers[q.id]}
                    className="btn-primary text-xs"
                  >
                    Submit Module {activeTest.module_number || 1} <CheckCircle2 className="w-4 h-4" />
                  </button>
                )}
              </div>
            </form>
          </GlassCard>
        );
      })() : (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
          {assessments.map((a) => (
            <GlassCard key={a.id} hover className="flex flex-col justify-between space-y-4">
              <div>
                <div className="flex items-center justify-between gap-2 mb-2">
                  <div className="flex items-center gap-1.5">
                    <StatusBadge label={a.skill_name} variant="info" />
                    {a.certificate_earned && <StatusBadge label="Certified" variant="success" />}
                  </div>
                  <span className="text-xs text-slate-400 flex items-center gap-1 capitalize">
                    <Clock className="w-3.5 h-3.5" /> {a.duration_minutes}m • {a.difficulty}
                  </span>
                </div>
                <h3 className="text-base font-semibold text-white">{a.title}</h3>
                <p className="text-xs text-slate-400 mt-1.5">{a.description}</p>
              </div>

              {/* 2-Module Progression Controls */}
              <div className="space-y-2.5 pt-3 border-t border-slate-800">
                <div className="p-2.5 rounded-xl bg-navy-900/75 border border-slate-800 flex items-center justify-between gap-2">
                  <div className="min-w-0">
                    <div className="flex items-center gap-1.5">
                      <span className="text-xs font-semibold text-white">Module 1</span>
                      <span className="text-[11px] text-slate-400">
                        • {a.module_1_question_count ?? a.question_count} Qs
                      </span>
                    </div>
                    <p className="text-[11px] text-slate-400">
                      {a.module_1_passed
                        ? `Passed (Best ${a.module_1_best_score}%)`
                        : a.module_1_best_score !== null && a.module_1_best_score !== undefined
                          ? `Best ${a.module_1_best_score}% • Need ${Math.round(a.passing_score)}%`
                          : `Core Foundations • Pass ${Math.round(a.passing_score)}%+`}
                    </p>
                  </div>
                  <button
                    type="button"
                    onClick={() => requestStartModule(a, 1)}
                    className="btn-primary text-xs py-1.5 px-3 shrink-0"
                  >
                    <PlayCircle className="w-3.5 h-3.5" />
                    {a.module_1_passed ? "Retake" : "Start"}
                  </button>
                </div>

                {a.module_2_question_count > 0 && (
                  <div
                    className={`p-2.5 rounded-xl border flex items-center justify-between gap-2 ${
                      a.module_2_unlocked
                        ? "bg-navy-900/75 border-cyan-500/30"
                        : "bg-navy-950/60 border-slate-800/70 opacity-85"
                    }`}
                  >
                    <div className="min-w-0">
                      <div className="flex items-center gap-1.5">
                        {a.module_2_unlocked ? (
                          <Unlock className="w-3 h-3 text-cyan-400 shrink-0" />
                        ) : (
                          <Lock className="w-3 h-3 text-amber-400 shrink-0" />
                        )}
                        <span className="text-xs font-semibold text-white">Module 2</span>
                        <span className="text-[11px] text-slate-400">
                          • {a.module_2_question_count} Qs
                        </span>
                      </div>
                      <p className="text-[11px] text-slate-400">
                        {!a.module_2_unlocked
                          ? `Pass Module 1 (${Math.round(a.passing_score)}%+) to unlock`
                          : a.module_2_passed
                            ? `Passed (Best ${a.module_2_best_score}%)`
                            : a.module_2_best_score !== null && a.module_2_best_score !== undefined
                              ? `Unlocked • Best ${a.module_2_best_score}%`
                              : "Unlocked • Applied Mastery"}
                      </p>
                    </div>
                    {a.module_2_unlocked ? (
                      <button
                        type="button"
                        onClick={() => requestStartModule(a, 2)}
                        className="btn-primary text-xs py-1.5 px-3 shrink-0"
                      >
                        <PlayCircle className="w-3.5 h-3.5" />
                        {a.module_2_passed ? "Retake" : "Start"}
                      </button>
                    ) : (
                      <span className="inline-flex items-center gap-1 px-2.5 py-1.5 rounded-xl bg-slate-800/80 border border-slate-700 text-[11px] text-slate-400 shrink-0">
                        <Lock className="w-3 h-3" /> Locked
                      </span>
                    )}
                  </div>
                )}

                {a.certificate_earned && (
                  <button
                    type="button"
                    onClick={() =>
                      handleOpenCertificate(
                        a.id,
                        `SkillVista_${a.skill_name.replace(/[^A-Za-z0-9._-]/g, "_")}_Certificate.pdf`,
                        true
                      )
                    }
                    className="w-full py-2 px-3 rounded-xl bg-emerald-500/15 border border-emerald-400/35 text-emerald-200 hover:bg-emerald-500/25 text-xs font-medium inline-flex items-center justify-center gap-1.5 transition"
                  >
                    <Award className="w-3.5 h-3.5" />
                    Download Verified Certificate
                    <Download className="w-3.5 h-3.5" />
                  </button>
                )}
              </div>
            </GlassCard>
          ))}
        </div>
      )}

      <GlassCard>
        <h3 className="text-base font-semibold text-white mb-3">Past Assessment Attempts</h3>
        {attempts.length === 0 ? (
          <p className="text-sm text-slate-400">No attempts recorded yet.</p>
        ) : (
          <div className="space-y-2">
            {attempts.map((att) => (
              <div
                key={att.id}
                className="p-3 rounded-xl bg-navy-900/70 border border-slate-800 flex items-center justify-between text-sm"
              >
                <div>
                  <div className="flex flex-wrap items-center gap-2">
                    <StatusBadge label={`Module ${att.module_number || 1}`} variant="neutral" />
                    {att.integrity_status === "flagged" && (
                      <StatusBadge label={`Flagged (${att.proctor_violations})`} variant="danger" />
                    )}
                    <p className="text-white font-medium">{att.assessment_title}</p>
                  </div>
                  <p className="text-xs text-slate-400 mt-0.5">
                    {att.skill_name} • {new Date(att.completed_at).toLocaleString()}
                  </p>
                </div>
                <div className="flex items-center gap-3">
                  <span className="font-bold text-cyan-300">{att.score_percent}%</span>
                  <StatusBadge
                    label={
                      att.integrity_status === "flagged"
                        ? "Flagged"
                        : att.passed
                          ? "Passed"
                          : "Retry"
                    }
                    variant={
                      att.integrity_status === "flagged"
                        ? "danger"
                        : att.passed
                          ? "success"
                          : "warning"
                    }
                  />
                </div>
              </div>
            ))}
          </div>
        )}
      </GlassCard>
    </div>
  );
}
