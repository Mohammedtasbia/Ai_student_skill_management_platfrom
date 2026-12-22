import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { api } from "../../services/api";
import { getPriorityBadge } from "../../utils/formatters";

export default function SkillGapPage() {
  const [gaps, setGaps] = useState([]);
  const [targetRole, setTargetRole] = useState("");

  const load = () => {
    api.getSkillGaps().then(setGaps);
    api
      .getDashboard()
      .then((d) => setTargetRole(d?.target_career_role || ""))
      .catch(() => {});
  };

  useEffect(() => {
    load();
    window.addEventListener("skillsync:refresh", load);
    return () => window.removeEventListener("skillsync:refresh", load);
  }, []);

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">
            Skill Gap Analysis {targetRole ? `— ${targetRole}` : ""}
          </h1>
          <p className="text-sm text-slate-500">
            Compares your current skills against all skills required for your target career role. Skills not yet assessed or added show as 0% (Missing).
          </p>
        </div>
        <Link to="/roadmap" className="bg-blue-600 hover:bg-blue-700 text-white font-semibold px-4 py-2 rounded-xl text-sm">
          View Learning Roadmap →
        </Link>
      </div>

      <div className="bg-white rounded-2xl border border-slate-200 p-6 shadow-sm">
        <h2 className="font-bold text-slate-900 mb-4">Your Level vs Required Level</h2>
        <div className="h-72">
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={gaps} margin={{ top: 10, right: 20, left: -10, bottom: 20 }}>
              <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
              <XAxis dataKey="skill_name" tick={{ fontSize: 11 }} interval={0} angle={-15} textAnchor="end" height={50} />
              <YAxis domain={[0, 100]} tick={{ fontSize: 11 }} />
              <Tooltip />
              <Legend />
              <Bar dataKey="current_level" name="Your Level" fill="#06b6d4" radius={[4, 4, 0, 0]} />
              <Bar dataKey="required_level" name="Required Level" fill="#1d4ed8" radius={[4, 4, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </div>
      </div>

      <div className="bg-white rounded-2xl border border-slate-200 shadow-sm overflow-x-auto">
        <table className="w-full text-left border-collapse">
          <thead>
            <tr className="bg-slate-50 border-b border-slate-200 text-xs uppercase text-slate-500">
              <th className="py-3.5 px-5">Skill</th>
              <th className="py-3.5 px-5">Your Level</th>
              <th className="py-3.5 px-5">Required</th>
              <th className="py-3.5 px-5">Gap Score</th>
              <th className="py-3.5 px-5">Priority</th>
              <th className="py-3.5 px-5">Status</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100 text-sm">
            {gaps.map((g) => (
              <tr key={g.skill_name}>
                <td className="py-3.5 px-5 font-semibold text-slate-900">{g.skill_name}</td>
                <td className="py-3.5 px-5">{g.current_level}%</td>
                <td className="py-3.5 px-5">{g.required_level}%</td>
                <td className="py-3.5 px-5">
                  <span className={`px-2.5 py-1 rounded-full text-xs font-bold ${g.gap_score < 0 ? "bg-rose-100 text-rose-700" : "bg-emerald-100 text-emerald-700"}`}>
                    {g.gap_score > 0 ? `+${g.gap_score}%` : `${g.gap_score}%`}
                  </span>
                </td>
                <td className="py-3.5 px-5">
                  <span className={`px-2.5 py-1 rounded-full text-xs font-bold ${getPriorityBadge(g.priority)}`}>
                    {g.priority}
                  </span>
                </td>
                <td className="py-3.5 px-5 capitalize text-slate-600">{g.status.replace("_", " ")}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
