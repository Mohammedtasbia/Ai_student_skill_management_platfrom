import { useEffect, useRef, useState } from "react";
import { Link } from "react-router-dom";
import { AlertTriangle, ArrowRight, Bot, Briefcase, CheckCircle2, Compass, Loader2, Sparkles } from "lucide-react";
import { aiApi, studentApi } from "../../api/endpoints";
import { SkillRadarChart } from "../../components/charts/SkillCharts";
import { GlassCard, StatusBadge } from "../../components/common/UIPrimitives";
import { extractApiError } from "../../utils/errorHelpers";

export function SkillAnalysis() {
  const [profile, setProfile] = useState(null);
  const [run, setRun] = useState(null);
  const [loading, setLoading] = useState(true);
  const [running, setRunning] = useState(false);
  const [error, setError] = useState("");
  const autoTriggeredRef = useRef(false);

  const triggerAnalysis = async () => {
    setError("");
    setRunning(true);
    try {
      const res = await aiApi.analyze();
      setRun(res.data);
    } catch (err) {
      setError(
        extractApiError(
          err,
          "AI analysis could not be completed. Make sure you are signed in as a student and try again."
        )
      );
    } finally {
      setRunning(false);
    }
  };

  const load = async () => {
    setLoading(true);
    setError("");
    let loadedProfile = null;
    try {
      const pRes = await studentApi.getProfile();
      loadedProfile = pRes.data;
      setProfile(loadedProfile);
    } catch (err) {
      setError(extractApiError(err, "Unable to load your student skill profile."));
      setLoading(false);
      return;
    }
    let existingRun = null;
    try {
      const aiRes = await aiApi.latest();
      existingRun = aiRes.data;
      setRun(existingRun);
    } catch {
      setRun(null);
    }
    setLoading(false);

    if (!existingRun && !autoTriggeredRef.current && (loadedProfile?.skills?.length || 0) > 0) {
      autoTriggeredRef.current = true;
      await triggerAnalysis();
    }
  };

  useEffect(() => {
    load();
  }, []);

  if (loading) return <div className="text-sm text-slate-400">Loading AI Skill Analysis...</div>;

  const analysis = run?.skill_analysis_output;
  const careerRec = run?.career_rec_output;
  const learningPlan = run?.learning_plan_output;

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h2 className="text-xl font-bold text-white">AI Skill Analysis</h2>
          <p className="text-sm text-slate-400">
            LangGraph multi-agent evaluation of your verified skills, assessments, and academics.
          </p>
        </div>
        <button onClick={triggerAnalysis} disabled={running} className="btn-primary">
          {running ? <Loader2 className="w-4 h-4 animate-spin" /> : <Sparkles className="w-4 h-4" />}
          {running ? "Analyzing with LangGraph..." : "Run Fresh AI Analysis"}
        </button>
      </div>

      {error && (
        <div className="p-3 rounded-xl bg-rose-500/10 border border-rose-400/30 text-rose-200 text-xs flex items-center gap-2">
          <AlertTriangle className="w-4 h-4 shrink-0" />
          <span>{error}</span>
        </div>
      )}

      {running && (
        <div className="p-3.5 rounded-xl bg-cyan-500/10 border border-cyan-400/30 text-cyan-100 text-xs flex items-center gap-3">
          <Loader2 className="w-4 h-4 animate-spin text-cyan-400 shrink-0" />
          <span>
            Running 4 LangGraph AI agents (Skill Analysis, Career Fit, Skill Gaps &amp; Learning Plan) on your verified profile. Please keep this page open — this typically takes 20–60 seconds.
          </span>
        </div>
      )}

      {!running && run?.status === "completed_with_fallback" && (
        <div className="p-3 rounded-xl bg-amber-500/10 border border-amber-400/30 text-amber-200 text-xs flex items-center gap-2">
          <AlertTriangle className="w-4 h-4 shrink-0" />
          <span>
            Local Ollama returned partial structured output; deterministic grounded recommendations fill any fallback step ({run.error_message}).
          </span>
        </div>
      )}

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-5">
        <GlassCard className="lg:col-span-5">
          <h3 className="text-base font-semibold text-white mb-2">Skill Radar</h3>
          <SkillRadarChart skills={profile?.skills || []} />
        </GlassCard>

        <GlassCard className="lg:col-span-7 space-y-4">
          <div className="flex items-center justify-between">
            <h3 className="text-base font-semibold text-white flex items-center gap-2">
              <Bot className="w-5 h-5 text-cyan-400" />
              Skill Analysis Agent Summary
            </h3>
            {analysis?.overall_readiness_label && (
              <StatusBadge label={analysis.overall_readiness_label} variant="info" />
            )}
          </div>
          {analysis ? (
            <>
              <p className="text-sm text-slate-200 leading-relaxed">{analysis.executive_summary}</p>
              <div className="p-3 rounded-xl bg-navy-900/70 border border-slate-800 text-xs text-cyan-200">
                <strong>Academic Alignment:</strong> {analysis.academic_alignment_note}
              </div>
              <div className="grid sm:grid-cols-2 gap-4 pt-2">
                <div>
                  <h4 className="text-xs font-semibold uppercase tracking-wider text-emerald-300 mb-2">
                    Top Strengths
                  </h4>
                  <div className="space-y-2">
                    {analysis.top_strengths?.length > 0 ? (
                      analysis.top_strengths.map((s) => (
                        <div key={s.skill_id} className="p-2.5 rounded-xl bg-emerald-500/10 border border-emerald-500/20 text-xs">
                          <div className="flex justify-between font-semibold text-white">
                            <span>{s.skill_name}</span>
                            <span className="text-emerald-300">{s.score}%</span>
                          </div>
                          <p className="text-slate-300 mt-1">{s.observation}</p>
                        </div>
                      ))
                    ) : (
                      <p className="text-xs text-slate-400">
                        Pass an assessment at 50%+ to highlight verified strengths here.
                      </p>
                    )}
                  </div>
                </div>
                <div>
                  <h4 className="text-xs font-semibold uppercase tracking-wider text-amber-300 mb-2">
                    Focus Areas
                  </h4>
                  <div className="space-y-2">
                    {analysis.weak_areas?.length > 0 ? (
                      analysis.weak_areas.map((w) => (
                        <div key={w.skill_id} className="p-2.5 rounded-xl bg-amber-500/10 border border-amber-500/20 text-xs">
                          <div className="flex justify-between font-semibold text-white">
                            <span>{w.skill_name}</span>
                            <span className="text-amber-300">{w.score}%</span>
                          </div>
                          <p className="text-slate-300 mt-1">{w.observation}</p>
                        </div>
                      ))
                    ) : (
                      <p className="text-xs text-slate-400">
                        All recorded skills meet baseline proficiency.
                      </p>
                    )}
                  </div>
                </div>
              </div>
            </>
          ) : running ? (
            <div className="py-10 text-center text-sm text-cyan-200 space-y-2">
              <Loader2 className="w-6 h-6 animate-spin text-cyan-400 mx-auto" />
              <p>Generating your personalized AI Skill Analysis and Career Recommendations...</p>
            </div>
          ) : (
            <div className="py-10 text-center text-sm text-slate-400 space-y-3">
              <p>
                {(profile?.skills?.length || 0) === 0
                  ? "Add skills in your Student Profile or pass a Skill Assessment first so the AI agents can evaluate your competency."
                  : 'No analysis run yet. Click "Run Fresh AI Analysis" to evaluate your skill profile.'}
              </p>
              <div className="flex justify-center gap-3">
                <Link to="/assessments" className="btn-secondary text-xs">
                  Take Skill Assessment
                </Link>
                <button onClick={triggerAnalysis} disabled={running} className="btn-primary text-xs">
                  <Sparkles className="w-3.5 h-3.5" /> Run Fresh AI Analysis
                </button>
              </div>
            </div>
          )}
        </GlassCard>
      </div>

      {careerRec?.recommended_careers?.length > 0 && (
        <GlassCard className="border-cyan-500/25">
          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2 mb-4">
            <h3 className="text-base font-semibold text-white flex items-center gap-2">
              <Briefcase className="w-4 h-4 text-cyan-400" />
              AI Career Recommendations
            </h3>
            <Link to="/careers" className="text-xs text-cyan-300 hover:underline flex items-center gap-1">
              Explore All Career Matches <ArrowRight className="w-3.5 h-3.5" />
            </Link>
          </div>
          <div className="grid md:grid-cols-3 gap-3">
            {careerRec.recommended_careers.slice(0, 3).map((rec) => (
              <div
                key={rec.career_id}
                className={`p-3.5 rounded-xl bg-navy-900/75 border space-y-1.5 ${
                  rec.career_id === careerRec.primary_recommendation_id
                    ? "border-cyan-400/50"
                    : "border-slate-800"
                }`}
              >
                <div className="flex items-center justify-between gap-2">
                  <span className="text-sm font-semibold text-white">{rec.career_title}</span>
                  <StatusBadge label={`${rec.match_percent}%`} variant="info" />
                </div>
                <p className="text-xs text-slate-300">{rec.fit_rationale}</p>
                <p className="text-[11px] text-cyan-300">Next Milestone: {rec.next_milestone}</p>
              </div>
            ))}
          </div>
        </GlassCard>
      )}

      {learningPlan?.roadmap_steps?.length > 0 && (
        <GlassCard>
          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2 mb-3">
            <div>
              <h3 className="text-base font-semibold text-white flex items-center gap-2">
                <Compass className="w-4 h-4 text-cyan-400" />
                {learningPlan.roadmap_title || "AI Personalized Study Plan"}
              </h3>
              <p className="text-xs text-slate-400">{learningPlan.study_strategy_tip}</p>
            </div>
            <Link to="/roadmap" className="btn-secondary text-xs shrink-0">
              Open Full Roadmap &amp; Videos <ArrowRight className="w-3.5 h-3.5" />
            </Link>
          </div>
          <div className="grid md:grid-cols-2 gap-3">
            {learningPlan.roadmap_steps.slice(0, 4).map((step) => (
              <div key={`${step.week_number}-${step.resource_id}`} className="p-3 rounded-xl bg-navy-900/70 border border-slate-800 text-xs space-y-1">
                <div className="flex items-center justify-between">
                  <span className="text-cyan-300 font-semibold">Week {step.week_number}</span>
                  <StatusBadge label={step.resource_type} variant="neutral" />
                </div>
                <p className="font-semibold text-white">{step.resource_title}</p>
                <p className="text-slate-400">{step.rationale}</p>
              </div>
            ))}
          </div>
        </GlassCard>
      )}

      <GlassCard>
        <h3 className="text-base font-semibold text-white mb-4">All Recorded Skills</h3>
        <div className="grid sm:grid-cols-2 lg:grid-cols-3 gap-3">
          {profile?.skills.map((sk) => (
            <div key={sk.skill_id} className="p-3 rounded-xl bg-navy-900/70 border border-slate-800">
              <div className="flex justify-between items-center mb-1.5">
                <span className="text-sm font-medium text-white">{sk.skill_name}</span>
                <span className="text-sm font-bold text-cyan-300">{sk.combined_score}%</span>
              </div>
              <div className="flex items-center justify-between text-[11px] text-slate-400">
                <span>{sk.category}</span>
                <span className="flex items-center gap-1 capitalize">
                  <CheckCircle2 className="w-3 h-3 text-cyan-400" /> {sk.source}
                </span>
              </div>
            </div>
          ))}
        </div>
      </GlassCard>
    </div>
  );
}
