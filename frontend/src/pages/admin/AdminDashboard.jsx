import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { BookOpen, Briefcase, CheckSquare, Sparkles, Users } from "lucide-react";
import { adminApi } from "../../api/endpoints";
import { GlassCard, MetricCard, StatusBadge } from "../../components/common/UIPrimitives";

export function AdminDashboard() {
  const [overview, setOverview] = useState(null);

  useEffect(() => {
    adminApi.overview().then((res) => setOverview(res.data));
  }, []);

  if (!overview) return <div className="text-sm text-slate-400">Loading Admin Overview...</div>;

  return (
    <div className="space-y-6">
      <div className="rounded-2xl p-6 bg-gradient-to-r from-indigo-600/30 via-purple-600/25 to-cyan-500/20 border border-purple-400/35 shadow-glow">
        <h2 className="text-xl font-bold text-white">Administrator Control Center</h2>
        <p className="text-sm text-cyan-100/80 mt-1">
          Manage platform students, skill taxonomy, assessments, career profiles, and learning resources.
        </p>
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <MetricCard
          title="Total Students"
          value={overview.total_students}
          subtitle={`${overview.real_students} live • ${overview.demo_students} demo`}
          icon={Users}
          accent="blue"
        />
        <MetricCard
          title="Active Skills"
          value={overview.total_skills}
          subtitle={`Avg score ${overview.avg_student_skill_score}%`}
          icon={Sparkles}
          accent="cyan"
        />
        <MetricCard
          title="Assessments"
          value={overview.total_assessments}
          subtitle={`${overview.total_assessment_attempts} attempts (${overview.avg_assessment_score}% avg)`}
          icon={CheckSquare}
          accent="purple"
        />
        <MetricCard
          title="Careers & Resources"
          value={`${overview.total_careers} / ${overview.total_resources}`}
          subtitle="Careers / Curated Resources"
          icon={BookOpen}
          accent="emerald"
        />
      </div>

      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        <GlassCard hover theme="blue" className="space-y-2">
          <div className="flex justify-between items-center">
            <h3 className="font-semibold text-white">Student Records</h3>
            <StatusBadge label="RBAC" variant="info" />
          </div>
          <p className="text-xs text-slate-400">
            Inspect student skill scores, distinguish demo accounts from live users, and manage account status.
          </p>
          <Link to="/admin/students" className="btn-secondary text-xs w-full mt-2">
            Open Student Management
          </Link>
        </GlassCard>

        <GlassCard hover theme="purple" className="space-y-2">
          <div className="flex justify-between items-center">
            <h3 className="font-semibold text-white">Careers & Benchmarks</h3>
            <Briefcase className="w-4 h-4 text-cyan-400" />
          </div>
          <p className="text-xs text-slate-400">
            Configure target role skill thresholds used by the deterministic gap engine and AI agents.
          </p>
          <Link to="/admin/careers" className="btn-secondary text-xs w-full mt-2">
            Manage Careers
          </Link>
        </GlassCard>

        <GlassCard hover theme="emerald" className="space-y-2">
          <div className="flex justify-between items-center">
            <h3 className="font-semibold text-white">Cohort Analytics</h3>
            <StatusBadge label="CSV / JSON" variant="success" />
          </div>
          <p className="text-xs text-slate-400">
            Visualize institution-wide skill gaps, career demand, and export analytics reports.
          </p>
          <Link to="/admin/analytics" className="btn-primary text-xs w-full mt-2">
            View Platform Analytics
          </Link>
        </GlassCard>
      </div>
    </div>
  );
}
