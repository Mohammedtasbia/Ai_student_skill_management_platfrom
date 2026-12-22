import { useEffect, useState } from "react";
import { useNavigate, useSearchParams } from "react-router-dom";
import { AlertTriangle, ArrowRight, Briefcase, Compass, Loader2, Sparkles } from "lucide-react";
import { aiApi, careerApi, roadmapApi } from "../../api/endpoints";
import { GlassCard, StatusBadge } from "../../components/common/UIPrimitives";
import { extractApiError } from "../../utils/errorHelpers";

export function CareerRecommendations() {
  const [searchParams] = useSearchParams();
  const [careers, setCareers] = useState([]);
  const [aiRecs, setAiRecs] = useState(null);
  const [generating, setGenerating] = useState("");
  const [analyzing, setAnalyzing] = useState(false);
  const [error, setError] = useState("");
  const navigate = useNavigate();

  const query = (searchParams.get("q") || "").toLowerCase();

  useEffect(() => {
    careerApi
      .recommendations()
      .then((res) => setCareers(res.data))
      .catch((err) => setError(extractApiError(err, "Unable to load career matches.")));
    aiApi
      .latest()
      .then((res) => setAiRecs(res.data.career_rec_output))
      .catch(() => {});
  }, []);

  const handleRunAiRecommendations = async () => {
    setError("");
    setAnalyzing(true);
    try {
      const res = await aiApi.analyze();
      setAiRecs(res.data.career_rec_output);
    } catch (err) {
      setError(extractApiError(err, "AI career recommendation run failed."));
    } finally {
      setAnalyzing(false);
    }
  };

  const handleGenerateRoadmap = async (careerId) => {
    setError("");
    setGenerating(careerId);
    try {
      await roadmapApi.generate(careerId);
      navigate("/roadmap");
    } catch (err) {
      setError(extractApiError(err, "Unable to generate roadmap for this career."));
    } finally {
      setGenerating("");
    }
  };

  const aiLookup = {};
  aiRecs?.recommended_careers?.forEach((r) => {
    aiLookup[r.career_id] = r;
  });

  const filtered = careers.filter(
    (c) =>
      !query ||
      c.career_title.toLowerCase().includes(query) ||
      c.domain.toLowerCase().includes(query)
  );

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h2 className="text-xl font-bold text-white">Career Recommendations</h2>
          <p className="text-sm text-slate-400">
            Ranked career paths combining verified skill readiness and semantic interest alignment.
          </p>
        </div>
        <button
          onClick={handleRunAiRecommendations}
          disabled={analyzing}
          className="btn-primary shrink-0"
        >
          {analyzing ? <Loader2 className="w-4 h-4 animate-spin" /> : <Sparkles className="w-4 h-4" />}
          {analyzing ? "Generating AI Rationales..." : aiRecs ? "Refresh AI Rationales" : "Generate AI Rationales"}
        </button>
      </div>

      {error && (
        <div className="p-3 rounded-xl bg-rose-500/10 border border-rose-400/30 text-rose-200 text-xs flex items-center gap-2">
          <AlertTriangle className="w-4 h-4 shrink-0" />
          <span>{error}</span>
        </div>
      )}

      {!aiRecs && (
        <GlassCard className="border-cyan-500/30 bg-cyan-500/5 text-xs text-cyan-100 flex flex-col sm:flex-row sm:items-center justify-between gap-3">
          <span>
            Numeric skill readiness scores are shown below. Click <strong>Generate AI Rationales</strong> to run the LangGraph Career Agent for personalized fit explanations and next milestones.
          </span>
        </GlassCard>
      )}

      <div className="grid grid-cols-1 md:grid-cols-2 gap-5">
        {filtered.map((car, idx) => {
          const aiNote = aiLookup[car.career_id];
          return (
            <GlassCard
              key={car.career_id}
              hover
              className={idx === 0 ? "border-cyan-400/50 shadow-glow" : ""}
            >
              <div className="flex items-start justify-between gap-3">
                <div>
                  <div className="flex items-center gap-2">
                    <Briefcase className="w-4 h-4 text-cyan-400" />
                    <span className="text-xs text-cyan-300 font-medium">{car.domain}</span>
                  </div>
                  <h3 className="text-lg font-bold text-white mt-1">{car.career_title}</h3>
                </div>
                <StatusBadge
                  label={`${car.combined_match_score}% Match`}
                  variant={car.combined_match_score >= 75 ? "success" : "info"}
                />
              </div>

              <div className="grid grid-cols-2 gap-3 my-4 text-xs">
                <div className="p-2.5 rounded-xl bg-navy-900/70 border border-slate-800">
                  <span className="text-slate-400">Skill Readiness</span>
                  <p className="text-base font-bold text-white mt-0.5">{car.readiness_score}%</p>
                </div>
                <div className="p-2.5 rounded-xl bg-navy-900/70 border border-slate-800">
                  <span className="text-slate-400">Interest Alignment</span>
                  <p className="text-base font-bold text-cyan-300 mt-0.5">
                    {car.semantic_fit_score}%
                  </p>
                </div>
              </div>

              {aiNote && (
                <div className="mb-4 p-3 rounded-xl bg-electric-500/10 border border-electric-500/20 text-xs text-slate-200 space-y-1">
                  <p className="font-semibold text-cyan-300 flex items-center gap-1">
                    <Sparkles className="w-3.5 h-3.5" /> AI Career Rationale
                  </p>
                  <p>{aiNote.fit_rationale}</p>
                  <p className="text-cyan-200">Next Milestone: {aiNote.next_milestone}</p>
                </div>
              )}

              <div className="flex flex-wrap gap-2 pt-2">
                <button
                  onClick={() => navigate(`/skill-gaps?careerId=${car.career_id}`)}
                  className="btn-secondary text-xs"
                >
                  Inspect Skill Gaps <ArrowRight className="w-3.5 h-3.5" />
                </button>
                <button
                  onClick={() => handleGenerateRoadmap(car.career_id)}
                  disabled={generating === car.career_id}
                  className="btn-primary text-xs"
                >
                  <Compass className="w-3.5 h-3.5" />
                  {generating === car.career_id ? "Generating..." : "Build Learning Roadmap"}
                </button>
              </div>
            </GlassCard>
          );
        })}
      </div>
    </div>
  );
}
