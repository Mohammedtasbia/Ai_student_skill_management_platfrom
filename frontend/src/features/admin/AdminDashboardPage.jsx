import React, { useEffect, useState } from "react";
import { Activity, BookOpen, FileText, Plus, Trash2, Users } from "lucide-react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import StatCard from "../../components/StatCard";
import { api } from "../../services/api";

const COLORS = ["#2563eb", "#06b6d4", "#8b5cf6"];

export default function AdminDashboardPage() {
  const [tab, setTab] = useState("overview");
  const [analytics, setAnalytics] = useState(null);
  const [students, setStudents] = useState([]);
  const [skills, setSkills] = useState([]);
  const [roles, setRoles] = useState([]);
  const [resources, setResources] = useState([]);
  const [logs, setLogs] = useState([]);

  const [newSkill, setNewSkill] = useState({ name: "", skill_type: "technical", category: "Core" });
  const [newRole, setNewRole] = useState({ title: "", description: "", industry: "Technology & AI", avg_salary_range: "$110k - $160k" });
  const [reqSkill, setReqSkill] = useState({ role_id: "", skill_id: "", required_level: 80 });
  const [newRes, setNewRes] = useState({ title: "", provider: "SkillSync Academy", skill_name: "Python", resource_type: "Course", estimated_hours: 12 });
  const [newAss, setNewAss] = useState({ title: "", category: "AI & Data Science", description: "", duration_minutes: 15 });

  const loadAll = async () => {
    const [an, stu, cat, cr, res, ai] = await Promise.all([
      api.getAdminAnalytics(),
      api.getAdminStudents(),
      api.getSkillCatalog(),
      api.getAdminCareerRoles(),
      api.getAdminResources(),
      api.getAdminAILogs(),
    ]);
    setAnalytics(an);
    setStudents(stu);
    setSkills(cat);
    setRoles(cr);
    setResources(res);
    setLogs(ai);
    if (cr.length && !reqSkill.role_id) {
      setReqSkill((prev) => ({ ...prev, role_id: cr[0].id, skill_id: cat[0]?.id || "" }));
    }
  };

  useEffect(() => {
    loadAll();
  }, []);

  if (!analytics) return <div className="py-12 text-center text-slate-500">Loading Professor Console...</div>;

  const tabs = [
    { id: "overview", label: "Analytics" },
    { id: "students", label: "Students" },
    { id: "skills", label: "Skills & Assessments" },
    { id: "careers", label: "Career Roles" },
    { id: "resources", label: "Resources" },
    { id: "logs", label: "AI Agent Logs" },
  ];

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-slate-900">Professor Portal &amp; Cohort Analytics</h1>
        <p className="text-sm text-slate-500">Manage students, skills, assessments, career roles, learning resources, and LangGraph audit logs.</p>
      </div>

      <div className="flex flex-wrap gap-2 border-b border-slate-200 pb-3">
        {tabs.map((t) => (
          <button
            key={t.id}
            type="button"
            onClick={() => setTab(t.id)}
            className={`px-4 py-2 rounded-xl text-xs font-semibold transition ${
              tab === t.id ? "bg-blue-600 text-white" : "bg-white border border-slate-200 text-slate-700 hover:border-blue-400"
            }`}
          >
            {t.label}
          </button>
        ))}
      </div>

      {tab === "overview" && (
        <div className="space-y-6">
          <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-4 gap-4">
            <StatCard title="Total Students" value={analytics.total_students} icon={Users} tone="blue" />
            <StatCard title="Assessments Taken" value={analytics.total_assessments_taken} icon={Activity} tone="teal" />
            <StatCard title="Avg Skill Score" value={`${analytics.avg_skill_score}%`} icon={BookOpen} tone="violet" />
            <StatCard title="Reports Generated" value={analytics.total_reports} icon={FileText} tone="emerald" />
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            <div className="bg-white rounded-2xl border border-slate-200 p-6 shadow-sm">
              <h2 className="font-bold text-slate-900 mb-4">Career Role Match Distribution</h2>
              <div className="h-64">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={analytics.career_popularity}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                    <XAxis dataKey="role" tick={{ fontSize: 11 }} />
                    <YAxis allowDecimals={false} tick={{ fontSize: 11 }} />
                    <Tooltip />
                    <Bar dataKey="recommendations" fill="#2563eb" radius={[6, 6, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </div>

            <div className="bg-white rounded-2xl border border-slate-200 p-6 shadow-sm">
              <h2 className="font-bold text-slate-900 mb-4">Skill Type Breakdown</h2>
              <div className="h-64">
                <ResponsiveContainer width="100%" height="100%">
                  <PieChart>
                    <Pie data={analytics.skill_type_distribution} dataKey="value" nameKey="name" innerRadius={55} outerRadius={85} label>
                      {analytics.skill_type_distribution.map((_, idx) => (
                        <Cell key={idx} fill={COLORS[idx % COLORS.length]} />
                      ))}
                    </Pie>
                    <Tooltip />
                  </PieChart>
                </ResponsiveContainer>
              </div>
            </div>
          </div>
        </div>
      )}

      {tab === "students" && (
        <div className="bg-white rounded-2xl border border-slate-200 shadow-sm overflow-x-auto">
          <table className="w-full text-left border-collapse text-sm">
            <thead>
              <tr className="bg-slate-50 border-b border-slate-200 text-xs uppercase text-slate-500">
                <th className="py-3.5 px-5">Student</th>
                <th className="py-3.5 px-5">Degree</th>
                <th className="py-3.5 px-5">Target Role</th>
                <th className="py-3.5 px-5">Skill Score</th>
                <th className="py-3.5 px-5">Top Match</th>
                <th className="py-3.5 px-5">Status</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {students.map((s) => (
                <tr key={s.id}>
                  <td className="py-3 px-5">
                    <div className="font-semibold text-slate-900">{s.full_name}</div>
                    <div className="text-xs text-slate-400">{s.email}</div>
                  </td>
                  <td className="py-3 px-5">{s.degree}</td>
                  <td className="py-3 px-5">{s.target_career_role}</td>
                  <td className="py-3 px-5 font-bold text-blue-600">{s.overall_skill_score}%</td>
                  <td className="py-3 px-5">{s.top_career} ({s.top_match}%)</td>
                  <td className="py-3 px-5">
                    <button
                      type="button"
                      onClick={async () => { await api.toggleStudentActive(s.id); await loadAll(); }}
                      className={`px-3 py-1 rounded-full text-xs font-bold ${s.is_active ? "bg-emerald-100 text-emerald-700" : "bg-slate-200 text-slate-600"}`}
                    >
                      {s.is_active ? "Active" : "Inactive"}
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {tab === "skills" && (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          <div className="bg-white rounded-2xl border border-slate-200 p-6 shadow-sm space-y-4">
            <h2 className="font-bold text-slate-900">Manage Skill Catalog</h2>
            <form
              onSubmit={async (e) => {
                e.preventDefault();
                await api.createAdminSkill(newSkill);
                setNewSkill({ name: "", skill_type: "technical", category: "Core" });
                await loadAll();
              }}
              className="flex flex-wrap gap-2"
            >
              <input required className="flex-1 border border-slate-300 rounded-xl px-3 py-2 text-sm" placeholder="Skill name" value={newSkill.name} onChange={(e) => setNewSkill({ ...newSkill, name: e.target.value })} />
              <select className="border border-slate-300 rounded-xl px-3 py-2 text-sm bg-white" value={newSkill.skill_type} onChange={(e) => setNewSkill({ ...newSkill, skill_type: e.target.value })}>
                <option value="technical">Technical</option>
                <option value="soft">Soft</option>
              </select>
              <button type="submit" className="bg-blue-600 text-white px-4 py-2 rounded-xl text-sm font-semibold inline-flex items-center gap-1">
                <Plus className="w-4 h-4" /> Add
              </button>
            </form>
            <div className="divide-y divide-slate-100">
              {skills.map((sk) => (
                <div key={sk.id} className="py-2.5 flex items-center justify-between text-sm">
                  <span><strong>{sk.name}</strong> <span className="text-xs text-slate-400">({sk.skill_type})</span></span>
                  <button type="button" onClick={async () => { await api.deleteAdminSkill(sk.id); await loadAll(); }} className="text-rose-500 p-1">
                    <Trash2 className="w-4 h-4" />
                  </button>
                </div>
              ))}
            </div>
          </div>

          <div className="bg-white rounded-2xl border border-slate-200 p-6 shadow-sm space-y-4">
            <h2 className="font-bold text-slate-900">Create New Assessment</h2>
            <form
              onSubmit={async (e) => {
                e.preventDefault();
                await api.createAdminAssessment(newAss);
                setNewAss({ title: "", category: "AI & Data Science", description: "", duration_minutes: 15 });
                await loadAll();
              }}
              className="space-y-3"
            >
              <input required className="w-full border border-slate-300 rounded-xl px-3 py-2 text-sm" placeholder="Assessment title" value={newAss.title} onChange={(e) => setNewAss({ ...newAss, title: e.target.value })} />
              <input required className="w-full border border-slate-300 rounded-xl px-3 py-2 text-sm" placeholder="Category" value={newAss.category} onChange={(e) => setNewAss({ ...newAss, category: e.target.value })} />
              <textarea rows={2} className="w-full border border-slate-300 rounded-xl px-3 py-2 text-sm" placeholder="Description" value={newAss.description} onChange={(e) => setNewAss({ ...newAss, description: e.target.value })} />
              <button type="submit" className="bg-blue-600 text-white px-4 py-2 rounded-xl text-sm font-semibold">Create Assessment</button>
            </form>
          </div>
        </div>
      )}

      {tab === "careers" && (
        <div className="space-y-6">
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            <form
              onSubmit={async (e) => {
                e.preventDefault();
                await api.createAdminCareerRole(newRole);
                setNewRole({ title: "", description: "", industry: "Technology & AI", avg_salary_range: "$110k - $160k" });
                await loadAll();
              }}
              className="bg-white rounded-2xl border border-slate-200 p-6 shadow-sm space-y-3"
            >
              <h2 className="font-bold text-slate-900">Add Career Role</h2>
              <input required className="w-full border border-slate-300 rounded-xl px-3 py-2 text-sm" placeholder="Role title (e.g. Data Engineer)" value={newRole.title} onChange={(e) => setNewRole({ ...newRole, title: e.target.value })} />
              <textarea required rows={2} className="w-full border border-slate-300 rounded-xl px-3 py-2 text-sm" placeholder="Role description" value={newRole.description} onChange={(e) => setNewRole({ ...newRole, description: e.target.value })} />
              <button type="submit" className="bg-blue-600 text-white px-4 py-2 rounded-xl text-sm font-semibold">Create Career Role</button>
            </form>

            <form
              onSubmit={async (e) => {
                e.preventDefault();
                await api.upsertCareerRequiredSkill(Number(reqSkill.role_id), { skill_id: Number(reqSkill.skill_id), required_level: Number(reqSkill.required_level) });
                await loadAll();
              }}
              className="bg-white rounded-2xl border border-slate-200 p-6 shadow-sm space-y-3"
            >
              <h2 className="font-bold text-slate-900">Assign Required Career Skill</h2>
              <select className="w-full border border-slate-300 rounded-xl px-3 py-2 text-sm bg-white" value={reqSkill.role_id} onChange={(e) => setReqSkill({ ...reqSkill, role_id: e.target.value })}>
                {roles.map((r) => <option key={r.id} value={r.id}>{r.title}</option>)}
              </select>
              <select className="w-full border border-slate-300 rounded-xl px-3 py-2 text-sm bg-white" value={reqSkill.skill_id} onChange={(e) => setReqSkill({ ...reqSkill, skill_id: e.target.value })}>
                {skills.map((s) => <option key={s.id} value={s.id}>{s.name}</option>)}
              </select>
              <input type="number" min="10" max="100" className="w-full border border-slate-300 rounded-xl px-3 py-2 text-sm" value={reqSkill.required_level} onChange={(e) => setReqSkill({ ...reqSkill, required_level: e.target.value })} />
              <button type="submit" className="bg-slate-900 text-white px-4 py-2 rounded-xl text-sm font-semibold">Save Requirement</button>
            </form>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            {roles.map((r) => (
              <div key={r.id} className="bg-white rounded-2xl border border-slate-200 p-5 shadow-sm space-y-2">
                <h3 className="font-bold text-slate-900">{r.title}</h3>
                <p className="text-xs text-slate-500">{r.description}</p>
                <div className="flex flex-wrap gap-1.5 pt-1">
                  {r.required_skills.map((req) => (
                    <span key={req.id} className="text-xs bg-blue-50 text-blue-700 font-semibold px-2.5 py-1 rounded-full">
                      {req.skill_name}: {req.required_level}%
                    </span>
                  ))}
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {tab === "resources" && (
        <div className="bg-white rounded-2xl border border-slate-200 p-6 shadow-sm space-y-4">
          <h2 className="font-bold text-slate-900">Manage Learning Resources</h2>
          <form
            onSubmit={async (e) => {
              e.preventDefault();
              await api.createAdminResource(newRes);
              setNewRes({ ...newRes, title: "" });
              await loadAll();
            }}
            className="grid grid-cols-1 md:grid-cols-4 gap-3"
          >
            <input required className="border border-slate-300 rounded-xl px-3 py-2 text-sm" placeholder="Course/Resource title" value={newRes.title} onChange={(e) => setNewRes({ ...newRes, title: e.target.value })} />
            <input required className="border border-slate-300 rounded-xl px-3 py-2 text-sm" placeholder="Provider" value={newRes.provider} onChange={(e) => setNewRes({ ...newRes, provider: e.target.value })} />
            <select className="border border-slate-300 rounded-xl px-3 py-2 text-sm bg-white" value={newRes.skill_name} onChange={(e) => setNewRes({ ...newRes, skill_name: e.target.value })}>
              {skills.map((s) => <option key={s.id} value={s.name}>{s.name}</option>)}
            </select>
            <button type="submit" className="bg-blue-600 text-white px-4 py-2 rounded-xl text-sm font-semibold">Add Resource</button>
          </form>
          <div className="divide-y divide-slate-100 text-sm">
            {resources.map((res) => (
              <div key={res.id} className="py-3 flex justify-between items-center">
                <div>
                  <strong>{res.title}</strong>
                  <div className="text-xs text-slate-500">{res.provider} • {res.skill_name} • {res.estimated_hours}h</div>
                </div>
                <span className="text-xs font-semibold bg-slate-100 px-2.5 py-1 rounded-full">{res.difficulty}</span>
              </div>
            ))}
          </div>
        </div>
      )}

      {tab === "logs" && (
        <div className="bg-white rounded-2xl border border-slate-200 shadow-sm overflow-x-auto">
          <table className="w-full text-left border-collapse text-sm">
            <thead>
              <tr className="bg-slate-50 border-b border-slate-200 text-xs uppercase text-slate-500">
                <th className="py-3.5 px-5">Agent</th>
                <th className="py-3.5 px-5">Action</th>
                <th className="py-3.5 px-5">Output Summary</th>
                <th className="py-3.5 px-5">Latency</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {logs.map((l) => (
                <tr key={l.id}>
                  <td className="py-3 px-5 font-semibold text-slate-900">{l.agent_name}</td>
                  <td className="py-3 px-5 text-slate-600">{l.action}</td>
                  <td className="py-3 px-5 text-slate-600">{l.output_summary}</td>
                  <td className="py-3 px-5 text-slate-500">{l.latency_ms} ms</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
