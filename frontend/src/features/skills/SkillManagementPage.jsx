import React, { useCallback, useEffect, useMemo, useState } from "react";
import { Link } from "react-router-dom";
import {
  Activity,
  Award,
  BookOpen,
  Briefcase,
  CheckCircle2,
  Cloud,
  Code2,
  Cpu,
  Database,
  Globe,
  Layers,
  MessageSquare,
  Pencil,
  Plus,
  Search,
  Sparkles,
  Target,
  Trash2,
  TrendingUp,
  Users,
  Wrench,
  X,
} from "lucide-react";
import StatCard from "../../components/StatCard";
import { api } from "../../services/api";

const PROFESSIONAL_CATEGORIES = [
  "Programming",
  "Database",
  "Web Development",
  "AI & Machine Learning",
  "Cloud Computing",
  "Communication",
];

function getProficiencyMeta(level) {
  const val = Number(level) || 0;
  if (val >= 80) {
    return {
      label: "Advanced",
      badgeClass: "bg-emerald-50 text-emerald-700 border-emerald-200",
      barClass: "bg-emerald-500",
      textClass: "text-emerald-700",
    };
  }
  if (val >= 50) {
    return {
      label: "Intermediate",
      badgeClass: "bg-blue-50 text-blue-700 border-blue-200",
      barClass: "bg-blue-600",
      textClass: "text-blue-700",
    };
  }
  return {
    label: "Beginner",
    badgeClass: "bg-amber-50 text-amber-700 border-amber-200",
    barClass: "bg-amber-500",
    textClass: "text-amber-700",
  };
}

function getCategoryIcon(category = "") {
  const c = category.toLowerCase();
  if (c.includes("program")) return Code2;
  if (c.includes("data")) return Database;
  if (c.includes("web")) return Globe;
  if (c.includes("ai") || c.includes("machine")) return Cpu;
  if (c.includes("cloud")) return Cloud;
  if (c.includes("comm") || c.includes("soft")) return MessageSquare;
  return Layers;
}

