import { useEffect, useState } from "react";
import { useSearchParams } from "react-router-dom";
import { AlertTriangle, Sparkles, Target } from "lucide-react";
import { aiApi, careerApi, roadmapApi } from "../../api/endpoints";
import { GapComparisonChart } from "../../components/charts/SkillCharts";
import { GlassCard, StatusBadge } from "../../components/common/UIPrimitives";
import { YouTubeStudySection } from "../../components/common/YouTubeStudySection";
import { extractApiError } from "../../utils/errorHelpers";

const SEVERITY_VARIANT = {
  met: "success",
  minor: "info",
  moderate: "warning",
  critical: "danger",
};

export function SkillGapAnalysis() {
  const [searchParams] = useSearchParams();
  const [careers, setCareers] = useState([]);
  const [resources, setResources] = useState([]);
  const [selectedCareerId, setSelectedCareerId] = useState(searchParams.get("careerId") || "");
  const [gapData, setGapData] = useState(null);
  const [aiGapAdvice, setAiGapAdvice] = useState(null);
  const [analyzing, setAnalyzing] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    careerApi.list().then((res) => {
      setCareers(res.data);
      if (!selectedCareerId && res.data.length > 0) {
        setSelectedCareerId(res.data[0].id);
      }
    });
    roadmapApi.listResources().then((res) => setResources(res.data)).catch(() => {});
  }, []);

  useEffect(() => {
    if (!selectedCareerId) return;
    careerApi.getGap(selectedCareerId).then((res) => setGapData(res.data));
  }, [selectedCareerId]);

  const runTargetedGapAgent = async () => {
    if (!selectedCareerId) return;
    setError("");
    setAnalyzing(true);
    try {
      const res = await aiApi.analyze(selectedCareerId);
      setAiGapAdvice(res.data.gap_analysis_output);
    } catch (err) {
      setError(extractApiError(err, "Unable to complete AI Gap Analysis."));
    } finally {
      setAnalyzing(false);
    }
  };

  const gapSkillNames = new Set(
    (gapData?.gaps || []).filter((g) => g.gap_points > 0).map((g) => g.skill_name)
  );
  const fallbackCareerSkillNames = new Set((gapData?.gaps || []).map((g) => g.skill_name));
  const targetSkillSet = gapSkillNames.size > 0 ? gapSkillNames : fallbackCareerSkillNames;
  const recommendedVideos = resources.filter(
    (r) => r.youtube_url && r.skill_names?.some((sn) => targetSkillSet.has(sn))
  );

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h2 className="text-xl font-bold text-white">Skill Gap Analysis</h2>
          <p className="text-sm text-slate-400">
            Compare your current competencies against target career benchmarks.
          </p>
        </div>
        <div className="flex items-center gap-3">
          <select
            value={selectedCareerId}
            onChange={(e) => setSelectedCareerId(e.target.value)}
            className="input-field w-56"
          >
            {careers.map((c) => (
              <option key={c.id} value={c.id}>
                {c.title}
              </option>
            ))}
          </select>
          <button onClick={runTargetedGapAgent} disabled={analyzing} className="btn-primary shrink-0">
            <Sparkles className="w-4 h-4" />
            {analyzing ? "Analyzing..." : "AI Gap Advice"}
          </button>
        </div>
      </div>

      {error && (
        <div className="p-3 rounded-xl bg-rose-500/10 border border-rose-400/30 text-rose-200 text-xs flex items-center gap-2">
          <AlertTriangle className="w-4 h-4 shrink-0" />
          <span>{error}</span>
        </div>
      )}

      {gapData && (
        <>
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            <GlassCard>
              <p className="text-xs text-slate-400 uppercase">Target Career</p>
              <p className="text-lg font-bold text-white mt-1">{gapData.career_title}</p>
              <p className="text-xs text-cyan-300">{gapData.domain}</p>
            </GlassCard>
            <GlassCard>
              <p className="text-xs text-slate-400 uppercase">Technical Readiness</p>
              <p className="text-2xl font-bold text-cyan-300 mt-1">{gapData.readiness_score}%</p>
              <p className="text-xs text-slate-400">Weighted skill attainment</p>
            </GlassCard>
            <GlassCard>
              <p className="text-xs text-slate-400 uppercase">Combined Career Fit</p>
              <p className="text-2xl font-bold text-emerald-300 mt-1">
                {gapData.combined_match_score}%
              </p>
              <p className="text-xs text-slate-400">Includes semantic alignment</p>
            </GlassCard>
          </div>

          <GlassCard>
            <h3 className="text-base font-semibold text-white mb-4 flex items-center gap-2">
              <Target className="w-4 h-4 text-cyan-400" />
              Current vs. Required Skill Benchmarks
            </h3>
            <GapComparisonChart gaps={gapData.gaps} />
          </GlassCard>

          {aiGapAdvice && (
            <GlassCard className="border-cyan-500/30">
              <h3 className="text-base font-semibold text-white mb-2">
                AI Gap Agent Strategy: {aiGapAdvice.target_career_title}
              </h3>
              <p className="text-sm text-slate-300 mb-3">{aiGapAdvice.immediate_focus_summary}</p>
            </GlassCard>
          )}

          <GlassCard>
            <h3 className="text-base font-semibold text-white mb-4">Prioritized Skill Gaps</h3>
            <div className="overflow-x-auto">
              <table className="w-full text-left text-sm">
                <thead className="text-xs text-slate-400 border-b border-slate-800">
                  <tr>
                    <th className="py-2">Skill</th>
                    <th>Current</th>
                    <th>Required</th>
                    <th>Gap</th>
                    <th>Severity</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-800/60">
                  {gapData.gaps.map((g) => (
                    <tr key={g.skill_id} className="text-slate-200">
                      <td className="py-3 font-medium text-white">{g.skill_name}</td>
                      <td>{g.current_score}%</td>
                      <td>{g.required_score}%</td>
                      <td className="font-semibold text-cyan-300">
                        {g.gap_points > 0 ? `-${g.gap_points} pts` : "0 pts"}
                      </td>
                      <td>
                        <StatusBadge
                          label={g.severity.toUpperCase()}
                          variant={SEVERITY_VARIANT[g.severity] || "info"}
                        />
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </GlassCard>

          {recommendedVideos.length > 0 && (
            <GlassCard>
              <YouTubeStudySection
                items={recommendedVideos}
                heading="YouTube Reference Videos & Theory for Your Skill Gaps"
                subtitle="Watch targeted tutorials directly on this page and study the core theory behind each gap."
              />
            </GlassCard>
          )}
        </>
      )}
    </div>
  );
}
