import { useEffect, useState } from "react";
import { Download, FileBarChart, PieChart as PieChartIcon } from "lucide-react";
import { reportsApi } from "../../api/endpoints";
import { AssessmentScorePieChart } from "../../components/charts/SkillCharts";
import { DemoDataBanner, GlassCard, MetricCard, StatusBadge } from "../../components/common/UIPrimitives";

export function StudentReports() {
  const [report, setReport] = useState(null);

  useEffect(() => {
    reportsApi.studentSummary().then((res) => setReport(res.data));
  }, []);

  const downloadReport = async (format) => {
    const res = await reportsApi.exportStudent(format);
    const url = window.URL.createObjectURL(new Blob([res.data]));
    const link = document.createElement("a");
    link.href = url;
    link.setAttribute("download", `skillvista_student_report.${format}`);
    document.body.appendChild(link);
    link.click();
    link.remove();
  };

  if (!report) return <div className="text-sm text-slate-400">Generating report...</div>;

  return (
    <div className="space-y-6">
      <DemoDataBanner isDemo={report.is_demo} />

      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h2 className="text-xl font-bold text-white">Reports & Analytics</h2>
          <p className="text-sm text-slate-400">
            Exportable summary of your skill proficiencies, assessments, and career readiness.
          </p>
        </div>
        <div className="flex gap-2">
          <button onClick={() => downloadReport("csv")} className="btn-secondary text-xs">
            <Download className="w-4 h-4" /> Export CSV
          </button>
          <button onClick={() => downloadReport("json")} className="btn-primary text-xs">
            <Download className="w-4 h-4" /> Export JSON
          </button>
        </div>
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-4 gap-4">
        <MetricCard title="Overall Skill Score" value={`${report.overall_skill_score}%`} icon={FileBarChart} accent="blue" />
        <MetricCard title="Assessments Completed" value={report.assessments_completed} accent="purple" />
        <MetricCard title="Assessments Passed" value={report.assessments_passed} accent="emerald" />
        <MetricCard title="Roadmap Completion" value={`${report.roadmap_completion_percent}%`} accent="cyan" />
      </div>

      <GlassCard>
        <h3 className="text-base font-semibold text-white mb-3 flex items-center gap-2">
          <PieChartIcon className="w-4 h-4 text-cyan-400" /> Assessment Score Distribution
        </h3>
        <AssessmentScorePieChart
          data={[...report.assessment_history]
            .reverse()
            .map((a) => ({
              label: a.skill || a.assessment_title.slice(0, 12),
              title: a.assessment_title,
              score: a.score_percent,
              date: a.completed_at ? new Date(a.completed_at).toLocaleDateString() : "",
            }))}
        />
      </GlassCard>

      <GlassCard>
        <h3 className="text-base font-semibold text-white mb-4">Assessment History</h3>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-sm">
            <thead className="text-xs text-slate-400 border-b border-slate-800">
              <tr>
                <th className="py-2">Assessment</th>
                <th>Skill</th>
                <th>Score</th>
                <th>Status</th>
                <th>Date</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800/60">
              {report.assessment_history.map((a, idx) => (
                <tr key={idx} className="text-slate-200">
                  <td className="py-2.5 font-medium text-white">{a.assessment_title}</td>
                  <td>{a.skill}</td>
                  <td className="text-cyan-300 font-semibold">{a.score_percent}%</td>
                  <td>
                    <StatusBadge
                      label={a.passed ? "Passed" : "Needs Retry"}
                      variant={a.passed ? "success" : "warning"}
                    />
                  </td>
                  <td className="text-xs text-slate-400">
                    {new Date(a.completed_at).toLocaleDateString()}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </GlassCard>
    </div>
  );
}
