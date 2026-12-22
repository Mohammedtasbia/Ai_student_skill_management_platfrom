import { useCallback, useEffect, useMemo, useState } from "react";
import { useSearchParams } from "react-router-dom";
import {
  BookOpen,
  CheckCircle2,
  Download,
  Eye,
  FileText,
  FolderOpen,
  HardDrive,
  HardDriveDownload,
  Lock,
  RefreshCw,
  Search,
  Sparkles,
  Trash2,
  WifiOff,
  Zap,
} from "lucide-react";
import { roadmapApi, studyMaterialApi } from "../../api/endpoints";
import { PdfPreviewModal } from "../../components/common/PdfPreviewModal";
import { GlassCard, StatusBadge } from "../../components/common/UIPrimitives";
import { YouTubeStudySection } from "../../components/common/YouTubeStudySection";
import { extractApiError } from "../../utils/errorHelpers";
import {
  formatBytes,
  getOfflineMaterial,
  getOfflineStorageStats,
  listOfflineMaterials,
  removeOfflineMaterial,
  saveMaterialOffline,
  triggerDeviceBlobDownload,
} from "../../utils/offlineLibrary";

const SEMESTERS = [
  "Semester 1",
  "Semester 2",
  "Semester 3",
  "Semester 4",
  "Semester 5",
  "Semester 6",
  "Semester 7",
  "Semester 8",
];

function MaterialThumbnail({ material, offlineItem }) {
  const [thumbUrl, setThumbUrl] = useState("");

  useEffect(() => {
    let active = true;
    let created = "";

    const loadThumb = async () => {
      if (offlineItem?.thumbnail_blob) {
        created = URL.createObjectURL(offlineItem.thumbnail_blob);
        if (active) setThumbUrl(created);
        return;
      }
      if (!material?.has_thumbnail || (typeof navigator !== "undefined" && !navigator.onLine)) {
        return;
      }
      try {
        const res = await studyMaterialApi.fetchThumbnailBlob(material.id);
        created = URL.createObjectURL(res.data);
        if (active) setThumbUrl(created);
      } catch {
        // Fallback to styled PDF badge cleanly
      }
    };
    loadThumb();

    return () => {
      active = false;
      if (created) URL.revokeObjectURL(created);
    };
  }, [material?.id, material?.has_thumbnail, offlineItem?.thumbnail_blob]);

  if (thumbUrl) {
    return (
      <img
        src={thumbUrl}
        alt={material.title}
        className="w-16 h-20 rounded-xl object-cover border border-slate-700/80 shrink-0"
      />
    );
  }

  return (
    <div className="w-16 h-20 rounded-xl bg-gradient-to-br from-rose-500/90 via-rose-600 to-red-700 border border-rose-300/40 flex flex-col items-center justify-center shrink-0 shadow-md">
      <FileText className="w-6 h-6 text-white mb-0.5" />
      <span className="text-[10px] font-extrabold tracking-wider text-white">PDF</span>
    </div>
  );
}

