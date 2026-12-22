import React, { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  Award,
  BookOpen,
  ClipboardCheck,
  Target,
  TrendingUp,
  Wrench,
} from "lucide-react";
import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import StatCard from "../../components/StatCard";
import { api } from "../../services/api";
import { getPriorityBadge } from "../../utils/formatters";

export default function StudentDashboardPage() {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);

  const load = useCallback(async () => {
    setLoading(true);
    try {
      setData(await api.getDashboard());
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    load();
    window.addEventListener("skillsync:refresh", load);
    return () => window.removeEventListener("skillsync:refresh", load);
  }, [load]);

  if (loading || !data) {
    return <div className="py-16 text-center text-slate-500 font-medium">Loading Student Dashboard...</div>;
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">Hello, {data.first_name}!</h1>
          <p className="text-sm text-slate-500">
            Target Role: <span className="font-semibold text-blue-600">{data.target_career_role}</span> • Profile {data.profile_completion}% complete
          </p>
        </div>
        <div className="flex gap-2">
          <Link to="/assessments" className="px-4 py-2 rounded-xl border border-slate-300 bg-white text-sm font-semibold text-slate-700 hover:border-blue-500">
            Take Assessment
          </Link>
          <Link to="/roadmap" className="px-4 py-2 rounded-xl bg-blue-600 text-sm font-semibold text-white hover:bg-blue-700">
            Open Roadmap
          </Link>
        </div>
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-4 gap-4">
        <StatCard title="Skill Proficiency" value={`${data.overall_skill_score}%`} subtitle={`${data.total_skills} tracked skills`} icon={Award} tone="blue" />
        <StatCard title="Total Skills" value={data.total_skills} subtitle={`${data.technical_skills_count} tech • ${data.soft_skills_count} soft`} icon={Wrench} tone="teal" />
        <StatCard title="Assessments Done" value={data.completed_assessments} subtitle={`${data.gap_count} active skill gaps`} icon={ClipboardCheck} tone="violet" />
        <StatCard title="Roadmap Progress" value={`${data.roadmap_completion}%`} subtitle={`${data.roadmap_task_count} learning tasks`} icon={TrendingUp} tone="emerald" />
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="bg-white rounded-2xl border border-slate-200 p-6 shadow-sm">
          <div className="flex items-center justify-between mb-4">
            <h2 className="font-bold text-slate-900">Skill Proficiency Overview</h2>
            <Link to="/skill-analysis" className="text-xs font-semibold text-blue-600 hover:underline">
              AI Analysis →
            </Link>
          </div>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={data.skill_chart_data} margin={{ top: 10, right: 10, left: -15, bottom: 20 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey="name" tick={{ fontSize: 11 }} interval={0} angle={-18} textAnchor="end" height={50} />
                <YAxis domain={[0, 100]} tick={{ fontSize: 11 }} />
                <Tooltip />
                <Bar dataKey="level" fill="#2563eb" radius={[6, 6, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="bg-white rounded-2xl border border-slate-200 p-6 shadow-sm">
          <div className="flex items-center justify-between mb-4">
            <h2 className="font-bold text-slate-900">Learning &amp; Skill Growth Trend</h2>
            <Link to="/roadmap" className="text-xs font-semibold text-blue-600 hover:underline">
              Track Progress →
            </Link>
          </div>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={data.progress_history} margin={{ top: 10, right: 10, left: -15, bottom: 0 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey="date" tick={{ fontSize: 11 }} />
                <YAxis domain={[0, 100]} tick={{ fontSize: 11 }} />
                <Tooltip />
                <Area type="monotone" dataKey="skill_score" name="Skill Score" stroke="#2563eb" fill="#dbeafe" />
                <Area type="monotone" dataKey="roadmap_completion" name="Roadmap %" stroke="#06b6d4" fill="#cffafe" />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="bg-white rounded-2xl border border-slate-200 p-6 shadow-sm space-y-3">
          <div className="flex items-center justify-between">
            <h2 className="font-bold text-slate-900 flex items-center gap-2">
              <Target className="w-4 h-4 text-rose-500" /> Skill Gap Summary
            </h2>
            <Link to="/skill-gaps" className="text-xs font-semibold text-blue-600 hover:underline">View All</Link>
          </div>
          {data.skill_gaps_preview.map((g) => (
            <div key={g.skill_name} className="flex items-center justify-between p-3 rounded-xl bg-slate-50 border border-slate-100">
              <div>
                <div className="text-sm font-semibold text-slate-800">{g.skill_name}</div>
                <div className="text-xs text-slate-500">{g.current_level}% / {g.required_level}% req</div>
              </div>
              <span className={`px-2.5 py-1 rounded-full text-xs font-bold ${getPriorityBadge(g.priority)}`}>
                {g.gap_score}%
              </span>
            </div>
          ))}
        </div>

        <div className="bg-white rounded-2xl border border-slate-200 p-6 shadow-sm space-y-3">
          <div className="flex items-center justify-between">
            <h2 className="font-bold text-slate-900 flex items-center gap-2">
              <BookOpen className="w-4 h-4 text-blue-600" /> Career Recommendations
            </h2>
            <Link to="/careers" className="text-xs font-semibold text-blue-600 hover:underline">Explore</Link>
          </div>
          {data.top_careers.map((c) => (
            <div key={c.title} className="p-3.5 rounded-xl border border-slate-200 flex items-center justify-between">
              <span className="font-semibold text-sm text-slate-800">{c.title}</span>
              <span className="text-xs font-bold px-2.5 py-1 rounded-full bg-emerald-50 text-emerald-700">
                {c.match_score}% Match
              </span>
            </div>
          ))}
        </div>

        <div className="bg-white rounded-2xl border border-slate-200 p-6 shadow-sm space-y-3">
          <h2 className="font-bold text-slate-900">Recent Activities</h2>
          <div className="space-y-2.5">
            {data.recent_activities.map((act, idx) => (
              <div key={idx} className="text-xs p-3 rounded-xl bg-slate-50 border border-slate-100">
                <div className="font-semibold text-slate-800">{act.title}</div>
                <div className="text-slate-400 mt-0.5">{new Date(act.timestamp).toLocaleString()}</div>
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}
