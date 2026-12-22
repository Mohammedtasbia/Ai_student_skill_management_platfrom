import { useEffect } from "react";
import { ExternalLink, PlayCircle, X } from "lucide-react";

/**
 * Extract the 11-character YouTube video ID from watch, youtu.be, shorts, or embed URLs.
 */
export function extractYouTubeId(url) {
  if (!url || typeof url !== "string") return null;
  try {
    const parsed = new URL(url);
    const host = parsed.hostname.replace(/^www\./, "").toLowerCase();
    if (host === "youtu.be") {
      const id = parsed.pathname.split("/").filter(Boolean)[0];
      return id || null;
    }
    if (host.endsWith("youtube.com") || host.endsWith("youtube-nocookie.com")) {
      const vParam = parsed.searchParams.get("v");
      if (vParam) return vParam;
      const parts = parsed.pathname.split("/").filter(Boolean);
      if (parts.length >= 2 && ["embed", "shorts", "live"].includes(parts[0])) {
        return parts[1];
      }
    }
  } catch {
    return null;
  }
  return null;
}

/**
 * Modal displaying an embedded YouTube reference player with an external YouTube fallback link.
 */
export function YouTubeModal({ video, onClose }) {
  useEffect(() => {
    if (!video) return undefined;
    const onKeyDown = (e) => {
      if (e.key === "Escape") onClose();
    };
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, [video, onClose]);

  if (!video) return null;

  const videoId = extractYouTubeId(video.youtubeUrl);

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/80 backdrop-blur-sm p-4"
      role="dialog"
      aria-modal="true"
      aria-label={video.title || "YouTube Reference Video"}
      onClick={onClose}
    >
      <div
        className="w-full max-w-3xl rounded-2xl bg-navy-900 border border-slate-700/80 shadow-2xl overflow-hidden"
        onClick={(e) => e.stopPropagation()}
      >
        <div className="flex items-center justify-between px-5 py-3.5 border-b border-slate-800">
          <div className="flex items-center gap-2.5 min-w-0">
            <PlayCircle className="w-5 h-5 text-rose-400 shrink-0" />
            <div className="min-w-0">
              <h3 className="text-sm font-semibold text-white truncate">{video.title}</h3>
              {video.subtitle && (
                <p className="text-xs text-slate-400 truncate">{video.subtitle}</p>
              )}
            </div>
          </div>
          <div className="flex items-center gap-2 shrink-0">
            <a
              href={video.youtubeUrl}
              target="_blank"
              rel="noreferrer"
              className="btn-secondary text-xs py-1.5 px-3"
            >
              Open on YouTube <ExternalLink className="w-3.5 h-3.5" />
            </a>
            <button
              type="button"
              onClick={onClose}
              className="p-1.5 rounded-lg text-slate-400 hover:text-white hover:bg-slate-800"
              aria-label="Close video modal"
            >
              <X className="w-4 h-4" />
            </button>
          </div>
        </div>

        <div className="bg-black">
          {videoId ? (
            <div className="aspect-video w-full">
              <iframe
                className="w-full h-full"
                src={`https://www.youtube-nocookie.com/embed/${videoId}?rel=0`}
                title={video.title || "YouTube Reference Video"}
                allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture"
                allowFullScreen
              />
            </div>
          ) : (
            <div className="p-10 text-center space-y-3">
              <p className="text-sm text-slate-300">
                This YouTube reference link opens directly on YouTube.
              </p>
              <a
                href={video.youtubeUrl}
                target="_blank"
                rel="noreferrer"
                className="btn-primary text-xs inline-flex"
              >
                Watch on YouTube <ExternalLink className="w-3.5 h-3.5" />
              </a>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
