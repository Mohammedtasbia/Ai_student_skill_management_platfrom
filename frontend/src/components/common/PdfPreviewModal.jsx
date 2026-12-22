import { useEffect, useState } from "react";
import { Download, FileText, HardDriveDownload, WifiOff, X } from "lucide-react";
import { formatBytes } from "../../utils/offlineLibrary";
import { StatusBadge } from "./UIPrimitives";

export function PdfPreviewModal({
  open,
  material,
  blob,
  isOfflineSource = false,
  onClose,
  onDownloadDevice,
  onSaveOffline,
}) {
  const [objectUrl, setObjectUrl] = useState("");

  useEffect(() => {
    if (!open || !blob) {
      setObjectUrl("");
      return;
    }
    const url = URL.createObjectURL(blob);
    setObjectUrl(url);
    return () => {
      URL.revokeObjectURL(url);
    };
  }, [open, blob]);

  if (!open || !material) return null;

  return (
    <div
      className="fixed inset-0 z-50 bg-black/80 backdrop-blur-sm flex items-center justify-center p-3 sm:p-6"
      role="dialog"
      aria-modal="true"
      aria-label={`Preview ${material.title}`}
    >
      <div className="w-full max-w-5xl h-[88vh] bg-navy-900 border border-cyan-500/35 rounded-2xl shadow-2xl flex flex-col overflow-hidden">
        <div className="px-4 py-3 border-b border-slate-800 flex flex-wrap items-center justify-between gap-3 bg-navy-950/80">
          <div className="flex items-center gap-3 min-w-0">
            <div className="w-9 h-9 rounded-xl bg-rose-500/20 border border-rose-400/40 flex items-center justify-center shrink-0">
              <FileText className="w-5 h-5 text-rose-300" />
            </div>
            <div className="min-w-0">
              <div className="flex items-center gap-2">
                <h3 className="text-sm font-semibold text-white truncate">{material.title}</h3>
                {isOfflineSource && (
                  <StatusBadge label="Reading Offline" variant="success" />
                )}
              </div>
              <p className="text-xs text-slate-400 truncate">
                {material.subject_name} • {material.semester} • {formatBytes(material.file_size_bytes)}
                {material.page_count ? ` • ${material.page_count} page(s)` : ""}
              </p>
            </div>
          </div>

          <div className="flex items-center gap-2">
            {onSaveOffline && !isOfflineSource && material.can_download !== false && (
              <button
                type="button"
                onClick={() => onSaveOffline(material)}
                className="btn-secondary text-xs py-1.5 px-3"
              >
                <HardDriveDownload className="w-3.5 h-3.5 text-cyan-300" />
                Save Offline
              </button>
            )}
            {onDownloadDevice && material.can_download !== false && (
              <button
                type="button"
                onClick={() => onDownloadDevice(material, blob)}
                className="btn-primary text-xs py-1.5 px-3"
              >
                <Download className="w-3.5 h-3.5" />
                Download PDF
              </button>
            )}
            <button
              type="button"
              onClick={onClose}
              aria-label="Close PDF preview"
              className="p-2 rounded-xl text-slate-300 hover:bg-slate-800 hover:text-white"
            >
              <X className="w-5 h-5" />
            </button>
          </div>
        </div>

        <div className="flex-1 bg-slate-950 relative">
          {objectUrl ? (
            <iframe
              title={material.title}
              src={`${objectUrl}#toolbar=1&navpanes=0`}
              className="w-full h-full border-0"
            />
          ) : (
            <div className="w-full h-full flex flex-col items-center justify-center text-slate-400 text-sm gap-2 p-6 text-center">
              <WifiOff className="w-8 h-8 text-slate-500" />
              <p>Loading PDF document...</p>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
