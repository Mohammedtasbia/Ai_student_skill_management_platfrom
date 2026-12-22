import { useEffect, useState } from "react";
import { Download } from "lucide-react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { adminApi } from "../../api/endpoints";
import { GlassCard, MetricCard } from "../../components/common/UIPrimitives";

export function AdminAnalytics() {
  const [analytics, setAnalytics] = useState(null);

  useEffect(() => {
    adminApi.analytics().then((res) => setAnalytics(res.data));
  }, []);

  const exportData = async (format) => {
    const res = await adminApi.exportAnalytics(format);
    const url = window.URL.createObjectURL(new Blob([res.data]));
    const link = document.createElement("a");
    link.href = url;
    link.setAttribute("download", `skillvista_admin_analytics.${format}`);
    document.body.appendChild(link);
    link.click();
    link.remove();
  };

  if (!analytics) return <div className="text-sm text-slate-400">Loading analytics...</div>;

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h2 className="text-xl font-bold text-white">Platform Analytics & Reports</h2>
          <p className="text-sm text-slate-400">Cohort skill readiness, top institutional skill gaps, and resource mix.</p>
        </div>
        <div className="flex gap-2">
          <button onClick={() => exportData("csv")} className="btn-secondary text-xs">
            <Download className="w-4 h-4" /> Export CSV
          </button>
          <button onClick={() => exportData("json")} className="btn-primary text-xs">
            <Download className="w-4 h-4" /> Export JSON
          </button>
        </div>
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
        <MetricCard title="Assessment Pass Rate" value={`${analytics.assessment_pass_rate}%`} accent="emerald" />
        <MetricCard title="Tracked Skills" value={analytics.skill_averages.length} accent="blue" />
        <MetricCard title="Career Tracks in Demand" value={analytics.career_interest_distribution.length} accent="cyan" />
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <GlassCard>
          <h3 className="text-base font-semibold text-white mb-4">Average Cohort Score by Skill</h3>
          <ResponsiveContainer width="100%" height={280}>
            <BarChart data={analytics.skill_averages}>
              <CartesianGrid strokeDasharray="3 3" stroke="#1E293B" />
              <XAxis dataKey="skill" tick={{ fill: "#CBD5E1", fontSize: 10 }} />
              <YAxis domain={[0, 100]} tick={{ fill: "#94A3B8", fontSize: 11 }} />
              <Tooltip contentStyle={{ backgroundColor: "#0D1833", borderColor: "#1E3A6E", borderRadius: "12px" }} />
              <Bar dataKey="avg_score" fill="#06B6D4" radius={[6, 6, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </GlassCard>

        <GlassCard>
          <h3 className="text-base font-semibold text-white mb-4">Top Institutional Skill Gaps</h3>
          <ResponsiveContainer width="100%" height={280}>
            <BarChart data={analytics.top_skill_gaps}>
              <CartesianGrid strokeDasharray="3 3" stroke="#1E293B" />
              <XAxis dataKey="skill" tick={{ fill: "#CBD5E1", fontSize: 10 }} />
              <YAxis tick={{ fill: "#94A3B8", fontSize: 11 }} />
              <Tooltip contentStyle={{ backgroundColor: "#0D1833", borderColor: "#1E3A6E", borderRadius: "12px" }} />
              <Bar dataKey="avg_gap" fill="#2563EB" radius={[6, 6, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </GlassCard>
      </div>
    </div>
  );
}
