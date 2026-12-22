import React, { useEffect, useState } from "react";
import { CheckCircle2, Clock, ExternalLink } from "lucide-react";
import { api } from "../../services/api";
import { getPriorityBadge } from "../../utils/formatters";

export default function LearningRoadmapPage() {
  const [roadmap, setRoadmap] = useState(null);

  const load = () => api.getRoadmap().then(setRoadmap);

  useEffect(() => {
    load();
    window.addEventListener("skillsync:refresh", load);
    return () => window.removeEventListener("skillsync:refresh", load);
  }, []);

  const updateProgress = async (taskId, nextVal) => {
    await api.updateRoadmapTask(taskId, nextVal);
    await load();
  };

  if (!roadmap) return <div className="py-12 text-center text-slate-500">Loading Learning Roadmap...</div>;

  return (
    <div className="space-y-6">
      <div className="bg-white rounded-2xl border border-slate-200 p-6 shadow-sm flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">{roadmap.title}</h1>
          <p className="text-sm text-slate-500 mt-1">{roadmap.ai_summary}</p>
        </div>
        <div className="w-full sm:w-64">
          <div className="flex justify-between text-xs font-semibold mb-1">
            <span>Roadmap Completion</span>
            <span className="text-blue-600">{roadmap.completion_percentage}%</span>
          </div>
          <div className="h-3 bg-slate-100 rounded-full overflow-hidden">
            <div className="h-full bg-gradient-to-r from-cyan-500 to-blue-600 rounded-full" style={{ width: `${roadmap.completion_percentage}%` }} />
          </div>
        </div>
      </div>

      <div className="space-y-4">
        {roadmap.tasks.map((t) => (
          <div key={t.id} className="bg-white rounded-2xl border border-slate-200 p-6 shadow-sm space-y-3">
            <div className="flex flex-wrap items-start justify-between gap-3">
              <div className="space-y-1">
                <div className="flex items-center gap-2">
                  <span className={`px-2.5 py-0.5 rounded-full text-xs font-bold ${getPriorityBadge(t.priority)}`}>
                    {t.priority} Priority
                  </span>
                  <span className="text-xs font-semibold text-slate-500 flex items-center gap-1">
                    <Clock className="w-3.5 h-3.5" /> {t.estimated_weeks} weeks
                  </span>
                </div>
                <h2 className="text-lg font-bold text-slate-900">{t.title}</h2>
                <p className="text-sm text-slate-600">{t.description}</p>
                {t.resource && (
                  <p className="text-xs text-blue-600 flex items-center gap-1">
                    Resource: {t.resource.provider} ({t.resource.estimated_hours}h) <ExternalLink className="w-3 h-3" />
                  </p>
                )}
              </div>

              <div className="flex items-center gap-3">
                <span className="text-lg font-extrabold text-slate-900">{t.progress_percentage}%</span>
                <button
                  type="button"
                  onClick={() => updateProgress(t.id, Math.min(100, t.progress_percentage + 25))}
                  disabled={t.progress_percentage >= 100}
                  className="inline-flex items-center gap-1.5 border border-slate-300 hover:border-blue-600 px-3.5 py-2 rounded-xl text-xs font-semibold disabled:opacity-60"
                >
                  {t.progress_percentage >= 100 ? (
                    <><CheckCircle2 className="w-4 h-4 text-emerald-600" /> Completed</>
                  ) : (
                    "+25% Progress"
                  )}
                </button>
              </div>
            </div>
            <div className="h-2.5 bg-slate-100 rounded-full overflow-hidden">
              <div className="h-full bg-blue-600 rounded-full transition-all" style={{ width: `${t.progress_percentage}%` }} />
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
