import React, { useEffect, useState } from "react";
import { CheckCircle2, ClipboardCheck } from "lucide-react";
import { api } from "../../services/api";

function getCategoryAccent(category = "") {
  const c = category.toLowerCase();
  if (c.includes("ai") || c.includes("machine")) {
    return {
      border: "border-t-4 border-t-violet-500",
      badge: "text-violet-700 bg-violet-50 border border-violet-200",
      btn: "from-violet-600 to-indigo-600 hover:from-violet-700 hover:to-indigo-700",
    };
  }
  if (c.includes("web")) {
    return {
      border: "border-t-4 border-t-cyan-500",
      badge: "text-cyan-700 bg-cyan-50 border border-cyan-200",
      btn: "from-cyan-600 to-blue-600 hover:from-cyan-700 hover:to-blue-700",
    };
  }
  if (c.includes("program")) {
    return {
      border: "border-t-4 border-t-emerald-500",
      badge: "text-emerald-700 bg-emerald-50 border border-emerald-200",
      btn: "from-emerald-600 to-teal-600 hover:from-emerald-700 hover:to-teal-700",
    };
  }
  if (c.includes("data")) {
    return {
      border: "border-t-4 border-t-amber-500",
      badge: "text-amber-700 bg-amber-50 border border-amber-200",
      btn: "from-amber-500 to-orange-600 hover:from-amber-600 hover:to-orange-700",
    };
  }
  if (c.includes("cloud")) {
    return {
      border: "border-t-4 border-t-sky-500",
      badge: "text-sky-700 bg-sky-50 border border-sky-200",
      btn: "from-sky-500 to-blue-600 hover:from-sky-600 hover:to-blue-700",
    };
  }
  return {
    border: "border-t-4 border-t-rose-500",
    badge: "text-rose-700 bg-rose-50 border border-rose-200",
    btn: "from-rose-500 to-pink-600 hover:from-rose-600 hover:to-pink-700",
  };
}

export default function AssessmentPage() {
  const [assessments, setAssessments] = useState([]);
  const [results, setResults] = useState([]);
  const [activeAss, setActiveAss] = useState(null);
  const [answers, setAnswers] = useState({});
  const [latestResult, setLatestResult] = useState(null);

  const load = async () => {
    const [ass, res] = await Promise.all([api.getAssessments(), api.getMyAssessmentResults()]);
    setAssessments(ass);
    setResults(res);
  };

  useEffect(() => {
    load();
  }, []);

  const startAssessment = async (id) => {
    setLatestResult(null);
    setAnswers({});
    setActiveAss(await api.getAssessmentDetail(id));
  };

  const submitAssessment = async (e) => {
    e.preventDefault();
    const res = await api.submitAssessment(activeAss.id, answers);
    setLatestResult(res);
    setActiveAss(null);
    await load();
    window.dispatchEvent(new CustomEvent("skillsync:refresh"));
  };

  const resultTone =
    latestResult && latestResult.score_percentage >= 70
      ? "bg-emerald-50 border-emerald-200 text-emerald-900"
      : latestResult && latestResult.score_percentage >= 50
      ? "bg-amber-50 border-amber-200 text-amber-900"
      : "bg-rose-50 border-rose-200 text-rose-900";

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-slate-900">Skill Assessments</h1>
        <p className="text-sm text-slate-500">Complete verified skill quizzes; scores update your database skill profile automatically.</p>
      </div>

      {latestResult && (
        <div className={`border rounded-2xl p-6 space-y-2 ${resultTone}`}>
          <div className="flex items-center gap-2 font-bold">
            <CheckCircle2 className="w-5 h-5" />
            <span>{latestResult.assessment_title} — Score: {latestResult.score_percentage}% ({latestResult.correct_answers}/{latestResult.total_questions})</span>
          </div>
          <p className="text-sm">{latestResult.ai_explanation}</p>
        </div>
      )}

      {activeAss ? (
        <form onSubmit={submitAssessment} className="bg-white rounded-2xl border border-slate-200 p-6 shadow-sm space-y-6">
          <div className="flex items-center justify-between border-b border-slate-200 pb-4">
            <div>
              <h2 className="text-lg font-bold text-slate-900">{activeAss.title}</h2>
              <p className="text-xs text-slate-500">{activeAss.description}</p>
            </div>
            <button type="button" onClick={() => setActiveAss(null)} className="text-xs font-semibold text-slate-500">Cancel</button>
          </div>

          {activeAss.questions.map((q, idx) => (
            <div key={q.id} className="space-y-2">
              <p className="font-semibold text-sm text-slate-900">
                {idx + 1}. {q.question_text} <span className="text-xs text-slate-400">({q.difficulty})</span>
              </p>
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
                {q.options.map((opt, optIdx) => (
                  <label key={optIdx} className={`flex items-center gap-2.5 p-3 rounded-xl border cursor-pointer text-sm ${answers[q.id] === optIdx ? "border-blue-600 bg-blue-50 text-blue-900 font-semibold" : "border-slate-200 hover:bg-slate-50"}`}>
                    <input
                      type="radio"
                      name={`q_${q.id}`}
                      required
                      checked={answers[q.id] === optIdx}
                      onChange={() => setAnswers({ ...answers, [q.id]: optIdx })}
                    />
                    <span>{opt}</span>
                  </label>
                ))}
              </div>
            </div>
          ))}

          <button type="submit" className="bg-gradient-to-r from-blue-600 to-indigo-600 hover:from-blue-700 hover:to-indigo-700 text-white font-semibold px-6 py-2.5 rounded-xl text-sm shadow-sm">
            Submit Assessment
          </button>
        </form>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-5">
          {assessments.map((a) => {
            const accent = getCategoryAccent(a.category);
            return (
              <div key={a.id} className={`bg-white rounded-2xl border border-slate-200 p-6 shadow-sm hover:shadow-md transition flex flex-col justify-between gap-4 ${accent.border}`}>
                <div>
                  <span className={`text-xs font-bold uppercase tracking-wider px-2.5 py-1 rounded-full ${accent.badge}`}>
                    {a.category}
                  </span>
                  <h2 className="text-lg font-bold text-slate-900 mt-3">{a.title}</h2>
                  <p className="text-sm text-slate-500 mt-1">{a.description}</p>
                  <p className="text-xs text-slate-400 mt-2">{a.question_count} Questions • {a.duration_minutes} min</p>
                </div>
                <button type="button" onClick={() => startAssessment(a.id)} className={`inline-flex items-center justify-center gap-2 bg-gradient-to-r text-white font-semibold px-4 py-2.5 rounded-xl text-sm shadow-sm transition ${accent.btn}`}>
                  <ClipboardCheck className="w-4 h-4" /> Start Assessment
                </button>
              </div>
            );
          })}
        </div>
      )}

      <div className="bg-white rounded-2xl border border-slate-200 p-6 shadow-sm space-y-3">
        <h2 className="font-bold text-slate-900">Past Assessment Results</h2>
        {results.length === 0 ? (
          <p className="text-sm text-slate-500">No assessment attempts yet.</p>
        ) : (
          <div className="space-y-3">
            {results.map((r) => (
              <div key={r.id} className="p-4 rounded-xl bg-slate-50 border border-slate-200 space-y-1">
                <div className="flex justify-between items-center">
                  <strong className="text-sm text-slate-900">{r.assessment_title}</strong>
                  <span className="text-xs font-bold bg-blue-100 text-blue-700 px-2.5 py-1 rounded-full">{r.score_percentage}%</span>
                </div>
                <p className="text-xs text-slate-600">{r.ai_explanation}</p>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
