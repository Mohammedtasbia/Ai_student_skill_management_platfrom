import React, { useEffect, useState } from "react";
import {
  PolarAngleAxis,
  PolarGrid,
  PolarRadiusAxis,
  Radar,
  RadarChart,
  ResponsiveContainer,
  Tooltip,
} from "recharts";
import { api } from "../../services/api";

export default function SkillAnalysisPage() {
  const [data, setData] = useState(null);

  const load = () => api.getSkillAnalysis().then(setData);

  useEffect(() => {
    load();
    window.addEventListener("skillsync:refresh", load);
    return () => window.removeEventListener("skillsync:refresh", load);
  }, []);

  if (!data) return <div className="py-12 text-center text-slate-500">Loading AI Skill Analysis...</div>;

  const combined = [...data.technical_skills, ...data.soft_skills];

  return (
    <div className="space-y-6">
      <div className="bg-white rounded-2xl border border-slate-200 p-6 shadow-sm flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">AI Skill Analysis</h1>
          <p className="text-sm text-slate-500 mt-1">{data.ai_explanation}</p>
        </div>
        <div className="text-center bg-blue-50 border border-blue-200 px-6 py-3 rounded-2xl">
          <div className="text-3xl font-extrabold text-blue-700">{data.overall_skill_score}%</div>
          <div className="text-xs font-semibold text-blue-600 uppercase">Overall Proficiency</div>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="bg-white rounded-2xl border border-slate-200 p-6 shadow-sm">
          <h2 className="font-bold text-slate-900 mb-4">Skill Proficiency Radar</h2>
          <div className="h-72">
            <ResponsiveContainer width="100%" height="100%">
              <RadarChart data={combined}>
                <PolarGrid />
                <PolarAngleAxis dataKey="name" tick={{ fontSize: 11 }} />
                <PolarRadiusAxis domain={[0, 100]} />
                <Radar dataKey="level" stroke="#2563eb" fill="#3b82f6" fillOpacity={0.35} />
                <Tooltip />
              </RadarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="space-y-4">
          <div className="bg-white rounded-2xl border border-slate-200 p-6 shadow-sm space-y-3">
            <h2 className="font-bold text-slate-900">Strengths (&ge; 75%)</h2>
            <div className="flex flex-wrap gap-2">
              {data.strengths.length ? (
                data.strengths.map((s) => (
                  <span key={s} className="px-3 py-1.5 rounded-full bg-emerald-50 text-emerald-700 text-xs font-bold border border-emerald-200">
                    {s}
                  </span>
                ))
              ) : (
                <span className="text-sm text-slate-400">Keep building skills above 75% to unlock strengths.</span>
              )}
            </div>
          </div>

          <div className="bg-white rounded-2xl border border-slate-200 p-6 shadow-sm space-y-3">
            <h2 className="font-bold text-slate-900">Areas Needing Focus (&lt; 65%)</h2>
            <div className="flex flex-wrap gap-2">
              {data.weaknesses.length ? (
                data.weaknesses.map((w) => (
                  <span key={w} className="px-3 py-1.5 rounded-full bg-amber-50 text-amber-700 text-xs font-bold border border-amber-200">
                    {w}
                  </span>
                ))
              ) : (
                <span className="text-sm text-emerald-600 font-medium">No skills below 65%!</span>
              )}
            </div>
          </div>

          <div className="bg-white rounded-2xl border border-slate-200 p-6 shadow-sm space-y-3">
            <h2 className="font-bold text-slate-900">Technical vs Soft Skills</h2>
            {combined.map((item) => (
              <div key={item.name} className="space-y-1">
                <div className="flex justify-between text-xs font-semibold">
                  <span>{item.name}</span>
                  <span>{item.level}%</span>
                </div>
                <div className="h-2 bg-slate-100 rounded-full overflow-hidden">
                  <div className="h-full bg-blue-600 rounded-full" style={{ width: `${item.level}%` }} />
                </div>
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}
