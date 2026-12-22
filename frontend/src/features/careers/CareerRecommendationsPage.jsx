import React, { useEffect, useState } from "react";
import { Briefcase, CheckCircle2 } from "lucide-react";
import { api } from "../../services/api";

export default function CareerRecommendationsPage() {
  const [careers, setCareers] = useState([]);
  const [selected, setSelected] = useState(null);

  const load = () => api.getCareerRecommendations().then(setCareers);

  useEffect(() => {
    load();
    window.addEventListener("skillsync:refresh", load);
    return () => window.removeEventListener("skillsync:refresh", load);
  }, []);

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-slate-900">AI Career Recommendations</h1>
        <p className="text-sm text-slate-500">Ranked using Scikit-learn cosine similarity across your skills and interests.</p>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-5">
        {careers.map((c) => (
          <div key={c.career_role_id} className="bg-white rounded-2xl border border-slate-200 p-6 shadow-sm flex flex-col justify-between gap-4">
            <div className="space-y-3">
              <div className="flex items-center justify-between">
                <div className="w-10 h-10 rounded-xl bg-blue-50 text-blue-600 grid place-items-center">
                  <Briefcase className="w-5 h-5" />
                </div>
                <span className="px-3 py-1 rounded-full bg-emerald-50 text-emerald-700 font-bold text-xs border border-emerald-200">
                  Match: {c.match_score}%
                </span>
              </div>

              <div>
                <h2 className="text-lg font-bold text-slate-900">{c.title}</h2>
                <p className="text-xs text-slate-400">{c.industry} • {c.avg_salary_range} • Demand: {c.demand_level}</p>
              </div>
              <p className="text-sm text-slate-600">{c.description}</p>
              <div className="bg-slate-50 border-l-4 border-blue-500 p-3 rounded-r-xl text-xs text-slate-700">
                {c.rationale}
              </div>

              <div className="flex flex-wrap gap-1.5">
                {c.required_skills.map((req) => (
                  <span key={req.skill} className="text-[11px] font-semibold bg-slate-100 text-slate-700 px-2.5 py-1 rounded-full">
                    {req.skill} ({req.required_level}%)
                  </span>
                ))}
              </div>
            </div>

            <button
              type="button"
              onClick={() => setSelected(c)}
              className="w-full border border-slate-300 hover:border-blue-600 hover:text-blue-600 font-semibold py-2 rounded-xl text-sm transition"
            >
              View Next Learning Steps
            </button>
          </div>
        ))}
      </div>

      {selected && (
        <div className="fixed inset-0 bg-slate-900/50 z-50 grid place-items-center p-4" onClick={() => setSelected(null)}>
          <div className="bg-white rounded-2xl max-w-lg w-full p-6 space-y-4 shadow-2xl" onClick={(e) => e.stopPropagation()}>
            <div className="flex justify-between items-center">
              <h2 className="text-xl font-bold text-slate-900">{selected.title}</h2>
              <span className="text-xs font-bold bg-emerald-100 text-emerald-700 px-3 py-1 rounded-full">
                {selected.match_score}% Match
              </span>
            </div>
            <p className="text-sm text-slate-600">{selected.rationale}</p>
            <div className="grid grid-cols-2 gap-3 text-xs bg-slate-50 p-3 rounded-xl">
              <div>Skill Similarity: <strong>{selected.skill_similarity}%</strong></div>
              <div>Interest Alignment: <strong>{selected.interest_alignment}%</strong></div>
            </div>
            <div className="space-y-2">
              <h3 className="text-sm font-bold text-slate-900">Recommended Next Steps</h3>
              {selected.next_steps.map((step, i) => (
                <div key={i} className="flex items-center gap-2 text-sm text-slate-700">
                  <CheckCircle2 className="w-4 h-4 text-blue-600 shrink-0" />
                  <span>{step}</span>
                </div>
              ))}
            </div>
            <button type="button" onClick={() => setSelected(null)} className="w-full bg-blue-600 text-white font-semibold py-2 rounded-xl text-sm">
              Close
            </button>
          </div>
        </div>
      )}
    </div>
  );
}
