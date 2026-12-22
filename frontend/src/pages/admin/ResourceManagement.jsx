import { useCallback, useEffect, useState } from "react";
import {
  BarChart3,
  BookOpen,
  Download,
  Edit2,
  Eye,
  FileText,
  FolderPlus,
  Globe,
  HardDrive,
  Lock,
  PlayCircle,
  Plus,
  RefreshCw,
  Trash2,
  Upload,
  X,
} from "lucide-react";
import { adminApi, roadmapApi, skillsApi, studyMaterialApi } from "../../api/endpoints";
import { PdfPreviewModal } from "../../components/common/PdfPreviewModal";
import { GlassCard, MetricCard, StatusBadge } from "../../components/common/UIPrimitives";
import { extractApiError } from "../../utils/errorHelpers";
import { formatBytes } from "../../utils/offlineLibrary";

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

export function ResourceManagement() {
  const [adminTab, setAdminTab] = useState("pdfs"); // "pdfs" | "online"

  // Online Curated Resources state (existing functionality)
  const [resources, setResources] = useState([]);
  const [skills, setSkills] = useState([]);
  const [editingOnlineId, setEditingOnlineId] = useState(null);
  const [onlineForm, setOnlineForm] = useState({
    title: "",
    resource_type: "course",
    provider: "",
    url: "",
    youtube_url: "",
    difficulty: "intermediate",
    duration_hours: 12,
    description: "",
    theory_notes: "",
    skill_id: "",
  });

  // PDF Study Materials state
  const [materials, setMaterials] = useState([]);
  const [subjects, setSubjects] = useState([]);
  const [categories, setCategories] = useState([]);
  const [stats, setStats] = useState(null);
  const [editingPdfId, setEditingPdfId] = useState(null);
  const [replacingId, setReplacingId] = useState(null);
  const [replacePdfFile, setReplacePdfFile] = useState(null);
  const [replaceThumbFile, setReplaceThumbFile] = useState(null);

  const [pdfForm, setPdfForm] = useState({
    title: "",
    description: "",
    subject_id: "",
    category_id: "",
    topic: "",
    academic_year: "2026-2027",
    semester: "Semester 1",
    is_published: true,
    can_download: true,
  });
  const [pdfFile, setPdfFile] = useState(null);
  const [thumbFile, setThumbFile] = useState(null);

  // Quick Subject & Category creation
  const [newSubjectName, setNewSubjectName] = useState("");
  const [newSubjectCode, setNewSubjectCode] = useState("");
  const [newCategoryName, setNewCategoryName] = useState("");

  // Preview Modal
  const [previewState, setPreviewState] = useState({ open: false, material: null, blob: null });
  const [busy, setBusy] = useState("");
  const [error, setError] = useState("");
  const [toast, setToast] = useState("");

  const flashToast = (msg) => {
    setToast(msg);
    setTimeout(() => setToast(""), 4500);
  };

  const loadOnline = useCallback(async () => {
    const [rRes, sRes] = await Promise.all([roadmapApi.listResources(), skillsApi.list()]);
    setResources(rRes.data);
    setSkills(sRes.data);
    setOnlineForm((f) => (!f.skill_id && sRes.data.length ? { ...f, skill_id: sRes.data[0].id } : f));
  }, []);

  const loadPdfs = useCallback(async () => {
    const [matRes, subjRes, catRes, statRes] = await Promise.all([
      studyMaterialApi.list({ include_unpublished: true }),
      studyMaterialApi.listSubjects(),
      studyMaterialApi.listCategories(),
      studyMaterialApi.statsOverview(),
    ]);
    setMaterials(matRes.data || []);
    setSubjects(subjRes.data || []);
    setCategories(catRes.data || []);
    setStats(statRes.data || null);
    setPdfForm((prev) => ({
      ...prev,
      subject_id: prev.subject_id || subjRes.data?.[0]?.id || "",
      category_id: prev.category_id || catRes.data?.[0]?.id || "",
    }));
  }, []);

  useEffect(() => {
    loadOnline().catch(() => {});
    loadPdfs().catch((err) => setError(extractApiError(err, "Failed to load study materials.")));
  }, [loadOnline, loadPdfs]);

  // Existing Online Resource handlers
  const handleOnlineSubmit = async (e) => {
    e.preventDefault();
    const payload = {
      title: onlineForm.title,
      resource_type: onlineForm.resource_type,
      provider: onlineForm.provider,
      url: onlineForm.url,
      youtube_url: onlineForm.youtube_url.trim() || null,
      difficulty: onlineForm.difficulty,
      duration_hours: Number(onlineForm.duration_hours),
      description: onlineForm.description,
      theory_notes: onlineForm.theory_notes.trim() || null,
      is_active: true,
      skill_ids: onlineForm.skill_id ? [onlineForm.skill_id] : [],
    };
    if (editingOnlineId) {
      await adminApi.updateResource(editingOnlineId, payload);
      setEditingOnlineId(null);
    } else {
      await adminApi.createResource(payload);
    }
    setOnlineForm((f) => ({
      ...f,
      title: "",
      provider: "",
      url: "",
      youtube_url: "",
      description: "",
      theory_notes: "",
    }));
    await loadOnline();
  };

  const startOnlineEdit = (r) => {
    setEditingOnlineId(r.id);
    setOnlineForm((f) => ({
      ...f,
      title: r.title,
      resource_type: r.resource_type,
      provider: r.provider,
      url: r.url,
      youtube_url: r.youtube_url || "",
      difficulty: r.difficulty,
      duration_hours: r.duration_hours,
      description: r.description,
      theory_notes: r.theory_notes || "",
    }));
  };

  const handleOnlineDelete = async (id) => {
    await adminApi.deleteResource(id);
    await loadOnline();
  };

  // PDF Study Material handlers
  const handlePdfSubmit = async (e) => {
    e.preventDefault();
    setError("");
    setBusy("submit-pdf");
    try {
      if (editingPdfId) {
        await studyMaterialApi.update(editingPdfId, {
          title: pdfForm.title,
          description: pdfForm.description,
          subject_id: pdfForm.subject_id,
          category_id: pdfForm.category_id,
          topic: pdfForm.topic,
          academic_year: pdfForm.academic_year,
          semester: pdfForm.semester,
          is_published: pdfForm.is_published,
          can_download: pdfForm.can_download,
        });
        setEditingPdfId(null);
        flashToast("PDF document metadata updated.");
      } else {
        if (!pdfFile) {
          setError("Please select a valid PDF file to upload.");
          setBusy("");
          return;
        }
        const fd = new FormData();
        fd.append("title", pdfForm.title);
        fd.append("description", pdfForm.description);
        fd.append("subject_id", pdfForm.subject_id);
        fd.append("category_id", pdfForm.category_id);
        fd.append("topic", pdfForm.topic);
        fd.append("academic_year", pdfForm.academic_year);
        fd.append("semester", pdfForm.semester);
        fd.append("is_published", String(pdfForm.is_published));
        fd.append("can_download", String(pdfForm.can_download));
        fd.append("file", pdfFile);
        if (thumbFile) {
          fd.append("thumbnail", thumbFile);
        }
        await studyMaterialApi.upload(fd);
        flashToast("PDF study material uploaded securely.");
      }
      setPdfForm((prev) => ({
        ...prev,
        title: "",
        description: "",
        topic: "",
      }));
      setPdfFile(null);
      setThumbFile(null);
      await loadPdfs();
    } catch (err) {
      setError(extractApiError(err, "Failed to save PDF study material."));
    } finally {
      setBusy("");
    }
  };

  const startPdfEdit = (m) => {
    setEditingPdfId(m.id);
    setPdfForm({
      title: m.title,
      description: m.description,
      subject_id: m.subject_id,
      category_id: m.category_id,
      topic: m.topic,
      academic_year: m.academic_year,
      semester: m.semester,
      is_published: m.is_published,
      can_download: m.can_download,
    });
  };

  const cancelPdfEdit = () => {
    setEditingPdfId(null);
    setPdfForm((prev) => ({
      ...prev,
      title: "",
      description: "",
      topic: "",
    }));
  };

  const handleTogglePublish = async (m) => {
    setBusy(`pub-${m.id}`);
    setError("");
    try {
      await studyMaterialApi.publish(m.id, !m.is_published);
      flashToast(
        !m.is_published
          ? `Published "${m.title}" to student library.`
          : `Unpublished "${m.title}" (hidden from students).`
      );
      await loadPdfs();
    } catch (err) {
      setError(extractApiError(err, "Could not change publish status."));
    } finally {
      setBusy("");
    }
  };

  const handleReplaceFiles = async (materialId) => {
    if (!replacePdfFile && !replaceThumbFile) {
      setError("Select a replacement PDF and/or thumbnail image.");
      return;
    }
    setBusy(`replace-${materialId}`);
    setError("");
    try {
      const fd = new FormData();
      if (replacePdfFile) fd.append("file", replacePdfFile);
      if (replaceThumbFile) fd.append("thumbnail", replaceThumbFile);
      await studyMaterialApi.replaceFiles(materialId, fd);
      setReplacingId(null);
      setReplacePdfFile(null);
      setReplaceThumbFile(null);
      flashToast("Replaced document file(s) successfully.");
      await loadPdfs();
    } catch (err) {
      setError(extractApiError(err, "Could not replace document files."));
    } finally {
      setBusy("");
    }
  };

  const handleDeletePdf = async (m) => {
    setBusy(`del-${m.id}`);
    setError("");
    try {
      await studyMaterialApi.remove(m.id);
      flashToast(`Deleted "${m.title}" and removed stored files.`);
      await loadPdfs();
    } catch (err) {
      setError(extractApiError(err, "Failed to delete document."));
    } finally {
      setBusy("");
    }
  };

  const handleCreateSubject = async (e) => {
    e.preventDefault();
    if (!newSubjectName.trim()) return;
    try {
      const { data } = await studyMaterialApi.createSubject({
        name: newSubjectName.trim(),
        code: newSubjectCode.trim() || null,
      });
      setNewSubjectName("");
      setNewSubjectCode("");
      await loadPdfs();
      setPdfForm((prev) => ({ ...prev, subject_id: data.id }));
      flashToast(`Subject "${data.name}" created.`);
    } catch (err) {
      setError(extractApiError(err, "Could not create subject."));
    }
  };

  const handleCreateCategory = async (e) => {
    e.preventDefault();
    if (!newCategoryName.trim()) return;
    try {
      const { data } = await studyMaterialApi.createCategory({
        name: newCategoryName.trim(),
      });
      setNewCategoryName("");
      await loadPdfs();
      setPdfForm((prev) => ({ ...prev, category_id: data.id }));
      flashToast(`Category "${data.name}" created.`);
    } catch (err) {
      setError(extractApiError(err, "Could not create category."));
    }
  };

  const handleAdminPreview = async (m) => {
    setBusy(`prev-${m.id}`);
    try {
      const res = await studyMaterialApi.fetchPreviewBlob(m.id);
      setPreviewState({ open: true, material: m, blob: res.data });
    } catch (err) {
      setError(extractApiError(err, "Unable to preview PDF."));
    } finally {
      setBusy("");
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h2 className="text-xl font-bold text-white">Learning Resource & PDF Library Studio</h2>
          <p className="text-sm text-slate-400">
            Upload, publish, and analyze PDF study materials alongside curated online courses.
          </p>
        </div>

        <div className="flex items-center gap-2">
          <button
            type="button"
            onClick={() => setAdminTab("pdfs")}
            className={`inline-flex items-center gap-2 px-4 py-2 rounded-xl text-xs font-semibold border transition ${
              adminTab === "pdfs"
                ? "bg-gradient-to-r from-electric-500 via-purple-500 to-cyan-500 text-white border-cyan-300/40 shadow-glow"
                : "bg-navy-900/80 text-slate-300 border-slate-700"
            }`}
          >
            <FileText className="w-4 h-4" />
            PDF Study Materials ({materials.length})
          </button>
          <button
            type="button"
            onClick={() => setAdminTab("online")}
            className={`inline-flex items-center gap-2 px-4 py-2 rounded-xl text-xs font-semibold border transition ${
              adminTab === "online"
                ? "bg-gradient-to-r from-electric-500 via-purple-500 to-cyan-500 text-white border-cyan-300/40 shadow-glow"
                : "bg-navy-900/80 text-slate-300 border-slate-700"
            }`}
          >
            <BookOpen className="w-4 h-4" />
            Online Resources ({resources.length})
          </button>
        </div>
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

      {adminTab === "pdfs" ? (
        <div className="space-y-6">
          {/* Download Statistics Summary Strip */}
          {stats && (
            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
              <MetricCard
                title="PDF Documents"
                value={stats.total_materials}
                subtitle={`${stats.published_materials} published • ${stats.unpublished_materials} draft`}
                icon={FileText}
                accent="blue"
              />
              <MetricCard
                title="Total Downloads"
                value={stats.total_downloads + stats.total_offline_saves}
                subtitle={`${stats.total_offline_saves} offline saves • ${stats.total_previews} previews`}
                icon={Download}
                accent="cyan"
              />
              <MetricCard
                title="Unique Students"
                value={stats.unique_downloaders}
                subtitle="Active learners downloading"
                icon={BarChart3}
                accent="purple"
              />
              <MetricCard
                title="Secure Vault Size"
                value={formatBytes(stats.total_storage_bytes)}
                subtitle="Validated PDF storage"
                icon={HardDrive}
                accent="emerald"
              />
            </div>
          )}

          {/* Upload / Edit Form + Quick Subject/Category Helpers */}
          <div className="grid grid-cols-1 xl:grid-cols-12 gap-5">
            <GlassCard theme="blue" className="xl:col-span-8">
              <div className="flex items-center justify-between mb-3">
                <h3 className="text-base font-semibold text-white flex items-center gap-2">
                  <Upload className="w-4 h-4 text-cyan-400" />
                  {editingPdfId ? "Edit PDF Study Material Metadata" : "Upload PDF Study Material"}
                </h3>
                {editingPdfId && (
                  <button
                    type="button"
                    onClick={cancelPdfEdit}
                    className="btn-secondary text-xs py-1 px-2.5"
                  >
                    <X className="w-3.5 h-3.5" /> Cancel Edit
                  </button>
                )}
              </div>

              <form onSubmit={handlePdfSubmit} className="space-y-3">
                <div className="grid sm:grid-cols-3 gap-3">
                  <input
                    required
                    placeholder="Document title (e.g., Distributed Systems Notes)"
                    className="input-field sm:col-span-2"
                    value={pdfForm.title}
                    onChange={(e) => setPdfForm({ ...pdfForm, title: e.target.value })}
                  />
                  <input
                    required
                    placeholder="Topic (e.g., Consensus & Raft)"
                    className="input-field"
                    value={pdfForm.topic}
                    onChange={(e) => setPdfForm({ ...pdfForm, topic: e.target.value })}
                  />
                </div>

                <div className="grid sm:grid-cols-4 gap-3">
                  <select
                    required
                    aria-label="Subject"
                    className="input-field"
                    value={pdfForm.subject_id}
                    onChange={(e) => setPdfForm({ ...pdfForm, subject_id: e.target.value })}
                  >
                    {subjects.map((s) => (
                      <option key={s.id} value={s.id}>
                        {s.name}
                      </option>
                    ))}
                  </select>
                  <select
                    required
                    aria-label="Category"
                    className="input-field"
                    value={pdfForm.category_id}
                    onChange={(e) => setPdfForm({ ...pdfForm, category_id: e.target.value })}
                  >
                    {categories.map((c) => (
                      <option key={c.id} value={c.id}>
                        {c.name}
                      </option>
                    ))}
                  </select>
                  <select
                    aria-label="Semester"
                    className="input-field"
                    value={pdfForm.semester}
                    onChange={(e) => setPdfForm({ ...pdfForm, semester: e.target.value })}
                  >
                    {SEMESTERS.map((sem) => (
                      <option key={sem} value={sem}>
                        {sem}
                      </option>
                    ))}
                  </select>
                  <input
                    required
                    placeholder="Academic Year (e.g., 2026-2027)"
                    className="input-field"
                    value={pdfForm.academic_year}
                    onChange={(e) => setPdfForm({ ...pdfForm, academic_year: e.target.value })}
                  />
                </div>

                <textarea
                  required
                  rows={2}
                  placeholder="Document description..."
                  className="input-field"
                  value={pdfForm.description}
                  onChange={(e) => setPdfForm({ ...pdfForm, description: e.target.value })}
                />

                {!editingPdfId && (
                  <div className="grid sm:grid-cols-2 gap-3">
                    <div className="p-3 rounded-xl bg-navy-900/70 border border-slate-700/80">
                      <label className="block text-xs font-medium text-cyan-300 mb-1">
                        PDF Document File (.pdf, max 25 MB) *
                      </label>
                      <input
                        type="file"
                        accept=".pdf,application/pdf"
                        required
                        aria-label="PDF Document File"
                        onChange={(e) => setPdfFile(e.target.files?.[0] || null)}
                        className="text-xs text-slate-300 w-full"
                      />
                    </div>
                    <div className="p-3 rounded-xl bg-navy-900/70 border border-slate-700/80">
                      <label className="block text-xs font-medium text-purple-300 mb-1">
                        Document Thumbnail (PNG/JPG/WEBP, optional)
                      </label>
                      <input
                        type="file"
                        accept=".png,.jpg,.jpeg,.webp,image/png,image/jpeg,image/webp"
                        aria-label="Document Thumbnail"
                        onChange={(e) => setThumbFile(e.target.files?.[0] || null)}
                        className="text-xs text-slate-300 w-full"
                      />
                    </div>
                  </div>
                )}

                <div className="flex flex-wrap items-center justify-between gap-3 pt-1">
                  <div className="flex flex-wrap items-center gap-4 text-xs text-slate-200">
                    <label className="flex items-center gap-2 cursor-pointer">
                      <input
                        type="checkbox"
                        checked={pdfForm.is_published}
                        onChange={(e) => setPdfForm({ ...pdfForm, is_published: e.target.checked })}
                      />
                      <span>Publish immediately for students</span>
                    </label>
                    <label className="flex items-center gap-2 cursor-pointer">
                      <input
                        type="checkbox"
                        checked={pdfForm.can_download}
                        onChange={(e) => setPdfForm({ ...pdfForm, can_download: e.target.checked })}
                      />
                      <span>Allow device & offline download</span>
                    </label>
                  </div>
                  <button type="submit" disabled={busy === "submit-pdf"} className="btn-primary">
                    <Plus className="w-4 h-4" />
                    {editingPdfId ? "Save Document Changes" : "Upload Study Material"}
                  </button>
                </div>
              </form>
            </GlassCard>

            {/* Quick Subject & Category Management */}
            <GlassCard theme="purple" className="xl:col-span-4 space-y-4">
              <h3 className="text-sm font-semibold text-white flex items-center gap-2">
                <FolderPlus className="w-4 h-4 text-purple-300" />
                Subjects & Categories
              </h3>

              <form onSubmit={handleCreateSubject} className="space-y-2">
                <p className="text-xs text-slate-400">Add Academic Subject</p>
                <div className="grid grid-cols-3 gap-2">
                  <input
                    type="text"
                    placeholder="Subject name"
                    className="input-field col-span-2 py-2 text-xs"
                    value={newSubjectName}
                    onChange={(e) => setNewSubjectName(e.target.value)}
                  />
                  <input
                    type="text"
                    placeholder="Code"
                    className="input-field py-2 text-xs"
                    value={newSubjectCode}
                    onChange={(e) => setNewSubjectCode(e.target.value)}
                  />
                </div>
                <button type="submit" className="btn-secondary w-full text-xs py-1.5">
                  Add Subject
                </button>
              </form>

              <form onSubmit={handleCreateCategory} className="space-y-2 pt-2 border-t border-slate-800">
                <p className="text-xs text-slate-400">Add Material Category</p>
                <input
                  type="text"
                  placeholder="Category (e.g., Cheat Sheets)"
                  className="input-field py-2 text-xs"
                  value={newCategoryName}
                  onChange={(e) => setNewCategoryName(e.target.value)}
                />
                <button type="submit" className="btn-secondary w-full text-xs py-1.5">
                  Add Category
                </button>
              </form>
            </GlassCard>
          </div>

          {/* Uploaded PDFs Management Grid */}
          <div className="grid md:grid-cols-2 lg:grid-cols-3 gap-4">
            {materials.map((m) => (
              <GlassCard key={m.id} className="flex flex-col justify-between gap-3">
                <div className="space-y-2">
                  <div className="flex items-center justify-between gap-2">
                    <div className="flex items-center gap-1.5">
                      <StatusBadge
                        label={m.is_published ? "Published" : "Unpublished"}
                        variant={m.is_published ? "success" : "warning"}
                      />
                      {!m.can_download && <StatusBadge label="View Only" variant="neutral" />}
                    </div>
                    <div className="flex items-center gap-1">
                      <button
                        type="button"
                        onClick={() => handleAdminPreview(m)}
                        className="p-1 text-slate-300 hover:text-white"
                        aria-label={`Preview ${m.title}`}
                      >
                        <Eye className="w-4 h-4" />
                      </button>
                      <button
                        type="button"
                        onClick={() => startPdfEdit(m)}
                        className="p-1 text-cyan-300 hover:text-cyan-200"
                        aria-label={`Edit ${m.title}`}
                      >
                        <Edit2 className="w-4 h-4" />
                      </button>
                      <button
                        type="button"
                        onClick={() => handleDeletePdf(m)}
                        disabled={busy === `del-${m.id}`}
                        className="p-1 text-rose-400 hover:text-rose-300"
                        aria-label={`Delete ${m.title}`}
                      >
                        <Trash2 className="w-4 h-4" />
                      </button>
                    </div>
                  </div>

                  <h4 className="font-semibold text-white text-sm">{m.title}</h4>
                  <p className="text-xs text-cyan-300">
                    {m.subject_name} • {m.semester} ({m.academic_year})
                  </p>
                  <p className="text-[11px] text-slate-400">
                    {m.category_name} • {m.topic} • {formatBytes(m.file_size_bytes)} •{" "}
                    {m.download_count} downloads
                  </p>
                  <p className="text-xs text-slate-300 line-clamp-2">{m.description}</p>
                </div>

                <div className="space-y-2 pt-2 border-t border-slate-800/80">
                  <div className="flex items-center gap-2">
                    <button
                      type="button"
                      onClick={() => handleTogglePublish(m)}
                      disabled={busy === `pub-${m.id}`}
                      className="btn-secondary text-xs py-1.5 px-2.5 flex-1"
                    >
                      {m.is_published ? <Lock className="w-3.5 h-3.5" /> : <Globe className="w-3.5 h-3.5" />}
                      {m.is_published ? "Unpublish" : "Publish"}
                    </button>
                    <button
                      type="button"
                      onClick={() => setReplacingId(replacingId === m.id ? null : m.id)}
                      className="btn-secondary text-xs py-1.5 px-2.5 flex-1"
                    >
                      <RefreshCw className="w-3.5 h-3.5" />
                      Replace File
                    </button>
                  </div>

                  {replacingId === m.id && (
                    <div className="p-2.5 rounded-xl bg-navy-950/75 border border-cyan-500/30 space-y-2 text-xs">
                      <input
                        type="file"
                        accept=".pdf,application/pdf"
                        onChange={(e) => setReplacePdfFile(e.target.files?.[0] || null)}
                        className="text-slate-300 w-full"
                      />
                      <input
                        type="file"
                        accept=".png,.jpg,.jpeg,.webp"
                        onChange={(e) => setReplaceThumbFile(e.target.files?.[0] || null)}
                        className="text-slate-300 w-full"
                      />
                      <button
                        type="button"
                        onClick={() => handleReplaceFiles(m.id)}
                        disabled={busy === `replace-${m.id}`}
                        className="btn-primary text-xs py-1.5 w-full"
                      >
                        Apply Replacement
                      </button>
                    </div>
                  )}
                </div>
              </GlassCard>
            ))}
          </div>

          {/* Per-Material & Recent Download Statistics */}
          {stats && (stats.recent_downloads.length > 0 || stats.top_materials.length > 0) && (
            <GlassCard theme="cyan">
              <h3 className="text-sm font-semibold text-white flex items-center gap-2 mb-3">
                <BarChart3 className="w-4 h-4 text-cyan-400" />
                Download & Access Statistics
              </h3>
              <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
                <div className="space-y-2">
                  <p className="text-xs font-medium text-slate-400 uppercase">By Study Material</p>
                  {stats.top_materials.slice(0, 6).map((item) => (
                    <div
                      key={item.material_id}
                      className="p-2.5 rounded-xl bg-navy-900/70 border border-slate-800 flex items-center justify-between text-xs"
                    >
                      <div>
                        <p className="text-white font-medium">{item.title}</p>
                        <p className="text-slate-400">
                          {item.subject_name} • {item.semester}
                        </p>
                      </div>
                      <span className="text-cyan-300 font-semibold">
                        {item.download_count} dl • {item.preview_count} preview
                      </span>
                    </div>
                  ))}
                </div>

                <div className="space-y-2">
                  <p className="text-xs font-medium text-slate-400 uppercase">Recent Activity</p>
                  {stats.recent_downloads.length === 0 ? (
                    <p className="text-xs text-slate-400">No download events logged yet.</p>
                  ) : (
                    stats.recent_downloads.slice(0, 6).map((ev) => (
                      <div
                        key={ev.id}
                        className="p-2.5 rounded-xl bg-navy-900/70 border border-slate-800 flex items-center justify-between text-xs"
                      >
                        <div>
                          <p className="text-white font-medium">{ev.material_title}</p>
                          <p className="text-slate-400">
                            {ev.user_email} • {new Date(ev.downloaded_at).toLocaleString()}
                          </p>
                        </div>
                        <StatusBadge label={ev.action_type.replace("_", " ")} variant="info" />
                      </div>
                    ))
                  )}
                </div>
              </div>
            </GlassCard>
          )}
        </div>
      ) : (
        /* Existing Online Curated Resources Management Tab */
        <div className="space-y-6">
          <GlassCard>
            <div className="flex items-center justify-between mb-3">
              <h3 className="text-base font-semibold text-white">
                {editingOnlineId ? "Edit Curated Resource" : "Add Curated Resource"}
              </h3>
              {editingOnlineId && (
                <button
                  onClick={() => setEditingOnlineId(null)}
                  className="btn-secondary text-xs py-1 px-2.5"
                >
                  <X className="w-3.5 h-3.5" /> Cancel Edit
                </button>
              )}
            </div>
            <form onSubmit={handleOnlineSubmit} className="space-y-3">
              <div className="grid sm:grid-cols-4 gap-3">
                <input
                  required
                  placeholder="Title"
                  className="input-field sm:col-span-2"
                  value={onlineForm.title}
                  onChange={(e) => setOnlineForm({ ...onlineForm, title: e.target.value })}
                />
                <select
                  className="input-field"
                  value={onlineForm.resource_type}
                  onChange={(e) => setOnlineForm({ ...onlineForm, resource_type: e.target.value })}
                >
                  <option value="course">Course</option>
                  <option value="project">Project</option>
                  <option value="certification">Certification</option>
                  <option value="article">Article</option>
                </select>
                <input
                  required
                  placeholder="Provider"
                  className="input-field"
                  value={onlineForm.provider}
                  onChange={(e) => setOnlineForm({ ...onlineForm, provider: e.target.value })}
                />
              </div>
              <div className="grid sm:grid-cols-4 gap-3">
                <input
                  required
                  type="url"
                  placeholder="https://..."
                  className="input-field sm:col-span-2"
                  value={onlineForm.url}
                  onChange={(e) => setOnlineForm({ ...onlineForm, url: e.target.value })}
                />
                <select
                  className="input-field"
                  value={onlineForm.skill_id}
                  onChange={(e) => setOnlineForm({ ...onlineForm, skill_id: e.target.value })}
                >
                  {skills.map((s) => (
                    <option key={s.id} value={s.id}>
                      {s.name}
                    </option>
                  ))}
                </select>
                <input
                  type="number"
                  min="1"
                  className="input-field"
                  value={onlineForm.duration_hours}
                  onChange={(e) =>
                    setOnlineForm({ ...onlineForm, duration_hours: e.target.value })
                  }
                />
              </div>
              <input
                type="url"
                placeholder="YouTube Reference URL (optional, e.g. https://www.youtube.com/watch?v=...)"
                className="input-field"
                value={onlineForm.youtube_url}
                onChange={(e) => setOnlineForm({ ...onlineForm, youtube_url: e.target.value })}
              />
              <input
                required
                placeholder="Resource description (min 10 chars)"
                className="input-field"
                value={onlineForm.description}
                onChange={(e) => setOnlineForm({ ...onlineForm, description: e.target.value })}
              />
              <textarea
                rows={2}
                placeholder="Theory & Key Concepts (optional study guide notes shown next to the YouTube video)"
                className="input-field"
                value={onlineForm.theory_notes}
                onChange={(e) => setOnlineForm({ ...onlineForm, theory_notes: e.target.value })}
              />
              <button type="submit" className="btn-primary">
                <Plus className="w-4 h-4" /> {editingOnlineId ? "Update Resource" : "Add Resource"}
              </button>
            </form>
          </GlassCard>

          <div className="grid md:grid-cols-2 lg:grid-cols-3 gap-4">
            {resources.map((r) => (
              <GlassCard key={r.id} className="flex flex-col justify-between">
                <div>
                  <div className="flex justify-between items-center mb-2">
                    <StatusBadge label={r.resource_type} variant="info" />
                    <div className="flex items-center gap-1">
                      <button
                        onClick={() => startOnlineEdit(r)}
                        className="text-cyan-300 hover:text-cyan-200 p-1"
                        aria-label={`Edit ${r.title}`}
                      >
                        <Edit2 className="w-4 h-4" />
                      </button>
                      <button
                        onClick={() => handleOnlineDelete(r.id)}
                        className="text-rose-400 hover:text-rose-300 p-1"
                        aria-label={`Delete ${r.title}`}
                      >
                        <Trash2 className="w-4 h-4" />
                      </button>
                    </div>
                  </div>
                  <h4 className="font-semibold text-white">{r.title}</h4>
                  <p className="text-xs text-cyan-300 mt-0.5">
                    {r.provider} • {r.duration_hours}h
                  </p>
                  <p className="text-xs text-slate-400 mt-2">{r.description}</p>
                  {r.youtube_url && (
                    <a
                      href={r.youtube_url}
                      target="_blank"
                      rel="noreferrer"
                      className="inline-flex items-center gap-1 text-xs text-rose-300 hover:underline mt-2"
                    >
                      <PlayCircle className="w-3.5 h-3.5" /> YouTube Reference
                    </a>
                  )}
                </div>
              </GlassCard>
            ))}
          </div>
        </div>
      )}

      <PdfPreviewModal
        open={previewState.open}
        material={previewState.material}
        blob={previewState.blob}
        onClose={() => setPreviewState({ open: false, material: null, blob: null })}
      />
    </div>
  );
}
