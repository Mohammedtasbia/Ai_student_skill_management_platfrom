import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  ArrowRight,
  Award,
  BarChart2,
  BookOpen,
  Bot,
  Briefcase,
  CalendarClock,
  Clock,
  Compass,
  Sparkles,
  Target,
  Trophy,
} from "lucide-react";
import { accountabilityApi, aiApi, studentApi } from "../../api/endpoints";
import { SkillDonutChart, SkillRadarChart } from "../../components/charts/SkillCharts";
import {
  DemoDataBanner,
  GlassCard,
  MetricCard,
  StatusBadge,
} from "../../components/common/UIPrimitives";
import { extractApiError } from "../../utils/errorHelpers";

export function StudentDashboard() {
  const [data, setData] = useState(null);
  const [accountability, setAccountability] = useState(null);
  const [loading, setLoading] = useState(true);
  const [analyzing, setAnalyzing] = useState(false);
  const [error, setError] = useState("");

  const fetchDashboard = async () => {
    try {
      const res = await studentApi.getDashboard();
      setData(res.data);
      try {
        const accRes = await accountabilityApi.getDashboard();
        if (accRes?.data) {
          setAccountability(accRes.data);
        }
      } catch {
        // Accountability snapshot is optional on home dashboard
      }
    } catch (err) {
      setError(extractApiError(err, "Failed to load dashboard."));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchDashboard();
  }, []);

  const handleRunAI = async () => {
    setAnalyzing(true);
    try {
      await aiApi.analyze();
      await fetchDashboard();
    } catch (err) {
      setError(extractApiError(err, "AI analysis failed."));
    } finally {
      setAnalyzing(false);
    }
  };

  if (loading) {
    return <div className="text-slate-300 text-sm py-12 text-center">Loading dashboard...</div>;
  }
  if (error || !data) {
    return (
      <div className="p-4 rounded-xl bg-rose-500/10 border border-rose-500/30 text-rose-200 text-sm">
        {error || "Unable to display dashboard."}
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <DemoDataBanner isDemo={data.is_demo} />

      {/* Hero Welcome Banner */}
      <div className="relative overflow-hidden rounded-2xl p-6 bg-gradient-to-r from-electric-600/35 via-purple-600/30 to-cyan-500/25 border border-cyan-400/40 shadow-glow">
        <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
          <div>
            <span className="inline-flex items-center gap-1.5 px-2.5 py-0.5 rounded-full text-[11px] font-semibold bg-white/10 text-cyan-200 border border-cyan-300/30 mb-2">
              <Sparkles className="w-3 h-3 text-cyan-300" /> AI Student Skill Management Hub
            </span>
            <h2 className="text-2xl font-bold text-white">
              Welcome Back, {data.student_name}!
            </h2>
            <p className="text-sm text-cyan-100/85 mt-1">
              Target Career: <span className="font-semibold text-white">{data.career_goal || "Explore Career Matches"}</span> — Your AI-powered learning journey continues here.
            </p>
          </div>
          <button onClick={handleRunAI} disabled={analyzing} className="btn-primary shrink-0">
            <Sparkles className="w-4 h-4" />
            {analyzing ? "Running 4 AI Agents..." : "Run AI Skill Analysis"}
          </button>
        </div>
      </div>

      {/* 4 KPI Metric Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-4 gap-4">
        <MetricCard
          title="Overall Skill Score"
          value={`${data.overall_skill_score}%`}
          subtitle={`${data.skills_breakdown.length} tracked skills`}
          icon={BarChart2}
          accent="blue"
        />
        <MetricCard
          title="Assessments Completed"
          value={data.completed_assessments}
          subtitle="Verified skill evaluations"
          icon={BookOpen}
          accent="purple"
        />
        <MetricCard
          title="Learning Goals"
          value={data.active_goals}
          subtitle="Active milestones"
          icon={Target}
          accent="cyan"
        />
        <MetricCard
          title="Roadmap Progress"
          value={`${data.roadmap_progress_percent}%`}
          subtitle="Current plan completion"
          icon={Trophy}
          accent="amber"
        />
      </div>

      {/* Skill Analysis + Radar + AI Insights */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-5">
        <GlassCard theme="blue" className="lg:col-span-4 flex flex-col justify-between">
          <div>
            <h3 className="text-base font-semibold text-white mb-4">Skill Proficiency</h3>
            <div className="flex flex-col sm:flex-row items-center gap-4">
              <SkillDonutChart overallScore={data.overall_skill_score} />
              <div className="flex-1 w-full space-y-2.5">
                {data.skills_breakdown.slice(0, 5).map((s) => (
                  <div key={s.skill_id} className="space-y-1">
                    <div className="flex justify-between text-xs">
                      <span className="text-slate-200 truncate">{s.skill_name}</span>
                      <span className="text-cyan-300 font-semibold">{s.combined_score}%</span>
                    </div>
                    <div className="h-1.5 rounded-full bg-navy-900 overflow-hidden">
                      <div
                        className="h-full rounded-full bg-gradient-to-r from-electric-500 to-cyan-400"
                        style={{ width: `${s.combined_score}%` }}
                      />
                    </div>
                  </div>
                ))}
              </div>
            </div>
          </div>
          <Link to="/skill-analysis" className="btn-secondary mt-5 w-full text-xs">
            View Detailed Report <ArrowRight className="w-3.5 h-3.5" />
          </Link>
        </GlassCard>

        <GlassCard theme="cyan" className="lg:col-span-4">
          <h3 className="text-base font-semibold text-white mb-2">Your Skill Radar</h3>
          <SkillRadarChart skills={data.skills_breakdown} />
        </GlassCard>

        <GlassCard theme="purple" className="lg:col-span-4 flex flex-col justify-between">
          <div>
            <div className="flex items-center gap-2 text-cyan-300 mb-3">
              <Bot className="w-5 h-5" />
              <h3 className="text-base font-semibold text-white">AI Insights</h3>
            </div>
            <p className="text-sm text-slate-200 leading-relaxed">
              {data.latest_ai_insight ||
                "Click 'Run AI Skill Analysis' to invoke the 4-agent LangGraph pipeline for personalized strengths, gaps, career fit, and an 8-week learning plan."}
            </p>
          </div>
          <Link to="/roadmap" className="btn-primary mt-5 w-full text-xs">
            Get Learning Plan <ArrowRight className="w-3.5 h-3.5" />
          </Link>
        </GlassCard>
      </div>

      {/* Bottom Row: Career Matches, Roadmap Preview, Recent Activity */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-5">
        <GlassCard theme="emerald" className="lg:col-span-4">
          <div className="flex items-center justify-between mb-4">
            <h3 className="text-base font-semibold text-white flex items-center gap-2">
              <Briefcase className="w-4 h-4 text-emerald-400" />
              Career Recommendations
            </h3>
            <Link to="/careers" className="text-xs text-cyan-300 hover:underline">
              Explore all
            </Link>
          </div>
          <div className="space-y-3">
            {data.top_career_matches.map((car, idx) => (
              <div
                key={car.career_id}
                className={`p-3 rounded-xl border flex items-center justify-between ${
                  idx === 0
                    ? "bg-electric-500/15 border-cyan-400/40"
                    : "bg-navy-900/70 border-slate-800"
                }`}
              >
                <div>
                  <p className="text-sm font-semibold text-white">{car.title}</p>
                  <p className="text-xs text-slate-400">{car.domain}</p>
                </div>
                <StatusBadge
                  label={`${car.match_percent}% Match`}
                  variant={car.match_percent >= 75 ? "success" : "info"}
                />
              </div>
            ))}
          </div>
        </GlassCard>

        <GlassCard theme="blue" className="lg:col-span-4">
          <div className="flex items-center justify-between mb-4">
            <h3 className="text-base font-semibold text-white flex items-center gap-2">
              <Compass className="w-4 h-4 text-cyan-400" />
              Your Learning Roadmap
            </h3>
            <Link to="/roadmap" className="text-xs text-cyan-300 hover:underline">
              View All
            </Link>
          </div>
          {data.roadmap_preview.length ? (
            <div className="space-y-3">
              {data.roadmap_preview.map((step) => (
                <div
                  key={step.id}
                  className="p-3 rounded-xl bg-navy-900/70 border border-slate-800 flex items-center justify-between gap-3"
                >
                  <div>
                    <p className="text-xs text-cyan-300 font-semibold">Week {step.week_number}</p>
                    <p className="text-sm text-white font-medium">{step.phase_title}</p>
                  </div>
                  <StatusBadge
                    label={step.status.replace("_", " ")}
                    variant={step.status === "completed" ? "success" : "info"}
                  />
                </div>
              ))}
            </div>
          ) : (
            <div className="text-sm text-slate-400 py-8 text-center">
              No active roadmap yet.{" "}
              <Link to="/roadmap" className="text-cyan-300 underline">
                Generate one now
              </Link>
              .
            </div>
          )}
        </GlassCard>

        <GlassCard theme="amber" className="lg:col-span-4">
          <div className="flex items-center justify-between mb-4">
            <h3 className="text-base font-semibold text-white flex items-center gap-2">
              <Clock className="w-4 h-4 text-amber-400" />
              Recent Activity
            </h3>
            <Link to="/progress" className="text-xs text-cyan-300 hover:underline">
              Timeline
            </Link>
          </div>
          <div className="space-y-3">
            {data.recent_activity.map((act) => (
              <div key={act.id} className="flex items-start gap-3 text-xs">
                <span className="w-2 h-2 rounded-full bg-cyan-400 mt-1.5 shrink-0" />
                <div>
                  <p className="text-slate-200">{act.description}</p>
                  <p className="text-slate-500 mt-0.5">
                    {new Date(act.created_at).toLocaleString()}
                  </p>
                </div>
              </div>
            ))}
          </div>
        </GlassCard>
      </div>

      {/* Weekly Learning Accountability Snapshot */}
      {accountability && (
        <GlassCard theme="cyan">
          <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
            <div className="flex items-start gap-3">
              <div className="w-10 h-10 rounded-xl bg-cyan-500/20 border border-cyan-400/40 flex items-center justify-center shrink-0">
                <CalendarClock className="w-5 h-5 text-cyan-300" />
              </div>
              <div>
                <div className="flex flex-wrap items-center gap-2">
                  <h3 className="text-sm font-semibold text-white">
                    AI Learning Accountability Center
                  </h3>
                  <StatusBadge
                    label={`${accountability.weekly_completion_percent}% Weekly Completion`}
                    variant={accountability.overdue_count > 0 ? "warning" : "success"}
                  />
                  {accountability.unread_notification_count > 0 && (
                    <StatusBadge
                      label={`${accountability.unread_notification_count} Alert(s)`}
                      variant="info"
                    />
                  )}
                </div>
                <p className="text-xs text-slate-300 mt-1">
                  {accountability.completed_count} completed •{" "}
                  {accountability.incomplete_count} remaining •{" "}
                  {accountability.overdue_count} overdue •{" "}
                  {accountability.upcoming_deadline_count} upcoming deadline(s)
                </p>
              </div>
            </div>
            <Link to="/accountability" className="btn-secondary shrink-0 text-xs">
              Open Accountability Center <ArrowRight className="w-4 h-4" />
            </Link>
          </div>
        </GlassCard>
      )}

      {/* Bottom Motivational CTA Banner */}
      <div className="rounded-2xl p-5 bg-gradient-to-r from-electric-600/20 via-purple-600/20 to-cyan-500/20 border border-indigo-400/35 flex flex-col sm:flex-row items-center justify-between gap-4">
        <div className="flex items-center gap-3">
          <Award className="w-8 h-8 text-cyan-400 shrink-0" />
          <div>
            <p className="text-base font-semibold text-white">Your Future is Bright!</p>
            <p className="text-xs text-slate-400">
              Keep assessing, closing skill gaps, and achieving your career goals with SkillVista AI.
            </p>
          </div>
        </div>
        <Link to="/assessments" className="btn-primary shrink-0">
          Take Next Assessment <ArrowRight className="w-4 h-4" />
        </Link>
      </div>
    </div>
  );
}