export function LearningResourceCenter({ initialTab = "pdfs" }) {
  const [searchParams] = useSearchParams();
  const [activeTab, setActiveTab] = useState(searchParams.get("tab") || initialTab);
  const [isOnline, setIsOnline] = useState(
    typeof navigator !== "undefined" ? navigator.onLine : true
  );

  // Filters
  const [searchQuery, setSearchQuery] = useState(searchParams.get("q") || "");
  const [selectedSubject, setSelectedSubject] = useState("");
  const [selectedSemester, setSelectedSemester] = useState("");
  const [selectedCategory, setSelectedCategory] = useState("");

  // Online catalog & metadata
  const [materials, setMaterials] = useState([]);
  const [subjects, setSubjects] = useState([]);
  const [categories, setCategories] = useState([]);
  const [onlineResources, setOnlineResources] = useState([]);
  const [myDownloads, setMyDownloads] = useState([]);

  // Offline IndexedDB catalog
  const [offlineItems, setOfflineItems] = useState([]);
  const [storageStats, setStorageStats] = useState({
    count: 0,
    usedBytes: 0,
    quotaBytes: 1024 * 1024 * 1024,
    usedPercent: 0,
  });

  // Preview Modal
  const [previewState, setPreviewState] = useState({
    open: false,
    material: null,
    blob: null,
    isOfflineSource: false,
  });

  const [loading, setLoading] = useState(true);
  const [busyId, setBusyId] = useState("");
  const [error, setError] = useState("");
  const [toast, setToast] = useState("");

  useEffect(() => {
    setActiveTab(searchParams.get("tab") || initialTab);
  }, [initialTab, searchParams]);

  useEffect(() => {
    const onOnline = () => setIsOnline(true);
    const onOffline = () => setIsOnline(false);
    window.addEventListener("online", onOnline);
    window.addEventListener("offline", onOffline);
    return () => {
      window.removeEventListener("online", onOnline);
      window.removeEventListener("offline", onOffline);
    };
  }, []);

  const flashToast = (msg) => {
    setToast(msg);
    setTimeout(() => setToast(""), 4500);
  };

  const refreshOfflineLibrary = useCallback(async () => {
    const [items, stats] = await Promise.all([
      listOfflineMaterials(),
      getOfflineStorageStats(),
    ]);
    setOfflineItems(items);
    setStorageStats(stats);
  }, []);

  const loadAll = useCallback(async () => {
    setLoading(true);
    setError("");
    await refreshOfflineLibrary();

    if (typeof navigator !== "undefined" && !navigator.onLine) {
      setLoading(false);
      return;
    }

    try {
      const [matsRes, subjRes, catRes, onlineRes, dlRes] = await Promise.all([
        studyMaterialApi.list(),
        studyMaterialApi.listSubjects(),
        studyMaterialApi.listCategories(),
        roadmapApi.listResources().catch(() => ({ data: [] })),
        studyMaterialApi.myDownloads().catch(() => ({ data: [] })),
      ]);
      setMaterials(matsRes.data || []);
      setSubjects(subjRes.data || []);
      setCategories(catRes.data || []);
      setOnlineResources(onlineRes.data || []);
      setMyDownloads(dlRes.data || []);
    } catch (err) {
      setError(
        extractApiError(
          err,
          "Could not reach online library. Your Offline Study Library remains accessible."
        )
      );
    } finally {
      setLoading(false);
    }
  }, [refreshOfflineLibrary]);

  useEffect(() => {
    loadAll();
  }, [loadAll]);

  const offlineMap = useMemo(() => {
    const map = {};
    for (const item of offlineItems) {
      map[item.id] = item;
    }
    return map;
  }, [offlineItems]);

  const filteredMaterials = useMemo(() => {
    const q = searchQuery.trim().toLowerCase();
    return materials.filter((m) => {
      if (selectedSubject && m.subject_id !== selectedSubject) return false;
      if (selectedSemester && m.semester !== selectedSemester) return false;
      if (selectedCategory && m.category_id !== selectedCategory) return false;
      if (!q) return true;
      return (
        m.title.toLowerCase().includes(q) ||
        m.subject_name.toLowerCase().includes(q) ||
        m.topic.toLowerCase().includes(q) ||
        m.description.toLowerCase().includes(q)
      );
    });
  }, [materials, searchQuery, selectedSubject, selectedSemester, selectedCategory]);

  const filteredOffline = useMemo(() => {
    const q = searchQuery.trim().toLowerCase();
    return offlineItems.filter((item) => {
      if (selectedSemester && item.semester !== selectedSemester) return false;
      if (!q) return true;
      return (
        item.title.toLowerCase().includes(q) ||
        (item.subject_name || "").toLowerCase().includes(q) ||
        (item.topic || "").toLowerCase().includes(q)
      );
    });
  }, [offlineItems, searchQuery, selectedSemester]);

  const subjectGrouped = useMemo(() => {
    const groups = {};
    for (const m of filteredMaterials) {
      const key = m.subject_name || "General";
      if (!groups[key]) groups[key] = [];
      groups[key].push(m);
    }
    return Object.entries(groups);
  }, [filteredMaterials]);

  const handlePreviewMaterial = async (material) => {
    setBusyId(`preview-${material.id}`);
    setError("");
    try {
      const cached = await getOfflineMaterial(material.id);
      if (cached?.blob && (!isOnline || activeTab === "offline")) {
        setPreviewState({
          open: true,
          material: cached,
          blob: cached.blob,
          isOfflineSource: true,
        });
        return;
      }
      if (!isOnline && cached?.blob) {
        setPreviewState({
          open: true,
          material: cached,
          blob: cached.blob,
          isOfflineSource: true,
        });
        return;
      }
      const res = await studyMaterialApi.fetchPreviewBlob(material.id);
      setPreviewState({
        open: true,
        material,
        blob: res.data,
        isOfflineSource: false,
      });
    } catch (err) {
      const cached = await getOfflineMaterial(material.id);
      if (cached?.blob) {
        setPreviewState({
          open: true,
          material: cached,
          blob: cached.blob,
          isOfflineSource: true,
        });
      } else {
        setError(extractApiError(err, "Unable to preview PDF document."));
      }
    } finally {
      setBusyId("");
    }
  };

  const handleDownloadAndCache = async (material, preloadedBlob = null) => {
    setBusyId(`dl-${material.id}`);
    setError("");
    try {
      let pdfBlob = preloadedBlob;
      if (!pdfBlob) {
        const cached = await getOfflineMaterial(material.id);
        if (!isOnline && cached?.blob) {
          pdfBlob = cached.blob;
        } else {
          const res = await studyMaterialApi.downloadBlob(material.id, "download");
          pdfBlob = res.data;
        }
      }
      triggerDeviceBlobDownload(pdfBlob, material.file_name);

      // Also store locally in IndexedDB for instant offline access
      let thumbBlob = null;
      if (material.has_thumbnail && isOnline) {
        try {
          const tRes = await studyMaterialApi.fetchThumbnailBlob(material.id);
          thumbBlob = tRes.data;
        } catch {
          // Thumbnail is optional offline
        }
      }
      await saveMaterialOffline(material, pdfBlob, thumbBlob);
      await refreshOfflineLibrary();
      if (isOnline) {
        const dlRes = await studyMaterialApi.myDownloads().catch(() => null);
        if (dlRes?.data) setMyDownloads(dlRes.data);
      }
      flashToast(`Downloaded "${material.title}" and saved to Offline Study Library.`);
    } catch (err) {
      setError(extractApiError(err, "Download failed or you do not have permission."));
    } finally {
      setBusyId("");
    }
  };

  const handleSaveOfflineOnly = async (material) => {
    setBusyId(`offline-${material.id}`);
    setError("");
    try {
      const res = await studyMaterialApi.downloadBlob(material.id, "offline");
      let thumbBlob = null;
      if (material.has_thumbnail) {
        try {
          const tRes = await studyMaterialApi.fetchThumbnailBlob(material.id);
          thumbBlob = tRes.data;
        } catch {
          // Optional
        }
      }
      await saveMaterialOffline(material, res.data, thumbBlob);
      await refreshOfflineLibrary();
      flashToast(`Saved "${material.title}" for offline reading.`);
    } catch (err) {
      setError(extractApiError(err, "Could not save material for offline reading."));
    } finally {
      setBusyId("");
    }
  };

  const handleDownloadAllOffline = async () => {
    const targets = filteredMaterials.filter(
      (m) =>
        m.can_download &&
        (!offlineMap[m.id] || offlineMap[m.id].file_size_bytes !== m.file_size_bytes)
    );
    if (!targets.length) {
      flashToast("All visible materials are already up to date in your Offline Library.");
      return;
    }
    setBusyId("download-all");
    setError("");
    let savedCount = 0;
    for (const mat of targets) {
      try {
        const res = await studyMaterialApi.downloadBlob(mat.id, "offline");
        await saveMaterialOffline(mat, res.data, null);
        savedCount += 1;
      } catch {
        // Continue saving remaining authorized materials
      }
    }
    await refreshOfflineLibrary();
    setBusyId("");
    flashToast(`Saved ${savedCount} PDF study material(s) to Offline Study Library.`);
  };

  const handleDeleteOfflineCopy = async (id, title) => {
    setBusyId(`rm-off-${id}`);
    await removeOfflineMaterial(id);
    await refreshOfflineLibrary();
    setBusyId("");
    flashToast(`Removed offline copy of "${title}".`);
  };

  return (
    <div className="space-y-6">
      {/* Top Hero Banner matching reference layout */}
      <div className="relative overflow-hidden rounded-2xl p-5 sm:p-6 bg-gradient-to-r from-navy-900 via-electric-600/25 to-purple-600/30 border border-cyan-400/30 shadow-xl flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div className="flex items-center gap-4">
          <div className="w-12 h-12 rounded-2xl bg-gradient-to-br from-cyan-400/30 to-electric-500/30 border border-cyan-400/40 flex items-center justify-center shrink-0">
            <BookOpen className="w-6 h-6 text-cyan-300" />
          </div>
          <div>
            <h1 className="text-xl sm:text-2xl font-bold text-white tracking-tight">
              Learning Resource Center
            </h1>
            <p className="text-sm text-slate-300 mt-0.5">
              Access study materials, PDFs and online tutorials. Download anytime for offline reading!
            </p>
          </div>
        </div>
        <div className="flex items-center gap-2.5 shrink-0">
          {!isOnline && <StatusBadge label="Offline Mode Active" variant="warning" />}
          <div className="px-4 py-2.5 rounded-xl bg-gradient-to-r from-electric-500/80 to-purple-500/80 border border-cyan-300/30 text-white text-xs font-semibold flex items-center gap-2 shadow-glow">
            <HardDriveDownload className="w-4 h-4" />
            Learn Anytime, Online or Offline
          </div>
        </div>
      </div>

      {/* Navigation Tabs */}
      <div className="flex flex-wrap items-center gap-2">
        {[
          { key: "pdfs", label: "PDF Study Materials", icon: FileText, count: materials.length },
          { key: "online", label: "Online Resources", icon: Sparkles, count: onlineResources.length },
          { key: "downloads", label: "My Downloads", icon: Download, count: myDownloads.length },
          { key: "offline", label: "Offline Library", icon: WifiOff, count: offlineItems.length },
          { key: "subjects", label: "Subject Library", icon: FolderOpen },
        ].map((tab) => {
          const Icon = tab.icon;
          const active = activeTab === tab.key;
          return (
            <button
              key={tab.key}
              type="button"
              onClick={() => setActiveTab(tab.key)}
              className={`inline-flex items-center gap-2 px-4 py-2 rounded-xl text-xs font-semibold border transition ${
                active
                  ? "bg-gradient-to-r from-electric-500 via-purple-500 to-cyan-500 text-white border-cyan-300/40 shadow-glow"
                  : "bg-navy-900/80 text-slate-300 border-slate-700/80 hover:border-cyan-400/50 hover:text-white"
              }`}
            >
              <Icon className="w-3.5 h-3.5" />
              <span>{tab.label}</span>
              {typeof tab.count === "number" && (
                <span className="px-1.5 py-0.5 rounded-full text-[10px] bg-black/25">
                  {tab.count}
                </span>
              )}
            </button>
          );
        })}
      </div>

      {error && (
        <div className="p-3.5 rounded-xl bg-rose-500/15 border border-rose-500/40 text-rose-200 text-sm">
          {error}
        </div>
      )}
      {toast && (
        <div className="p-3.5 rounded-xl bg-emerald-500/15 border border-emerald-500/40 text-emerald-200 text-sm">
          {toast}
        </div>
      )}

      {/* Search & Filters Bar (shown on PDF, Offline, and Subject tabs) */}
      {(activeTab === "pdfs" || activeTab === "offline" || activeTab === "subjects") && (
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-12 gap-3">
          <div className="relative lg:col-span-5">
            <Search className="w-4 h-4 text-slate-400 absolute left-3.5 top-1/2 -translate-y-1/2" />
            <input
              type="text"
              placeholder="Search PDFs by title, subject or topic..."
              className="input-field pl-10"
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
            />
          </div>
          <select
            aria-label="Filter by Subject"
            className="input-field lg:col-span-2"
            value={selectedSubject}
            onChange={(e) => setSelectedSubject(e.target.value)}
          >
            <option value="">All Subjects</option>
            {subjects.map((s) => (
              <option key={s.id} value={s.id}>
                {s.name}
              </option>
            ))}
          </select>
          <select
            aria-label="Filter by Semester"
            className="input-field lg:col-span-2"
            value={selectedSemester}
            onChange={(e) => setSelectedSemester(e.target.value)}
          >
            <option value="">All Semesters</option>
            {SEMESTERS.map((sem) => (
              <option key={sem} value={sem}>
                {sem}
              </option>
            ))}
          </select>
          <select
            aria-label="Filter by Category"
            className="input-field lg:col-span-2"
            value={selectedCategory}
            onChange={(e) => setSelectedCategory(e.target.value)}
          >
            <option value="">All Categories</option>
            {categories.map((c) => (
              <option key={c.id} value={c.id}>
                {c.name}
              </option>
            ))}
          </select>
          <button
            type="button"
            onClick={loadAll}
            className="btn-secondary lg:col-span-1 justify-center"
            title="Refresh Library"
          >
            <RefreshCw className={`w-4 h-4 ${loading ? "animate-spin" : ""}`} />
            <span className="lg:hidden">Refresh</span>
          </button>
        </div>
      )}

      {/* Main Content Grid with Right Storage & Quick Actions Panel on PDF/Offline Tabs */}
      {(activeTab === "pdfs" || activeTab === "offline") && (
        <div className="grid grid-cols-1 xl:grid-cols-12 gap-5">
          <div className="xl:col-span-9">
            {activeTab === "pdfs" ? (
              filteredMaterials.length === 0 ? (
                <GlassCard className="py-12 text-center text-sm text-slate-400">
                  {!isOnline
                    ? "You are currently offline. Open the Offline Library tab to read your downloaded PDFs without internet."
                    : "No matching PDF study materials found. Adjust your search or filters."}
                </GlassCard>
              ) : (
                <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                  {filteredMaterials.map((mat) => {
                    const isCachedOffline = Boolean(offlineMap[mat.id]);
                    return (
                      <GlassCard key={mat.id} hover theme="blue" className="flex flex-col justify-between gap-4">
                        <div className="flex items-start gap-3.5">
                          <MaterialThumbnail material={mat} offlineItem={offlineMap[mat.id]} />
                          <div className="flex-1 min-w-0">
                            <div className="flex items-start justify-between gap-2">
                              <h3 className="text-sm font-bold text-white leading-snug">
                                {mat.title}
                              </h3>
                              <StatusBadge
                                label={isCachedOffline ? "Offline Ready" : "Published"}
                                variant={isCachedOffline ? "info" : "success"}
                              />
                            </div>
                            <p className="text-xs text-cyan-300 mt-1">
                              {mat.subject_name} | {mat.semester} • {mat.category_name}
                            </p>
                            <p className="text-[11px] text-slate-400 mt-1">
                              {formatBytes(mat.file_size_bytes)} •{" "}
                              {new Date(mat.created_at).toLocaleDateString()} • {mat.page_count} pg
                              {mat.user_downloaded ? " • Downloaded" : ""}
                            </p>
                            <p className="text-xs text-slate-300 mt-2 line-clamp-2">
                              {mat.description}
                            </p>
                          </div>
                        </div>

                        <div className="flex flex-wrap items-center gap-2 pt-1">
                          <button
                            type="button"
                            onClick={() => handlePreviewMaterial(mat)}
                            disabled={busyId === `preview-${mat.id}`}
                            className="btn-secondary text-xs py-2 px-3 flex-1"
                          >
                            <Eye className="w-3.5 h-3.5 text-cyan-300" />
                            Preview PDF
                          </button>

                          {mat.can_download ? (
                            <>
                              <button
                                type="button"
                                onClick={() => handleDownloadAndCache(mat)}
                                disabled={busyId === `dl-${mat.id}`}
                                className="btn-primary text-xs py-2 px-3 flex-1"
                              >
                                <Download className="w-3.5 h-3.5" />
                                Download
                              </button>
                              <button
                                type="button"
                                onClick={() =>
                                  isCachedOffline
                                    ? handleDeleteOfflineCopy(mat.id, mat.title)
                                    : handleSaveOfflineOnly(mat)
                                }
                                disabled={
                                  busyId === `offline-${mat.id}` || busyId === `rm-off-${mat.id}`
                                }
                                className={`px-2.5 py-2 rounded-xl text-xs border transition ${
                                  isCachedOffline
                                    ? "bg-emerald-500/15 border-emerald-400/40 text-emerald-300 hover:bg-rose-500/15 hover:text-rose-300 hover:border-rose-400/40"
                                    : "bg-navy-900/80 border-slate-700 text-slate-300 hover:border-cyan-400/50"
                                }`}
                                title={
                                  isCachedOffline
                                    ? "Saved in Offline Library (click to remove)"
                                    : "Save for Offline Reading"
                                }
                              >
                                {isCachedOffline ? (
                                  <CheckCircle2 className="w-4 h-4" />
                                ) : (
                                  <HardDriveDownload className="w-4 h-4" />
                                )}
                              </button>
                            </>
                          ) : (
                            <span className="inline-flex items-center gap-1 text-xs text-amber-300 px-2.5 py-1.5 rounded-xl bg-amber-500/10 border border-amber-500/30">
                              <Lock className="w-3.5 h-3.5" /> View Only
                            </span>
                          )}
                        </div>
                      </GlassCard>
                    );
                  })}
                </div>
              )
            ) : /* Offline Library Tab */ filteredOffline.length === 0 ? (
              <GlassCard className="py-12 text-center space-y-3">
                <WifiOff className="w-8 h-8 text-cyan-300 mx-auto" />
                <p className="text-sm text-white font-medium">
                  Your Offline Study Library is currently empty.
                </p>
                <p className="text-xs text-slate-400 max-w-md mx-auto">
                  Download or click Save Offline on any PDF study material while online to open and
                  read it here anytime without internet connectivity.
                </p>
              </GlassCard>
            ) : (
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                {filteredOffline.map((item) => (
                  <GlassCard key={item.id} hover theme="cyan" className="flex flex-col justify-between gap-4">
                    <div className="flex items-start gap-3.5">
                      <MaterialThumbnail material={item} offlineItem={item} />
                      <div className="flex-1 min-w-0">
                        <div className="flex items-start justify-between gap-2">
                          <h3 className="text-sm font-bold text-white leading-snug">{item.title}</h3>
                          <StatusBadge label="Offline Saved" variant="success" />
                        </div>
                        <p className="text-xs text-cyan-300 mt-1">
                          {item.subject_name} | {item.semester} • {item.category_name}
                        </p>
                        <p className="text-[11px] text-slate-400 mt-1">
                          {formatBytes(item.file_size_bytes)} • Saved{" "}
                          {new Date(item.saved_at).toLocaleDateString()}
                        </p>
                        <p className="text-xs text-slate-300 mt-2 line-clamp-2">{item.description}</p>
                      </div>
                    </div>

                    <div className="flex flex-wrap items-center gap-2">
                      <button
                        type="button"
                        onClick={() =>
                          setPreviewState({
                            open: true,
                            material: item,
                            blob: item.blob,
                            isOfflineSource: true,
                          })
                        }
                        className="btn-primary text-xs py-2 px-3 flex-1"
                      >
                        <Eye className="w-3.5 h-3.5" />
                        Read Offline
                      </button>
                      <button
                        type="button"
                        onClick={() => triggerDeviceBlobDownload(item.blob, item.file_name)}
                        className="btn-secondary text-xs py-2 px-3"
                        title="Save copy to device"
                      >
                        <Download className="w-3.5 h-3.5" />
                      </button>
                      <button
                        type="button"
                        aria-label={`Remove offline ${item.title}`}
                        onClick={() => handleDeleteOfflineCopy(item.id, item.title)}
                        disabled={busyId === `rm-off-${item.id}`}
                        className="p-2 rounded-xl bg-rose-500/15 border border-rose-500/35 text-rose-300 hover:bg-rose-500/25"
                      >
                        <Trash2 className="w-4 h-4" />
                      </button>
                    </div>
                  </GlassCard>
                ))}
              </div>
            )}
          </div>

          {/* Right 3 cols: Storage Usage & Quick Actions matching reference layout */}
          <div className="xl:col-span-3 space-y-4">
            <GlassCard theme="blue">
              <h3 className="text-sm font-semibold text-white flex items-center gap-2 mb-3">
                <HardDrive className="w-4 h-4 text-cyan-400" />
                Storage Usage
              </h3>
              <p className="text-xl font-bold text-white">
                {formatBytes(storageStats.usedBytes)}{" "}
                <span className="text-xs font-normal text-slate-400">
                  / {formatBytes(storageStats.quotaBytes)}
                </span>
              </p>
              <div className="w-full h-2.5 rounded-full bg-navy-950 border border-slate-800 overflow-hidden mt-3">
                <div
                  className="h-full bg-gradient-to-r from-emerald-400 via-cyan-400 to-electric-500 transition-all"
                  style={{ width: `${Math.max(2, storageStats.usedPercent)}%` }}
                />
              </div>
              <p className="text-xs text-slate-400 mt-2">
                {storageStats.usedPercent}% used • {storageStats.count} file(s) offline
              </p>
              <p className="text-xs text-emerald-300 mt-1 flex items-center gap-1.5">
                <CheckCircle2 className="w-3.5 h-3.5" />
                {storageStats.usedPercent < 80 ? "Plenty of space!" : "Manage offline files"}
              </p>
            </GlassCard>

            <GlassCard theme="purple">
              <h3 className="text-sm font-semibold text-white flex items-center gap-2 mb-3">
                <Zap className="w-4 h-4 text-amber-300" />
                Quick Actions
              </h3>
              <div className="space-y-2.5">
                <button
                  type="button"
                  onClick={handleDownloadAllOffline}
                  disabled={!isOnline || busyId === "download-all"}
                  className="btn-primary w-full text-xs"
                >
                  <HardDriveDownload className="w-4 h-4" />
                  {busyId === "download-all" ? "Downloading All..." : "Download All My Materials"}
                </button>
                <button
                  type="button"
                  onClick={() => setActiveTab(activeTab === "offline" ? "pdfs" : "offline")}
                  className="btn-secondary w-full text-xs"
                >
                  <WifiOff className="w-4 h-4 text-cyan-300" />
                  {activeTab === "offline" ? "Browse Online PDFs" : "View Offline Library"}
                </button>
              </div>
            </GlassCard>
          </div>
        </div>
      )}

      {/* Online Resources Tab (connects existing Online Learning Library) */}
      {activeTab === "online" && (
        <GlassCard>
          <YouTubeStudySection
            items={onlineResources}
            heading="Online Learning Library (Courses, Projects & Video Theory)"
            subtitle="Connected directly to your curated Online Learning Catalog — watch tutorial videos and study core concepts inside SkillVista AI."
          />
        </GlassCard>
      )}

      {/* My Downloads Tab */}
      {activeTab === "downloads" && (
        <GlassCard>
          <h3 className="text-base font-semibold text-white mb-4 flex items-center gap-2">
            <Download className="w-4 h-4 text-cyan-400" />
            My Download & Preview Activity
          </h3>
          {myDownloads.length === 0 ? (
            <p className="text-sm text-slate-400 py-8 text-center">
              No server download records yet. Download any PDF from the library to track it here.
            </p>
          ) : (
            <div className="space-y-2.5">
              {myDownloads.map((dl) => (
                <div
                  key={dl.id}
                  className="p-3 rounded-xl bg-navy-900/70 border border-slate-800 flex flex-col sm:flex-row sm:items-center justify-between gap-2"
                >
                  <div>
                    <p className="text-sm font-semibold text-white">{dl.material_title}</p>
                    <p className="text-xs text-slate-400">
                      {dl.subject_name} • {dl.semester} • {formatBytes(dl.file_size_bytes)} •{" "}
                      {new Date(dl.downloaded_at).toLocaleString()}
                    </p>
                  </div>
                  <div className="flex items-center gap-2">
                    <StatusBadge label={dl.action_type.replace("_", " ")} variant="info" />
                    {offlineMap[dl.material_id] && (
                      <StatusBadge label="In Offline Library" variant="success" />
                    )}
                  </div>
                </div>
              ))}
            </div>
          )}
        </GlassCard>
      )}

      {/* Subject Library Tab */}
      {activeTab === "subjects" && (
        <div className="space-y-4">
          {subjectGrouped.length === 0 ? (
            <GlassCard className="py-10 text-center text-sm text-slate-400">
              No subjects match your current search filter.
            </GlassCard>
          ) : (
            subjectGrouped.map(([subjectName, mats]) => (
              <GlassCard key={subjectName} theme="blue">
                <div className="flex items-center justify-between mb-3">
                  <h3 className="text-base font-semibold text-white">{subjectName}</h3>
                  <StatusBadge label={`${mats.length} PDF(s)`} variant="info" />
                </div>
                <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-3">
                  {mats.map((m) => (
                    <div
                      key={m.id}
                      className="p-3 rounded-xl bg-navy-900/70 border border-slate-800 flex flex-col justify-between gap-2"
                    >
                      <div>
                        <p className="text-sm font-semibold text-white">{m.title}</p>
                        <p className="text-xs text-cyan-300 mt-0.5">
                          {m.semester} • {m.topic}
                        </p>
                        <p className="text-[11px] text-slate-400 mt-1">
                          {formatBytes(m.file_size_bytes)}
                        </p>
                      </div>
                      <div className="flex gap-2">
                        <button
                          type="button"
                          onClick={() => handlePreviewMaterial(m)}
                          className="btn-secondary text-xs py-1.5 px-2.5 flex-1"
                        >
                          Preview
                        </button>
                        {m.can_download && (
                          <button
                            type="button"
                            onClick={() => handleDownloadAndCache(m)}
                            className="btn-primary text-xs py-1.5 px-2.5 flex-1"
                          >
                            Download
                          </button>
                        )}
                      </div>
                    </div>
                  ))}
                </div>
              </GlassCard>
            ))
          )}
        </div>
      )}

      {/* Footer Tip Banner */}
      <div className="px-4 py-3 rounded-xl bg-navy-900/80 border border-cyan-500/25 flex flex-col sm:flex-row sm:items-center justify-between gap-2 text-xs">
        <span className="text-slate-300">
          Tip: Download important PDFs to access and read them cleanly in your Offline Library even
          without internet connection.
        </span>
        <StatusBadge
          label={storageStats.count > 0 ? "Offline Access Ready" : "No Offline Files Yet"}
          variant={storageStats.count > 0 ? "success" : "neutral"}
        />
      </div>

      <PdfPreviewModal
        open={previewState.open}
        material={previewState.material}
        blob={previewState.blob}
        isOfflineSource={previewState.isOfflineSource}
        onClose={() =>
          setPreviewState({ open: false, material: null, blob: null, isOfflineSource: false })
        }
        onDownloadDevice={handleDownloadAndCache}
        onSaveOffline={handleSaveOfflineOnly}
      />
    </div>
  );
}
