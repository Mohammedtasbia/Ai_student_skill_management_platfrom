import { useEffect, useRef, useState } from "react";
import { BookOpen, Clock, ExternalLink, Play, PlayCircle, Sparkles } from "lucide-react";
import { StatusBadge } from "./UIPrimitives";
import { extractYouTubeId } from "./YouTubeModal";

/**
 * Render inline backtick spans cleanly as subtle code chips instead of raw markdown characters.
 */
function FormattedTheoryText({ text }) {
  if (!text) return null;
  const parts = String(text).split(/(`[^`]+`)/g);
  return (
    <>
      {parts.map((part, idx) => {
        if (part.startsWith("`") && part.endsWith("`") && part.length > 2) {
          return (
            <code
              key={idx}
              className="mx-0.5 px-1.5 py-0.5 rounded bg-slate-800/90 border border-slate-700/80 text-cyan-200 font-mono text-[11px]"
            >
              {part.slice(1, -1)}
            </code>
          );
        }
        return <span key={idx}>{part}</span>;
      })}
    </>
  );
}

/**
 * Pro master-detail YouTube video theater paired with formatted study theory and a clean playlist sidebar.
 */
export function YouTubeStudySection({
  items = [],
  heading = "Video & Theory Learning Studio",
  subtitle = "Select any lesson from the playlist to watch in-page and review core technical concepts.",
}) {
  const videoItems = items.filter((item) => Boolean(item.youtube_url));
  const [selectedId, setSelectedId] = useState(videoItems[0]?.id || null);
  const playerRef = useRef(null);

  useEffect(() => {
    if (!videoItems.length) {
      setSelectedId(null);
      return;
    }
    if (!videoItems.some((v) => v.id === selectedId)) {
      setSelectedId(videoItems[0].id);
    }
  }, [items]);

  if (!videoItems.length) return null;

  const activeItem = videoItems.find((v) => v.id === selectedId) || videoItems[0];
  const activeVideoId = extractYouTubeId(activeItem.youtube_url);

  const handleSelectVideo = (item) => {
    setSelectedId(item.id);
    playerRef.current?.scrollIntoView({ behavior: "smooth", block: "nearest" });
  };

  return (
    <div className="space-y-4">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2">
        <div>
          <h3 className="text-base font-semibold text-white flex items-center gap-2">
            <PlayCircle className="w-4 h-4 text-cyan-400" />
            {heading}
          </h3>
          <p className="text-xs text-slate-400 mt-0.5">{subtitle}</p>
        </div>
        <span className="text-[11px] font-medium text-cyan-300 bg-cyan-500/10 border border-cyan-400/25 px-3 py-1 rounded-full self-start sm:self-auto">
          {videoItems.length} Curated Lessons
        </span>
      </div>

      {/* Master-Detail Cinema Player + Curriculum Playlist */}
      <div
        ref={playerRef}
        className="grid grid-cols-1 xl:grid-cols-12 gap-5 items-start"
      >
        {/* Left: Cinema Player + Active Theory & Controls */}
        <div className="xl:col-span-7 rounded-2xl bg-navy-900/90 border border-slate-800/90 overflow-hidden shadow-xl">
          <div className="bg-black border-b border-slate-800/80">
            {activeVideoId ? (
              <div className="aspect-video w-full">
                <iframe
                  key={activeVideoId}
                  className="w-full h-full"
                  src={`https://www.youtube-nocookie.com/embed/${activeVideoId}?rel=0`}
                  title={activeItem.title}
                  allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture"
                  allowFullScreen
                />
              </div>
            ) : (
              <div className="aspect-video w-full flex flex-col items-center justify-center p-6 text-center space-y-3">
                <p className="text-sm text-slate-300">Open this video resource directly:</p>
                <a
                  href={activeItem.youtube_url}
                  target="_blank"
                  rel="noreferrer"
                  className="btn-primary text-xs"
                >
                  Watch on YouTube <ExternalLink className="w-3.5 h-3.5" />
                </a>
              </div>
            )}
          </div>

          <div className="p-5 space-y-4">
            <div className="flex flex-col sm:flex-row sm:items-start justify-between gap-3">
              <div className="space-y-1.5">
                <div className="flex flex-wrap items-center gap-2">
                  {activeItem.resource_type && (
                    <StatusBadge label={activeItem.resource_type.toUpperCase()} variant="info" />
                  )}
                  {activeItem.difficulty && (
                    <StatusBadge label={activeItem.difficulty} variant="neutral" />
                  )}
                  {activeItem.duration_hours && (
                    <span className="inline-flex items-center gap-1 text-xs text-slate-400">
                      <Clock className="w-3.5 h-3.5 text-cyan-400" />
                      {activeItem.duration_hours} hrs
                    </span>
                  )}
                </div>
                <h4 className="text-base font-bold text-white leading-snug">{activeItem.title}</h4>
                <p className="text-xs text-cyan-300">{activeItem.provider}</p>
              </div>

              <div className="flex flex-wrap items-center gap-2 shrink-0">
                {activeItem.url && (
                  <a
                    href={activeItem.url}
                    target="_blank"
                    rel="noreferrer"
                    className="btn-secondary text-xs py-1.5 px-3"
                  >
                    Course / Docs <ExternalLink className="w-3.5 h-3.5" />
                  </a>
                )}
                <a
                  href={activeItem.youtube_url}
                  target="_blank"
                  rel="noreferrer"
                  className="inline-flex items-center gap-1.5 text-xs px-3 py-1.5 rounded-xl bg-slate-800/90 border border-slate-700 text-slate-200 hover:border-cyan-400/50 hover:text-white transition"
                >
                  YouTube <ExternalLink className="w-3 h-3" />
                </a>
              </div>
            </div>

            {activeItem.skill_names?.length > 0 && (
              <div className="flex flex-wrap gap-1.5">
                {activeItem.skill_names.map((sk) => (
                  <span
                    key={sk}
                    className="text-[11px] px-2.5 py-0.5 rounded-full bg-electric-500/12 border border-electric-400/25 text-cyan-200"
                  >
                    {sk}
                  </span>
                ))}
              </div>
            )}

            <div className="p-4 rounded-xl bg-navy-950/85 border border-slate-800/90 space-y-2">
              <p className="text-xs font-semibold text-cyan-300 flex items-center gap-1.5">
                <BookOpen className="w-3.5 h-3.5" />
                Theory &amp; Core Concepts
              </p>
              <p className="text-xs text-slate-200 leading-relaxed">
                <FormattedTheoryText text={activeItem.theory_notes || activeItem.description} />
              </p>
              {activeItem.theory_notes && activeItem.description && (
                <p className="text-[11px] text-slate-400 pt-2 border-t border-slate-800/80 flex items-start gap-1.5">
                  <Sparkles className="w-3.5 h-3.5 text-cyan-400 shrink-0 mt-0.5" />
                  <span>{activeItem.description}</span>
                </p>
              )}
            </div>
          </div>
        </div>

        {/* Right: Clean Scrollable Lesson Playlist */}
        <div className="xl:col-span-5 rounded-2xl bg-navy-900/85 border border-slate-800/90 overflow-hidden flex flex-col">
          <div className="px-4 py-3 border-b border-slate-800/90 flex items-center justify-between bg-navy-950/60">
            <span className="text-xs font-semibold text-white tracking-wide uppercase">
              Curriculum Playlist
            </span>
            <span className="text-[11px] text-slate-400">
              {videoItems.findIndex((v) => v.id === activeItem.id) + 1} / {videoItems.length}
            </span>
          </div>

          <div className="divide-y divide-slate-800/60 max-h-[540px] overflow-y-auto">
            {videoItems.map((vid, idx) => {
              const thumbId = extractYouTubeId(vid.youtube_url);
              const isSelected = vid.id === activeItem.id;
              return (
                <button
                  key={vid.id}
                  type="button"
                  onClick={() => handleSelectVideo(vid)}
                  className={`w-full text-left p-3 flex items-center gap-3.5 transition-colors ${
                    isSelected
                      ? "bg-cyan-500/12 border-l-2 border-l-cyan-400"
                      : "hover:bg-slate-800/40 border-l-2 border-l-transparent"
                  }`}
                >
                  <span className="text-[11px] font-mono text-slate-500 w-4 shrink-0 text-center">
                    {isSelected ? (
                      <Play className="w-3.5 h-3.5 text-cyan-400 fill-cyan-400 mx-auto" />
                    ) : (
                      idx + 1
                    )}
                  </span>

                  {thumbId && (
                    <div className="w-24 h-14 rounded-lg overflow-hidden bg-black border border-slate-800 shrink-0 relative">
                      <img
                        src={`https://i.ytimg.com/vi/${thumbId}/mqdefault.jpg`}
                        alt={vid.title}
                        className="w-full h-full object-cover opacity-90"
                        loading="lazy"
                      />
                    </div>
                  )}

                  <div className="min-w-0 flex-1 space-y-1">
                    <div className="flex items-center justify-between gap-2">
                      <span className="text-[10px] font-semibold uppercase tracking-wider text-cyan-300 truncate">
                        {vid.resource_type || "Lesson"}
                        {vid.duration_hours ? ` • ${vid.duration_hours}h` : ""}
                      </span>
                      {isSelected && (
                        <span className="text-[10px] font-semibold text-emerald-300 shrink-0">
                          Now Playing
                        </span>
                      )}
                    </div>
                    <p
                      className={`text-xs font-semibold line-clamp-1 ${
                        isSelected ? "text-white" : "text-slate-200"
                      }`}
                    >
                      {vid.title}
                    </p>
                    <p className="text-[11px] text-slate-400 line-clamp-1">
                      {vid.provider}
                      {vid.skill_names?.length ? ` • ${vid.skill_names.slice(0, 2).join(", ")}` : ""}
                    </p>
                  </div>
                </button>
              );
            })}
          </div>
        </div>
      </div>
    </div>
  );
}
