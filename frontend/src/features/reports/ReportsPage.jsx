import React, { useEffect, useState } from "react";
import { Download, FileText, Sparkles } from "lucide-react";
import { useAuth } from "../../hooks/useAuth";
import { api } from "../../services/api";
import { formatDate } from "../../utils/formatters";

const REPORT_TYPES = [
  { value: "comprehensive", label: "Comprehensive Skill & Career Report" },
  { value: "student_performance", label: "Student Performance Report" },
  { value: "skill_analysis", label: "AI Skill Analysis Report" },
  { value: "skill_gap", label: "Skill Gap Analysis Report" },
  { value: "career_recommendation", label: "Career Recommendation Report" },
  { value: "learning_progress", label: "Learning Progress Report" },
];

export default function ReportsPage() {
  const { user } = useAuth();
  const [reports, setReports] = useState([]);
  const [reportType, setReportType] = useState("comprehensive");
  const [generating, setGenerating] = useState(false);

  const load = async () => {
    const isProf = user?.role === "admin" || user?.role === "professor";
    const data = isProf ? await api.getAdminReports() : await api.getReports();
    setReports(data);
  };

  useEffect(() => {
    load();
  }, [user]);

  const handleGenerate = async () => {
    setGenerating(true);
    try {
      await api.generateReport(reportType);
      await load();
    } finally {
      setGenerating(false);
    }
  };

  return (
    <div className="space-y-6">
      <div className="bg-white rounded-2xl border border-slate-200 p-6 shadow-sm flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">Reports &amp; Downloadable PDFs</h1>
          <p className="text-sm text-slate-500">Generate skill, gap, career, and progress reports and export them via ReportLab PDF.</p>
        </div>

        {user?.role === "student" && (
          <div className="flex flex-wrap items-center gap-2">
            <select
              className="border border-slate-300 rounded-xl px-3 py-2 text-sm bg-white"
              value={reportType}
              onChange={(e) => setReportType(e.target.value)}
            >
              {REPORT_TYPES.map((rt) => (
                <option key={rt.value} value={rt.value}>{rt.label}</option>
              ))}
            </select>
            <button
              type="button"
              onClick={handleGenerate}
              disabled={generating}
              className="inline-flex items-center gap-2 bg-blue-600 hover:bg-blue-700 text-white font-semibold px-4 py-2 rounded-xl text-sm disabled:opacity-60"
            >
              <Sparkles className="w-4 h-4" />
              {generating ? "Generating..." : "Generate Report"}
            </button>
          </div>
        )}
      </div>

      <div className="space-y-4">
        {reports.map((rep) => (
          <div key={rep.id} className="bg-white rounded-2xl border border-slate-200 p-6 shadow-sm space-y-3">
            <div className="flex flex-wrap items-center justify-between gap-3">
              <div className="flex items-center gap-3">
                <div className="w-10 h-10 rounded-xl bg-blue-50 text-blue-600 grid place-items-center">
                  <FileText className="w-5 h-5" />
                </div>
                <div>
                  <h2 className="font-bold text-slate-900">{rep.title}</h2>
                  <p className="text-xs text-slate-400 uppercase">{rep.report_type.replace("_", " ")} • {formatDate(rep.created_at)}</p>
                </div>
              </div>

              <button
                type="button"
                onClick={() => api.downloadReportPdf(rep.id)}
                className="inline-flex items-center gap-2 border border-slate-300 hover:border-blue-600 hover:text-blue-600 font-semibold px-4 py-2 rounded-xl text-xs transition"
              >
                <Download className="w-4 h-4" /> Download PDF
              </button>
            </div>
            <pre className="whitespace-pre-wrap font-sans text-xs text-slate-700 bg-slate-50 border border-slate-200 rounded-xl p-4">
              {rep.content_markdown}
            </pre>
          </div>
        ))}
      </div>
    </div>
  );
}
