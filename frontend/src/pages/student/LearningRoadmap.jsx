import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { ArrowRight, BookOpen, CheckCircle2, ChevronDown, ExternalLink, Lock, PlayCircle, Sparkles } from "lucide-react";
import { careerApi, roadmapApi, studentApi } from "../../api/endpoints";
import { GlassCard, StatusBadge } from "../../components/common/UIPrimitives";
import { extractYouTubeId } from "../../components/common/YouTubeModal";
import { YouTubeStudySection } from "../../components/common/YouTubeStudySection";

export function LearningRoadmap() {
  const [roadmaps, setRoadmaps] = useState([]);
  const [resources, setResources] = useState([]);
  const [careers, setCareers] = useState([]);
  const [resumeCourses, setResumeCourses] = useState([]);
  const [selectedCareerId, setSelectedCareerId] = useState("");
  const [resourceFilter, setResourceFilter] = useState("");
  const [onlyYouTube, setOnlyYouTube] = useState(false);
  const [expandedStepId, setExpandedStepId] = useState(null);
  const [generating, setGenerating] = useState(false);

  const loadAll = async () => {
    const [rmRes, resList, carRes, profRes] = await Promise.all([
      roadmapApi.listMine(),
      roadmapApi.listResources(resourceFilter || null),
      careerApi.list(),
      studentApi.getProfile().catch(() => ({ data: null })),
    ]);
    setRoadmaps(rmRes.data);
    setResources(resList.data);
    setCareers(carRes.data);
    setResumeCourses(profRes?.data?.resume?.recommended_courses || []);
    if (!selectedCareerId && carRes.data.length) {
      const preferredCareer = profRes?.data?.resume?.suggested_career_goal;
      const matched = preferredCareer
        ? carRes.data.find((c) => c.title.toLowerCase() === preferredCareer.toLowerCase())
        : null;
      setSelectedCareerId(matched ? matched.id : carRes.data[0].id);
    }
  };

  useEffect(() => {
    loadAll();
  }, [resourceFilter]);

  const handleGenerate = async () => {
    setGenerating(true);
    try {
      await roadmapApi.generate(selectedCareerId || null);
      await loadAll();
    } finally {
      setGenerating(false);
    }
  };

  const handleOpenResource = async (item) => {
    await roadmapApi.openItem(item.id);
    await loadAll();
  };

  const activeRoadmap = roadmaps[0];

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h2 className="text-xl font-bold text-white">Personalized Learning Roadmap</h2>
          <p className="text-sm text-slate-400">
            Curated courses, hands-on projects, and certifications grounded in our verified catalog.
          </p>
        </div>
        <div className="flex items-center gap-2.5">
          <select
            value={selectedCareerId}
            onChange={(e) => setSelectedCareerId(e.target.value)}
            className="input-field w-48"
          >
            {careers.map((c) => (
              <option key={c.id} value={c.id}>
                {c.title}
              </option>
            ))}
          </select>
          <button onClick={handleGenerate} disabled={generating} className="btn-primary shrink-0">
            <Sparkles className="w-4 h-4" />
            {generating ? "Generating..." : "Generate Roadmap"}
          </button>
        </div>
      </div>

      {activeRoadmap ? (
        <GlassCard className="border-cyan-500/30">
          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2 mb-5 pb-4 border-b border-slate-800">
            <div>
              <h3 className="text-lg font-bold text-white">{activeRoadmap.title}</h3>
              <p className="text-xs text-slate-400">
                {activeRoadmap.total_weeks} Weeks • Created{" "}
                {new Date(activeRoadmap.created_at).toLocaleDateString()}
              </p>
            </div>
            <div className="flex items-center gap-2">
              <span className="hidden sm:inline-flex items-center gap-1 text-[11px] text-cyan-300 bg-cyan-500/10 border border-cyan-400/25 px-2.5 py-1 rounded-full">
                <Lock className="w-3 h-3" /> Auto-tracked on open &amp; assessment pass
              </span>
              <StatusBadge
                label={`${activeRoadmap.completion_percent}% Completed`}
                variant={activeRoadmap.completion_percent === 100 ? "success" : "info"}
              />
            </div>
          </div>

          <div className="space-y-3">
            {activeRoadmap.items.map((item) => {
              const isExpanded = expandedStepId === item.id;
              const stepVideoId = extractYouTubeId(item.youtube_url);
              return (
                <div
                  key={item.id}
                  className="p-4 rounded-xl bg-navy-900/80 border border-slate-800 space-y-4"
                >
                  <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
                    <div className="space-y-1">
                      <div className="flex items-center gap-2">
                        <StatusBadge label={`Week ${item.week_number}`} variant="info" />
                        {item.resource_type && (
                          <StatusBadge label={item.resource_type.toUpperCase()} variant="neutral" />
                        )}
                        <span className="text-xs text-slate-400">{item.provider}</span>
                      </div>
                      <h4 className="text-base font-semibold text-white">
                        {item.resource_title || item.phase_title}
                      </h4>
                      <p className="text-xs text-slate-300">{item.rationale}</p>
                      <div className="flex flex-wrap items-center gap-3 pt-1">
                        {item.resource_url && (
                          <a
                            href={item.resource_url}
                            target="_blank"
                            rel="noreferrer"
                            onClick={() => handleOpenResource(item)}
                            className="inline-flex items-center gap-1 text-xs text-cyan-300 hover:underline"
                          >
                            Open &amp; Start Course <ExternalLink className="w-3 h-3" />
                          </a>
                        )}
                        {(item.youtube_url || item.theory_notes) && (
                          <button
                            type="button"
                            onClick={() => {
                              if (!isExpanded) handleOpenResource(item);
                              setExpandedStepId(isExpanded ? null : item.id);
                            }}
                            className="inline-flex items-center gap-1.5 text-xs px-2.5 py-1 rounded-lg bg-rose-500/15 border border-rose-400/30 text-rose-300 hover:bg-rose-500/25 transition-colors"
                          >
                            <PlayCircle className="w-3.5 h-3.5" />
                            <span>{isExpanded ? "Hide Video & Theory" : "Watch Video & Read Theory"}</span>
                            <ChevronDown
                              className={`w-3.5 h-3.5 transition-transform ${isExpanded ? "rotate-180" : ""}`}
                            />
                          </button>
                        )}
                      </div>
                    </div>

                    <div className="flex flex-col items-end gap-2 shrink-0">
                      <div className="flex items-center gap-2">
                        <StatusBadge
                          label={
                            item.status === "completed"
                              ? "Completed • 100%"
                              : item.status === "in_progress"
                                ? "In Progress • 50%"
                                : "Pending • 0%"
                          }
                          variant={
                            item.status === "completed"
                              ? "success"
                              : item.status === "in_progress"
                                ? "info"
                                : "neutral"
                          }
                        />
                        {item.status === "completed" && (
                          <CheckCircle2 className="w-5 h-5 text-emerald-400" />
                        )}
                      </div>
                      {item.status !== "completed" && (
                        <Link
                          to="/assessments"
                          className="inline-flex items-center gap-1 text-[11px] text-purple-300 hover:text-purple-200 hover:underline"
                        >
                          Pass Assessment to Complete <ArrowRight className="w-3 h-3" />
                        </Link>
                      )}
                    </div>
                  </div>

                  {isExpanded && (
                    <div className="grid grid-cols-1 lg:grid-cols-12 gap-4 pt-3 border-t border-slate-800/80">
                      {stepVideoId && (
                        <div className="lg:col-span-6 aspect-video rounded-xl overflow-hidden bg-black border border-slate-800">
                          <iframe
                            className="w-full h-full"
                            src={`https://www.youtube-nocookie.com/embed/${stepVideoId}?rel=0`}
                            title={item.resource_title || item.phase_title}
                            allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture"
                            allowFullScreen
                          />
                        </div>
                      )}
                      <div className={stepVideoId ? "lg:col-span-6 flex flex-col justify-between space-y-3" : "lg:col-span-12 space-y-3"}>
                        <div className="p-3.5 rounded-xl bg-navy-950/80 border border-slate-800 space-y-1.5">
                          <p className="text-xs font-semibold text-cyan-300 flex items-center gap-1.5">
                            <BookOpen className="w-3.5 h-3.5" /> Theory &amp; Study Guide
                          </p>
                          <p className="text-xs text-slate-200 leading-relaxed">
                            {item.theory_notes || item.rationale}
                          </p>
                        </div>
                        {item.youtube_url && (
                          <a
                            href={item.youtube_url}
                            target="_blank"
                            rel="noreferrer"
                            className="inline-flex items-center gap-1.5 text-xs text-rose-300 hover:underline self-start"
                          >
                            <PlayCircle className="w-3.5 h-3.5" /> Open Video on YouTube <ExternalLink className="w-3 h-3" />
                          </a>
                        )}
                      </div>
                    </div>
                  )}
                </div>
              );
            })}
          </div>
        </GlassCard>
      ) : (
        <GlassCard className="text-center py-10">
          <p className="text-sm text-slate-300">
            No roadmap generated yet. Select a target career above and click &ldquo;Generate Roadmap&rdquo;.
          </p>
        </GlassCard>
      )}

      <GlassCard>
        {resumeCourses.length > 0 && (
          <div className="mb-6 pb-5 border-b border-slate-800 space-y-3">
            <div className="flex items-center justify-between gap-2">
              <h3 className="text-sm font-semibold text-white flex items-center gap-2">
                <Sparkles className="w-4 h-4 text-cyan-300" />
                Recommended Courses Based on Your Resume
              </h3>
              <Link to="/profile" className="text-xs text-cyan-300 hover:underline">
                Update Resume →
              </Link>
            </div>
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-3">
              {resumeCourses.slice(0, 6).map((course) => (
                <div
                  key={course.resource_id}
                  className="p-3 rounded-xl bg-navy-900/80 border border-cyan-500/25 space-y-1.5"
                >
                  <div className="flex items-center justify-between gap-2">
                    <StatusBadge label={course.resource_type.toUpperCase()} variant="info" />
                    <span className="text-[11px] text-slate-400">{course.duration_hours} hrs</span>
                  </div>
                  <h4 className="text-xs font-semibold text-white">{course.title}</h4>
                  <p className="text-[11px] text-cyan-200/90">{course.match_reason}</p>
                  {course.url && (
                    <a
                      href={course.url}
                      target="_blank"
                      rel="noreferrer"
                      className="inline-flex items-center gap-1 text-[11px] text-cyan-300 hover:underline pt-1"
                    >
                      Open Course <ExternalLink className="w-3 h-3" />
                    </a>
                  )}
                </div>
              ))}
            </div>
          </div>
        )}

        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 mb-4">
          <h3 className="text-base font-semibold text-white flex items-center gap-2">
            <BookOpen className="w-4 h-4 text-cyan-400" />
            Curated Learning Catalog
          </h3>
          <Link to="/resources" className="text-xs text-cyan-300 hover:underline">
            Open PDF Study Materials & Offline Library →
          </Link>
          <div className="flex flex-wrap items-center gap-2.5">
            <button
              type="button"
              onClick={() => setOnlyYouTube((prev) => !prev)}
              className={`inline-flex items-center gap-1.5 text-xs px-3 py-2 rounded-xl border transition-colors ${
                onlyYouTube
                  ? "bg-rose-500/20 border-rose-400/50 text-rose-200"
                  : "bg-navy-900/70 border-slate-700 text-slate-300 hover:border-slate-500"
              }`}
            >
              <PlayCircle className="w-3.5 h-3.5 text-rose-400" />
              YouTube Videos Only
            </button>
            <select
              value={resourceFilter}
              onChange={(e) => setResourceFilter(e.target.value)}
              className="input-field w-44 text-xs"
            >
              <option value="">All Resource Types</option>
              <option value="course">Courses</option>
              <option value="project">Projects</option>
              <option value="certification">Certifications</option>
              <option value="article">Articles</option>
            </select>
          </div>
        </div>

        <YouTubeStudySection
          items={resources.filter((r) => !onlyYouTube || Boolean(r.youtube_url))}
          heading="Interactive Video & Theory Library"
          subtitle="Click any resource card below to play its YouTube video and read its core concepts directly inside this page."
        />
      </GlassCard>
    </div>
  );
}