export default function SkillManagementPage() {
  const [skills, setSkills] = useState([]);
  const [catalog, setCatalog] = useState([]);
  const [gaps, setGaps] = useState([]);
  const [careers, setCareers] = useState([]);
  const [loading, setLoading] = useState(true);

  const [searchQuery, setSearchQuery] = useState("");
  const [categoryFilter, setCategoryFilter] = useState("all");
  const [levelFilter, setLevelFilter] = useState("all");
  const [sortBy, setSortBy] = useState("proficiency_desc");

  const [showAddModal, setShowAddModal] = useState(false);
  const [addForm, setAddForm] = useState({
    skill_name: "",
    skill_type: "technical",
    category: "Programming",
    proficiency_level: 70,
    years_experience: 1.0,
  });

  const [editingSkill, setEditingSkill] = useState(null);
  const [editForm, setEditForm] = useState({
    proficiency_level: 70,
    years_experience: 1.0,
    category: "Programming",
    skill_type: "technical",
  });

  const [deletingSkill, setDeletingSkill] = useState(null);
  const [saving, setSaving] = useState(false);
  const [banner, setBanner] = useState(null);

  const loadAll = useCallback(async () => {
    setLoading(true);
    try {
      const [mySkills, cat, skillGaps, careerList] = await Promise.all([
        api.getMySkills(),
        api.getSkillCatalog(),
        api.getSkillGaps().catch(() => []),
        api.getCareerRecommendations().catch(() => []),
      ]);
      setSkills(mySkills);
      setCatalog(cat);
      setGaps(skillGaps);
      setCareers(careerList);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadAll();
    window.addEventListener("skillsync:refresh", loadAll);
    return () => window.removeEventListener("skillsync:refresh", loadAll);
  }, [loadAll]);

  const gapBySkill = useMemo(() => {
    const map = {};
    gaps.forEach((g) => {
      map[g.skill_name.toLowerCase()] = g;
    });
    return map;
  }, [gaps]);

  const allCategories = useMemo(() => {
    const set = new Set(PROFESSIONAL_CATEGORIES);
    skills.forEach((s) => s.category && set.add(s.category));
    return Array.from(set);
  }, [skills]);

  const summary = useMemo(() => {
    const total = skills.length;
    const technical = skills.filter((s) => s.skill_type === "technical");
    const soft = skills.filter((s) => s.skill_type === "soft");
    const avgAll = total
      ? Math.round(skills.reduce((acc, s) => acc + s.proficiency_level, 0) / total)
      : 0;
    const avgTech = technical.length
      ? Math.round(technical.reduce((acc, s) => acc + s.proficiency_level, 0) / technical.length)
      : 0;
    const avgSoft = soft.length
      ? Math.round(soft.reduce((acc, s) => acc + s.proficiency_level, 0) / soft.length)
      : 0;
    const categoriesCovered = new Set(skills.map((s) => s.category)).size;
    return {
      total,
      technicalCount: technical.length,
      softCount: soft.length,
      avgAll,
      avgTech,
      avgSoft,
      categoriesCovered,
    };
  }, [skills]);

  const filteredAndSorted = useMemo(() => {
    const q = searchQuery.trim().toLowerCase();
    const list = skills.filter((s) => {
      if (q && !s.name.toLowerCase().includes(q) && !s.category.toLowerCase().includes(q)) {
        return false;
      }
      if (categoryFilter !== "all" && s.category !== categoryFilter) {
        return false;
      }
      if (levelFilter !== "all") {
        const tier = getProficiencyMeta(s.proficiency_level).label.toLowerCase();
        if (tier !== levelFilter) return false;
      }
      return true;
    });

    list.sort((a, b) => {
      if (sortBy === "proficiency_desc") return b.proficiency_level - a.proficiency_level;
      if (sortBy === "proficiency_asc") return a.proficiency_level - b.proficiency_level;
      if (sortBy === "name_asc") return a.name.localeCompare(b.name);
      if (sortBy === "experience_desc") return b.years_experience - a.years_experience;
      return 0;
    });
    return list;
  }, [skills, searchQuery, categoryFilter, levelFilter, sortBy]);

  const technicalSkills = useMemo(
    () => filteredAndSorted.filter((s) => s.skill_type === "technical"),
    [filteredAndSorted]
  );
  const softSkills = useMemo(
    () => filteredAndSorted.filter((s) => s.skill_type === "soft"),
    [filteredAndSorted]
  );

  const availableCatalog = useMemo(() => {
    const existingNames = new Set(skills.map((s) => s.name.toLowerCase()));
    return catalog.filter((c) => !existingNames.has(c.name.toLowerCase()));
  }, [catalog, skills]);

  const handleCreateSkill = async (e) => {
    e.preventDefault();
    if (!addForm.skill_name.trim()) return;
    setSaving(true);
    try {
      await api.addMySkill({
        ...addForm,
        skill_name: addForm.skill_name.trim(),
        proficiency_level: Number(addForm.proficiency_level),
        years_experience: Number(addForm.years_experience),
      });
      setBanner({
        tone: "success",
        text: `Added '${addForm.skill_name.trim()}' (${addForm.proficiency_level}%) and synced AI Skill Analysis, Skill Gaps, Career Paths & Roadmap.`,
      });
      setShowAddModal(false);
      setAddForm({
        skill_name: "",
        skill_type: "technical",
        category: "Programming",
        proficiency_level: 70,
        years_experience: 1.0,
      });
      await loadAll();
      window.dispatchEvent(new CustomEvent("skillsync:refresh"));
    } catch (err) {
      setBanner({ tone: "error", text: err.message });
    } finally {
      setSaving(false);
    }
  };

  const handleQuickAddCatalog = async (catSkill) => {
    setSaving(true);
    try {
      await api.addMySkill({ skill_id: catSkill.id, proficiency_level: 65, years_experience: 0.5 });
      setBanner({
        tone: "success",
        text: `Added '${catSkill.name}' from verified catalog and synced AI recommendations.`,
      });
      await loadAll();
      window.dispatchEvent(new CustomEvent("skillsync:refresh"));
    } catch (err) {
      setBanner({ tone: "error", text: err.message });
    } finally {
      setSaving(false);
    }
  };

  const openEditModal = (skill) => {
    setEditingSkill(skill);
    setEditForm({
      proficiency_level: skill.proficiency_level,
      years_experience: skill.years_experience,
      category: skill.category,
      skill_type: skill.skill_type,
    });
  };

  const handleSaveEdit = async (e) => {
    e.preventDefault();
    if (!editingSkill) return;
    setSaving(true);
    try {
      await api.updateMySkill(editingSkill.id, {
        proficiency_level: Number(editForm.proficiency_level),
        years_experience: Number(editForm.years_experience),
        category: editForm.category,
        skill_type: editForm.skill_type,
      });
      setBanner({
        tone: "success",
        text: `Updated '${editingSkill.name}' to ${editForm.proficiency_level}% (${getProficiencyMeta(editForm.proficiency_level).label}) and synced AI modules.`,
      });
      setEditingSkill(null);
      await loadAll();
      window.dispatchEvent(new CustomEvent("skillsync:refresh"));
    } catch (err) {
      setBanner({ tone: "error", text: err.message });
    } finally {
      setSaving(false);
    }
  };

  const handleConfirmDelete = async () => {
    if (!deletingSkill) return;
    setSaving(true);
    try {
      await api.deleteMySkill(deletingSkill.id);
      setBanner({
        tone: "success",
        text: `Removed '${deletingSkill.name}' and updated AI Skill Analysis & Skill Gaps.`,
      });
      setDeletingSkill(null);
      await loadAll();
      window.dispatchEvent(new CustomEvent("skillsync:refresh"));
    } catch (err) {
      setBanner({ tone: "error", text: err.message });
    } finally {
      setSaving(false);
    }
  };

  const renderSkillCard = (skill) => {
    const meta = getProficiencyMeta(skill.proficiency_level);
    const CatIcon = getCategoryIcon(skill.category);
    const gapInfo = gapBySkill[skill.name.toLowerCase()];

    return (
      <div
        key={skill.id}
        className="group bg-white rounded-2xl border border-slate-200/90 p-5 shadow-sm hover:shadow-md hover:border-blue-300 transition-all flex flex-col justify-between gap-4"
      >
        <div className="space-y-3">
          <div className="flex items-start justify-between gap-3">
            <div className="flex items-start gap-3 min-w-0">
              <div className="w-10 h-10 rounded-xl bg-slate-100 text-slate-700 group-hover:bg-blue-50 group-hover:text-blue-600 grid place-items-center shrink-0 transition-colors">
                <CatIcon className="w-5 h-5" />
              </div>
              <div className="min-w-0">
                <h3 className="font-bold text-slate-900 truncate">{skill.name}</h3>
                <div className="flex flex-wrap items-center gap-1.5 mt-1">
                  <span className="text-[11px] font-semibold px-2 py-0.5 rounded-md bg-slate-100 text-slate-700">
                    {skill.category}
                  </span>
                  <span className="text-[11px] text-slate-400 capitalize">
                    • {skill.source.replace("_", " ")}
                  </span>
                </div>
              </div>
            </div>

            <div className="flex items-center gap-1 shrink-0">
              <button
                type="button"
                onClick={() => openEditModal(skill)}
                className="p-2 rounded-lg text-slate-500 hover:text-blue-600 hover:bg-blue-50 transition"
                title={`Edit ${skill.name}`}
              >
                <Pencil className="w-4 h-4" />
              </button>
              <button
                type="button"
                onClick={() => setDeletingSkill(skill)}
                className="p-2 rounded-lg text-slate-400 hover:text-rose-600 hover:bg-rose-50 transition"
                title={`Delete ${skill.name}`}
              >
                <Trash2 className="w-4 h-4" />
              </button>
            </div>
          </div>

          <div className="space-y-1.5">
            <div className="flex items-center justify-between text-xs">
              <span className={`px-2.5 py-0.5 rounded-full font-bold border ${meta.badgeClass}`}>
                {meta.label}
              </span>
              <span className={`font-extrabold text-sm ${meta.textClass}`}>
                {skill.proficiency_level}%
              </span>
            </div>
            <div className="h-2.5 bg-slate-100 rounded-full overflow-hidden">
              <div
                className={`h-full rounded-full transition-all duration-300 ${meta.barClass}`}
                style={{ width: `${skill.proficiency_level}%` }}
              />
            </div>
          </div>
        </div>

        <div className="pt-3 border-t border-slate-100 flex items-center justify-between text-xs text-slate-500">
          <span>{skill.years_experience} yrs experience</span>
          {gapInfo ? (
            gapInfo.gap_score < 0 ? (
              <span className="font-semibold text-rose-600">
                Target Gap: {gapInfo.gap_score}% (Req {gapInfo.required_level}%)
              </span>
            ) : (
              <span className="font-semibold text-emerald-600 flex items-center gap-1">
                <CheckCircle2 className="w-3.5 h-3.5" /> Benchmark Met
              </span>
            )
          ) : (
            <span className="text-slate-400">Saved in Database</span>
          )}
        </div>
      </div>
    );
  };

  if (loading) {
    return (
      <div className="py-16 text-center text-slate-500 font-medium">
        Loading Enterprise Skill Management Dashboard...
      </div>
    );
  }

  const topCareer = careers[0];
  const openGapsCount = gaps.filter((g) => g.gap_score < 0).length;

  return (
    <div className="space-y-6">
      {/* Page Header */}
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-900 tracking-tight">Skill Management</h1>
          <p className="text-sm text-slate-500 mt-0.5">
            Manage your technical and soft skill portfolio synced with PostgreSQL and LangGraph AI Agents.
          </p>
        </div>

        <button
          type="button"
          onClick={() => setShowAddModal(true)}
          className="inline-flex items-center gap-2 bg-blue-600 hover:bg-blue-700 text-white font-semibold px-4 py-2.5 rounded-xl text-sm shadow-sm transition"
        >
          <Plus className="w-4 h-4" /> Add Skill
        </button>
      </div>

      {banner && (
        <div
          className={`px-4 py-3 rounded-xl text-sm border flex items-center justify-between gap-3 ${
            banner.tone === "error"
              ? "bg-rose-50 border-rose-200 text-rose-800"
              : "bg-emerald-50 border-emerald-200 text-emerald-900"
          }`}
        >
          <div className="flex items-center gap-2">
            <Sparkles className="w-4 h-4 shrink-0" />
            <span>{banner.text}</span>
          </div>
          <button
            type="button"
            onClick={() => setBanner(null)}
            className="text-xs font-semibold opacity-75 hover:opacity-100"
          >
            Dismiss
          </button>
        </div>
      )}

      {/* Summary KPI Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-4 gap-4">
        <StatCard
          title="Total Skills"
          value={summary.total}
          subtitle={`${summary.categoriesCovered} categories covered`}
          icon={Wrench}
          tone="blue"
        />
        <StatCard
          title="Technical Skills"
          value={summary.technicalCount}
          subtitle={`Avg proficiency: ${summary.avgTech}%`}
          icon={Code2}
          tone="teal"
        />
        <StatCard
          title="Soft Skills"
          value={summary.softCount}
          subtitle={`Avg proficiency: ${summary.avgSoft}%`}
          icon={Users}
          tone="violet"
        />
        <StatCard
          title="Average Proficiency"
          value={`${summary.avgAll}%`}
          subtitle={`Overall tier: ${getProficiencyMeta(summary.avgAll).label}`}
          icon={Award}
          tone="emerald"
        />
      </div>

      {/* Live AI Module Integration Bar */}
      <div className="bg-gradient-to-r from-brand-950 to-brand-900 text-white rounded-2xl p-5 shadow-sm flex flex-wrap items-center justify-between gap-4">
        <div className="space-y-1">
          <div className="text-xs font-semibold uppercase tracking-wider text-sky-300 flex items-center gap-1.5">
            <TrendingUp className="w-3.5 h-3.5" /> Connected AI Intelligence
          </div>
          <p className="text-sm text-slate-200">
            {summary.total === 0 ? (
              <>
                Add your skills using <strong className="text-white">+ Add Skill</strong> or take an{" "}
                <strong className="text-white">Assessment</strong> to compute your{" "}
                <strong className="text-sky-300">AI Skill Analysis</strong>,{" "}
                <strong className="text-white">{openGapsCount} Skill Gaps</strong>,{" "}
                <strong className="text-white">Career Matches</strong>, and{" "}
                <strong className="text-white">Learning Roadmap</strong>.
              </>
            ) : (
              <>
                Every skill update automatically recalculates your{" "}
                <strong className="text-white">AI Skill Analysis</strong>,{" "}
                <strong className="text-white">{openGapsCount} Skill Gaps</strong>
                {topCareer && topCareer.match_score > 0 ? (
                  <>
                    , top match <strong className="text-sky-300">{topCareer.title} ({topCareer.match_score}%)</strong>
                  </>
                ) : null}
                , and <strong className="text-white">Learning Roadmap</strong>.
              </>
            )}
          </p>
        </div>

        <div className="flex flex-wrap gap-2">
          <Link to="/skill-analysis" className="inline-flex items-center gap-1.5 bg-white/10 hover:bg-white/20 px-3 py-2 rounded-xl text-xs font-semibold transition">
            <Activity className="w-3.5 h-3.5" /> AI Analysis
          </Link>
          <Link to="/skill-gaps" className="inline-flex items-center gap-1.5 bg-white/10 hover:bg-white/20 px-3 py-2 rounded-xl text-xs font-semibold transition">
            <Target className="w-3.5 h-3.5" /> Skill Gaps
          </Link>
          <Link to="/careers" className="inline-flex items-center gap-1.5 bg-white/10 hover:bg-white/20 px-3 py-2 rounded-xl text-xs font-semibold transition">
            <Briefcase className="w-3.5 h-3.5" /> Career Paths
          </Link>
          <Link to="/roadmap" className="inline-flex items-center gap-1.5 bg-sky-500 hover:bg-sky-400 text-brand-950 px-3 py-2 rounded-xl text-xs font-bold transition">
            <BookOpen className="w-3.5 h-3.5" /> Learning Roadmap
          </Link>
        </div>
      </div>

      {/* Search, Category Filter, Tier Filter & Sort Toolbar */}
      <div className="bg-white rounded-2xl border border-slate-200 p-4 shadow-sm space-y-3">
        <div className="grid grid-cols-1 md:grid-cols-4 gap-3">
          <div className="md:col-span-2 flex items-center gap-2 border border-slate-300 rounded-xl px-3 py-2 focus-within:ring-2 focus-within:ring-blue-500">
            <Search className="w-4 h-4 text-slate-400 shrink-0" />
            <input
              type="text"
              placeholder="Search skills by name or category..."
              className="w-full outline-none text-sm"
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
            />
          </div>

          <select
            aria-label="Filter by level"
            className="border border-slate-300 rounded-xl px-3 py-2 text-sm bg-white outline-none"
            value={levelFilter}
            onChange={(e) => setLevelFilter(e.target.value)}
          >
            <option value="all">All Proficiency Levels</option>
            <option value="advanced">Advanced (80–100%)</option>
            <option value="intermediate">Intermediate (50–79%)</option>
            <option value="beginner">Beginner (&lt; 50%)</option>
          </select>

          <select
            aria-label="Sort skills"
            className="border border-slate-300 rounded-xl px-3 py-2 text-sm bg-white outline-none"
            value={sortBy}
            onChange={(e) => setSortBy(e.target.value)}
          >
            <option value="proficiency_desc">Sort: Highest Proficiency</option>
            <option value="proficiency_asc">Sort: Lowest Proficiency</option>
            <option value="name_asc">Sort: Name (A–Z)</option>
            <option value="experience_desc">Sort: Most Experience</option>
          </select>
        </div>

        <div className="flex flex-wrap items-center gap-2 pt-1">
          <button
            type="button"
            onClick={() => setCategoryFilter("all")}
            className={`px-3 py-1.5 rounded-full text-xs font-semibold transition ${
              categoryFilter === "all"
                ? "bg-blue-600 text-white"
                : "bg-slate-100 text-slate-600 hover:bg-slate-200"
            }`}
          >
            All Categories
          </button>
          {allCategories.map((cat) => (
            <button
              key={cat}
              type="button"
              onClick={() => setCategoryFilter(cat)}
              className={`px-3 py-1.5 rounded-full text-xs font-semibold transition ${
                categoryFilter === cat
                  ? "bg-blue-600 text-white"
                  : "bg-slate-100 text-slate-600 hover:bg-slate-200"
              }`}
            >
              {cat}
            </button>
          ))}
        </div>
      </div>

      {/* Technical Skills Section */}
      <section className="space-y-3">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-2.5">
            <div className="w-8 h-8 rounded-lg bg-blue-50 text-blue-600 grid place-items-center">
              <Code2 className="w-4 h-4" />
            </div>
            <div>
              <h2 className="text-lg font-bold text-slate-900">Technical Skills</h2>
              <p className="text-xs text-slate-500">
                Programming, databases, web frameworks, AI/ML, and cloud competencies
              </p>
            </div>
          </div>
          <span className="text-xs font-bold bg-blue-50 text-blue-700 px-3 py-1 rounded-full">
            {technicalSkills.length} shown
          </span>
        </div>

        {technicalSkills.length === 0 ? (
          <div className="bg-white rounded-2xl border border-dashed border-slate-300 p-8 text-center text-sm text-slate-500">
            No technical skills match your current filter. Click <strong>+ Add Skill</strong> or clear filters.
          </div>
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-4">
            {technicalSkills.map(renderSkillCard)}
          </div>
        )}
      </section>

      {/* Soft Skills Section */}
      <section className="space-y-3">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-2.5">
            <div className="w-8 h-8 rounded-lg bg-violet-50 text-violet-600 grid place-items-center">
              <Users className="w-4 h-4" />
            </div>
            <div>
              <h2 className="text-lg font-bold text-slate-900">Soft Skills</h2>
              <p className="text-xs text-slate-500">
                Communication, analytical reasoning, collaboration, and leadership capabilities
              </p>
            </div>
          </div>
          <span className="text-xs font-bold bg-violet-50 text-violet-700 px-3 py-1 rounded-full">
            {softSkills.length} shown
          </span>
        </div>

        {softSkills.length === 0 ? (
          <div className="bg-white rounded-2xl border border-dashed border-slate-300 p-8 text-center text-sm text-slate-500">
            No soft skills match your current filter. Add Communication or Problem Solving skills to complete your profile.
          </div>
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-4">
            {softSkills.map(renderSkillCard)}
          </div>
        )}
      </section>

      {/* Verified Catalog Quick-Add */}
      {availableCatalog.length > 0 && (
        <div className="bg-white rounded-2xl border border-slate-200 p-5 shadow-sm space-y-3">
          <div>
            <h2 className="text-sm font-bold text-slate-900">Quick-Add from Verified Skill Catalog</h2>
            <p className="text-xs text-slate-500">
              One-click add validated skills to evaluate against target career benchmarks
            </p>
          </div>
          <div className="flex flex-wrap gap-2">
            {availableCatalog.map((c) => (
              <button
                key={c.id}
                type="button"
                disabled={saving}
                onClick={() => handleQuickAddCatalog(c)}
                className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-full border border-slate-300 hover:border-blue-500 hover:bg-blue-50 text-xs font-semibold text-slate-700 transition disabled:opacity-50"
              >
                <Plus className="w-3.5 h-3.5 text-blue-600" />
                {c.name}
                <span className="text-slate-400">({c.category})</span>
              </button>
            ))}
          </div>
        </div>
      )}

      {/* Add Skill Modal */}
      {showAddModal && (
        <div className="fixed inset-0 bg-slate-900/50 z-50 grid place-items-center p-4" onClick={() => setShowAddModal(false)}>
          <form
            onSubmit={handleCreateSkill}
            onClick={(e) => e.stopPropagation()}
            className="bg-white rounded-2xl max-w-md w-full p-6 shadow-2xl space-y-4"
          >
            <div className="flex items-center justify-between">
              <h2 className="text-lg font-bold text-slate-900">Add New Skill</h2>
              <button type="button" onClick={() => setShowAddModal(false)} className="text-slate-400 hover:text-slate-700">
                <X className="w-5 h-5" />
              </button>
            </div>

            <label className="block space-y-1 text-xs font-semibold text-slate-700">
              <span>Skill Name</span>
              <input
                type="text"
                required
                placeholder="e.g. Kubernetes, PostgreSQL, Public Speaking"
                className="w-full border border-slate-300 rounded-xl px-3 py-2.5 text-sm outline-none focus:ring-2 focus:ring-blue-500"
                value={addForm.skill_name}
                onChange={(e) => setAddForm({ ...addForm, skill_name: e.target.value })}
              />
            </label>

            <div className="grid grid-cols-2 gap-3">
              <label className="block space-y-1 text-xs font-semibold text-slate-700">
                <span>Skill Type</span>
                <select
                  className="w-full border border-slate-300 rounded-xl px-3 py-2.5 text-sm bg-white"
                  value={addForm.skill_type}
                  onChange={(e) => setAddForm({ ...addForm, skill_type: e.target.value })}
                >
                  <option value="technical">Technical Skill</option>
                  <option value="soft">Soft Skill</option>
                </select>
              </label>

              <label className="block space-y-1 text-xs font-semibold text-slate-700">
                <span>Category</span>
                <select
                  className="w-full border border-slate-300 rounded-xl px-3 py-2.5 text-sm bg-white"
                  value={addForm.category}
                  onChange={(e) => setAddForm({ ...addForm, category: e.target.value })}
                >
                  {allCategories.map((cat) => (
                    <option key={cat} value={cat}>{cat}</option>
                  ))}
                </select>
              </label>
            </div>

            <div className="space-y-1.5">
              <div className="flex items-center justify-between text-xs font-semibold text-slate-700">
                <span>Proficiency Level</span>
                <span className={`px-2 py-0.5 rounded-full border ${getProficiencyMeta(addForm.proficiency_level).badgeClass}`}>
                  {addForm.proficiency_level}% • {getProficiencyMeta(addForm.proficiency_level).label}
                </span>
              </div>
              <input
                type="range"
                min="0"
                max="100"
                className="w-full accent-blue-600"
                value={addForm.proficiency_level}
                onChange={(e) => setAddForm({ ...addForm, proficiency_level: Number(e.target.value) })}
              />
            </div>

            <label className="block space-y-1 text-xs font-semibold text-slate-700">
              <span>Years of Experience</span>
              <input
                type="number"
                step="0.5"
                min="0"
                max="20"
                className="w-full border border-slate-300 rounded-xl px-3 py-2 text-sm"
                value={addForm.years_experience}
                onChange={(e) => setAddForm({ ...addForm, years_experience: e.target.value })}
              />
            </label>

            <div className="flex justify-end gap-2 pt-2">
              <button type="button" onClick={() => setShowAddModal(false)} className="px-4 py-2 rounded-xl border border-slate-300 text-xs font-semibold text-slate-700">
                Cancel
              </button>
              <button type="submit" disabled={saving} className="px-5 py-2 rounded-xl bg-blue-600 hover:bg-blue-700 text-white text-xs font-semibold disabled:opacity-60">
                {saving ? "Saving..." : "Save Skill"}
              </button>
            </div>
          </form>
        </div>
      )}

      {/* Edit Skill Modal */}
      {editingSkill && (
        <div className="fixed inset-0 bg-slate-900/50 z-50 grid place-items-center p-4" onClick={() => setEditingSkill(null)}>
          <form
            onSubmit={handleSaveEdit}
            onClick={(e) => e.stopPropagation()}
            className="bg-white rounded-2xl max-w-md w-full p-6 shadow-2xl space-y-4"
          >
            <div className="flex items-center justify-between">
              <div>
                <h2 className="text-lg font-bold text-slate-900">Edit {editingSkill.name}</h2>
                <p className="text-xs text-slate-500">Changes persist to PostgreSQL and refresh AI modules</p>
              </div>
              <button type="button" onClick={() => setEditingSkill(null)} className="text-slate-400 hover:text-slate-700">
                <X className="w-5 h-5" />
              </button>
            </div>

            <div className="grid grid-cols-2 gap-3">
              <label className="block space-y-1 text-xs font-semibold text-slate-700">
                <span>Skill Type</span>
                <select
                  className="w-full border border-slate-300 rounded-xl px-3 py-2.5 text-sm bg-white"
                  value={editForm.skill_type}
                  onChange={(e) => setEditForm({ ...editForm, skill_type: e.target.value })}
                >
                  <option value="technical">Technical Skill</option>
                  <option value="soft">Soft Skill</option>
                </select>
              </label>

              <label className="block space-y-1 text-xs font-semibold text-slate-700">
                <span>Category</span>
                <select
                  className="w-full border border-slate-300 rounded-xl px-3 py-2.5 text-sm bg-white"
                  value={editForm.category}
                  onChange={(e) => setEditForm({ ...editForm, category: e.target.value })}
                >
                  {allCategories.map((cat) => (
                    <option key={cat} value={cat}>{cat}</option>
                  ))}
                </select>
              </label>
            </div>

            <div className="space-y-1.5">
              <div className="flex items-center justify-between text-xs font-semibold text-slate-700">
                <span>Proficiency Level</span>
                <span className={`px-2 py-0.5 rounded-full border ${getProficiencyMeta(editForm.proficiency_level).badgeClass}`}>
                  {editForm.proficiency_level}% • {getProficiencyMeta(editForm.proficiency_level).label}
                </span>
              </div>
              <input
                type="range"
                min="0"
                max="100"
                className="w-full accent-blue-600"
                value={editForm.proficiency_level}
                onChange={(e) => setEditForm({ ...editForm, proficiency_level: Number(e.target.value) })}
              />
            </div>

            <label className="block space-y-1 text-xs font-semibold text-slate-700">
              <span>Years of Experience</span>
              <input
                type="number"
                step="0.5"
                min="0"
                max="20"
                className="w-full border border-slate-300 rounded-xl px-3 py-2 text-sm"
                value={editForm.years_experience}
                onChange={(e) => setEditForm({ ...editForm, years_experience: e.target.value })}
              />
            </label>

            <div className="flex justify-end gap-2 pt-2">
              <button type="button" onClick={() => setEditingSkill(null)} className="px-4 py-2 rounded-xl border border-slate-300 text-xs font-semibold text-slate-700">
                Cancel
              </button>
              <button type="submit" disabled={saving} className="px-5 py-2 rounded-xl bg-blue-600 hover:bg-blue-700 text-white text-xs font-semibold disabled:opacity-60">
                {saving ? "Updating..." : "Update Skill"}
              </button>
            </div>
          </form>
        </div>
      )}

      {/* Delete Confirmation Modal */}
      {deletingSkill && (
        <div className="fixed inset-0 bg-slate-900/50 z-50 grid place-items-center p-4" onClick={() => setDeletingSkill(null)}>
          <div
            onClick={(e) => e.stopPropagation()}
            className="bg-white rounded-2xl max-w-sm w-full p-6 shadow-2xl space-y-4"
          >
            <h2 className="text-lg font-bold text-slate-900">Delete {deletingSkill.name}?</h2>
            <p className="text-sm text-slate-600">
              This removes <strong>{deletingSkill.name}</strong> from your skill profile and updates your AI Skill Analysis and Skill Gap calculations.
            </p>
            <div className="flex justify-end gap-2">
              <button type="button" onClick={() => setDeletingSkill(null)} className="px-4 py-2 rounded-xl border border-slate-300 text-xs font-semibold text-slate-700">
                Cancel
              </button>
              <button type="button" disabled={saving} onClick={handleConfirmDelete} className="px-4 py-2 rounded-xl bg-rose-600 hover:bg-rose-700 text-white text-xs font-semibold disabled:opacity-60">
                {saving ? "Deleting..." : "Delete Skill"}
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
