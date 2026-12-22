import { useEffect, useState } from "react";
import {
  AlertTriangle,
  Calendar,
  Check,
  CheckCircle2,
  Clock,
  Edit2,
  Lock,
  Plus,
  RotateCcw,
  Target,
  Trash2,
  TrendingUp,
  X,
} from "lucide-react";
import { roadmapApi } from "../../api/endpoints";
import { ProgressTrendChart } from "../../components/charts/SkillCharts";
import { GlassCard, StatusBadge } from "../../components/common/UIPrimitives";
import { extractApiError } from "../../utils/errorHelpers";

const PRIORITY_VARIANT = {
  high: "danger",
  medium: "warning",
  low: "info",
};

export function ProgressTracking() {
  const [overview, setOverview] = useState(null);
  const [goals, setGoals] = useState([]);
  const [activity, setActivity] = useState([]);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");

  const [title, setTitle] = useState("");
  const [targetDate, setTargetDate] = useState("");
  const [priority, setPriority] = useState("medium");

  const [editingGoalId, setEditingGoalId] = useState(null);
  const [editForm, setEditForm] = useState({ title: "", target_date: "", priority: "medium" });

  const load = async () => {
    setError("");
    try {
      const [ovRes, gRes, aRes] = await Promise.all([
        roadmapApi.getProgressOverview(),
        roadmapApi.listGoals(),
        roadmapApi.getActivity(),
      ]);
      setOverview(ovRes.data);
      setGoals(gRes.data);
      setActivity(aRes.data);
    } catch (err) {
      setError(extractApiError(err, "Unable to load your learning progress and goals."));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, []);

  const addGoal = async (e) => {
    e.preventDefault();
    const cleaned = title.trim();
    if (cleaned.length < 3) {
      setError("Goal title must be at least 3 characters.");
      return;
    }
    setError("");
    setSaving(true);
    try {
      await roadmapApi.createGoal({
        title: cleaned,
        target_date: targetDate || null,
        priority,
      });
      setTitle("");
      setTargetDate("");
      setPriority("medium");
      await load();
    } catch (err) {
      setError(extractApiError(err, "Failed to save learning goal."));
    } finally {
      setSaving(false);
    }
  };

  const startEdit = (goal) => {
    setEditingGoalId(goal.id);
    setEditForm({
      title: goal.title,
      target_date: goal.target_date || "",
      priority: goal.priority || "medium",
    });
  };

  const saveEdit = async (goalId) => {
    const cleaned = editForm.title.trim();
    if (cleaned.length < 3) {
      setError("Goal title must be at least 3 characters.");
      return;
    }
    setError("");
    setSaving(true);
    try {
      await roadmapApi.updateGoal(goalId, {
        title: cleaned,
        target_date: editForm.target_date || null,
        priority: editForm.priority,
      });
      setEditingGoalId(null);
      await load();
    } catch (err) {
      setError(extractApiError(err, "Failed to update learning goal."));
    } finally {
      setSaving(false);
    }
  };

  const toggleGoalCompletion = async (goal) => {
    const nextStatus = goal.status === "completed" ? "active" : "completed";
    setError("");
    setSaving(true);
    try {
      await roadmapApi.updateGoal(goal.id, { status: nextStatus });
      await load();
    } catch (err) {
      setError(extractApiError(err, "Failed to update goal status."));
    } finally {
      setSaving(false);
    }
  };

  const removeGoal = async (goalId) => {
    setError("");
    setSaving(true);
    try {
      await roadmapApi.deleteGoal(goalId);
      if (editingGoalId === goalId) setEditingGoalId(null);
      await load();
    } catch (err) {
      setError(extractApiError(err, "Failed to delete learning goal."));
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-xl font-bold text-white">Learning Progress &amp; Goals</h2>
        <p className="text-sm text-slate-400">
          Set measurable milestones and review your verified learning timeline.
        </p>
      </div>

      {error && (
        <div className="p-3 rounded-xl bg-rose-500/10 border border-rose-400/30 text-rose-200 text-xs flex items-center gap-2">
          <AlertTriangle className="w-4 h-4 shrink-0" />
          <span>{error}</span>
        </div>
      )}

      <GlassCard className="space-y-4">
        <div className="flex flex-col md:flex-row md:items-center justify-between gap-3">
          <div>
            <h3 className="text-base font-semibold text-white flex items-center gap-2">
              <TrendingUp className="w-4 h-4 text-cyan-400" /> Goal Completion Overview
            </h3>
            <p className="text-xs text-slate-400 mt-0.5">
              Verified progress trend across completed assessments, learning goals, and roadmap modules.
            </p>
          </div>
          {overview && (
            <div className="flex flex-wrap gap-2 text-xs">
              <span className="px-2.5 py-1 rounded-lg bg-navy-900/80 border border-slate-800 text-slate-200">
                Goals Completed:{" "}
                <strong className="text-cyan-300">
                  {overview.completed_goals}/{overview.total_goals}
                </strong>
              </span>
              <span className="px-2.5 py-1 rounded-lg bg-navy-900/80 border border-slate-800 text-slate-200">
                Assessments Passed:{" "}
                <strong className="text-emerald-300">
                  {overview.passed_assessments}/{overview.total_assessments}
                </strong>
              </span>
              <span className="px-2.5 py-1 rounded-lg bg-navy-900/80 border border-slate-800 text-slate-200">
                Avg Assessment:{" "}
                <strong className="text-purple-300">{overview.avg_assessment_score}%</strong>
              </span>
            </div>
          )}
        </div>
        <ProgressTrendChart data={overview?.trend_points || []} loading={loading} />
      </GlassCard>

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        <GlassCard theme="blue" className="lg:col-span-7 space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <h3 className="text-base font-semibold text-white flex items-center gap-2">
              <Target className="w-4 h-4 text-cyan-400" /> Active Learning Goals
            </h3>
            <span className="inline-flex items-center gap-1.5 text-[11px] text-cyan-300 bg-cyan-500/10 border border-cyan-400/25 px-2.5 py-1 rounded-full">
              <Lock className="w-3 h-3" /> Progress auto-calculated from assessments
            </span>
          </div>

          <form onSubmit={addGoal} className="grid grid-cols-1 sm:grid-cols-12 gap-2.5">
            <input
              required
              minLength={3}
              placeholder="e.g., Complete FastAPI & PostgreSQL capstone"
              value={title}
              onChange={(e) => setTitle(e.target.value)}
              className="input-field sm:col-span-6"
            />
            <input
              type="date"
              aria-label="Target deadline"
              value={targetDate}
              onChange={(e) => setTargetDate(e.target.value)}
              className="input-field sm:col-span-3"
            />
            <select
              aria-label="Goal priority"
              value={priority}
              onChange={(e) => setPriority(e.target.value)}
              className="input-field sm:col-span-3"
            >
              <option value="high">High Priority</option>
              <option value="medium">Medium Priority</option>
              <option value="low">Low Priority</option>
            </select>
            <button type="submit" disabled={saving} className="btn-primary sm:col-span-12 justify-center">
              <Plus className="w-4 h-4" /> Add Goal
            </button>
          </form>

          {loading ? (
            <div className="py-8 text-center text-sm text-slate-400">
              Loading your saved learning goals...
            </div>
          ) : goals.length === 0 ? (
            <div className="py-8 px-4 rounded-xl bg-navy-900/60 border border-dashed border-slate-700 text-center space-y-1.5">
              <Target className="w-6 h-6 text-cyan-400/80 mx-auto" />
              <p className="text-sm font-medium text-slate-200">No learning goals added yet.</p>
              <p className="text-xs text-slate-400">
                Create a goal above with a target deadline and priority — its progress updates automatically as you complete assessments and roadmap modules.
              </p>
            </div>
          ) : (
            <div className="space-y-3">
              {goals.map((g) => {
                const isEditing = editingGoalId === g.id;
                const isCompleted = g.status === "completed";
                return (
                  <div
                    key={g.id}
                    className={`p-4 rounded-xl bg-navy-900/75 border space-y-2.5 ${
                      isCompleted ? "border-emerald-500/35" : "border-slate-800"
                    }`}
                  >
                    {isEditing ? (
                      <div className="space-y-2.5">
                        <input
                          value={editForm.title}
                          onChange={(e) => setEditForm({ ...editForm, title: e.target.value })}
                          className="input-field w-full text-sm"
                          placeholder="Goal title"
                        />
                        <div className="grid grid-cols-2 gap-2.5">
                          <input
                            type="date"
                            value={editForm.target_date}
                            onChange={(e) =>
                              setEditForm({ ...editForm, target_date: e.target.value })
                            }
                            className="input-field text-xs"
                          />
                          <select
                            value={editForm.priority}
                            onChange={(e) => setEditForm({ ...editForm, priority: e.target.value })}
                            className="input-field text-xs"
                          >
                            <option value="high">High Priority</option>
                            <option value="medium">Medium Priority</option>
                            <option value="low">Low Priority</option>
                          </select>
                        </div>
                        <div className="flex justify-end gap-2">
                          <button
                            type="button"
                            onClick={() => setEditingGoalId(null)}
                            className="btn-secondary text-xs py-1 px-2.5"
                          >
                            <X className="w-3.5 h-3.5" /> Cancel
                          </button>
                          <button
                            type="button"
                            disabled={saving}
                            onClick={() => saveEdit(g.id)}
                            className="btn-primary text-xs py-1 px-3"
                          >
                            <Check className="w-3.5 h-3.5" /> Save Changes
                          </button>
                        </div>
                      </div>
                    ) : (
                      <>
                        <div className="flex items-start justify-between gap-3">
                          <div className="space-y-1 min-w-0">
                            <p className="text-sm font-semibold text-white break-words">{g.title}</p>
                            <div className="flex flex-wrap items-center gap-2">
                              <StatusBadge
                                label={`${(g.priority || "medium").toUpperCase()} PRIORITY`}
                                variant={PRIORITY_VARIANT[g.priority] || "info"}
                              />
                              <StatusBadge
                                label={isCompleted ? "COMPLETED" : "ACTIVE"}
                                variant={isCompleted ? "success" : "neutral"}
                              />
                              {g.target_date && (
                                <span className="inline-flex items-center gap-1 text-[11px] text-slate-300">
                                  <Calendar className="w-3 h-3 text-cyan-400" />
                                  {g.target_date}
                                </span>
                              )}
                            </div>
                          </div>

                          <div className="flex items-center gap-1.5 shrink-0">
                            <StatusBadge
                              label={`${g.progress_percent}%`}
                              variant={g.progress_percent === 100 || isCompleted ? "success" : "info"}
                            />
                            <button
                              type="button"
                              disabled={saving}
                              onClick={() => toggleGoalCompletion(g)}
                              title={isCompleted ? "Reopen goal" : "Mark completed"}
                              aria-label={isCompleted ? `Reopen ${g.title}` : `Complete ${g.title}`}
                              className="text-emerald-400 hover:text-emerald-300 p-1"
                            >
                              {isCompleted ? (
                                <RotateCcw className="w-3.5 h-3.5" />
                              ) : (
                                <CheckCircle2 className="w-3.5 h-3.5" />
                              )}
                            </button>
                            <button
                              type="button"
                              onClick={() => startEdit(g)}
                              title="Edit goal"
                              aria-label={`Edit ${g.title}`}
                              className="text-cyan-300 hover:text-cyan-200 p-1"
                            >
                              <Edit2 className="w-3.5 h-3.5" />
                            </button>
                            <button
                              type="button"
                              disabled={saving}
                              onClick={() => removeGoal(g.id)}
                              title="Delete goal"
                              aria-label={`Remove ${g.title}`}
                              className="text-rose-400 hover:text-rose-300 p-1"
                            >
                              <Trash2 className="w-3.5 h-3.5" />
                            </button>
                          </div>
                        </div>

                        <div className="h-2.5 w-full rounded-full bg-navy-950 border border-slate-800 overflow-hidden">
                          <div
                            className="h-full rounded-full bg-gradient-to-r from-electric-500 via-purple-500 to-cyan-400 transition-all duration-500"
                            style={{ width: `${Math.max(0, Math.min(100, g.progress_percent))}%` }}
                          />
                        </div>
                        <div className="flex items-center justify-between text-[11px] text-slate-400">
                          <span>Auto-updated from verified assessment &amp; skill performance</span>
                          <span>Added {new Date(g.created_at).toLocaleDateString()}</span>
                        </div>
                      </>
                    )}
                  </div>
                );
              })}
            </div>
          )}
        </GlassCard>

        <GlassCard className="lg:col-span-5">
          <h3 className="text-base font-semibold text-white flex items-center gap-2 mb-4">
            <Clock className="w-4 h-4 text-cyan-400" /> Activity History
          </h3>
          {loading ? (
            <div className="py-8 text-center text-sm text-slate-400">
              Loading activity history...
            </div>
          ) : activity.length === 0 ? (
            <div className="py-8 text-center text-sm text-slate-400">
              No recent activity yet. Add a goal or complete an assessment to begin.
            </div>
          ) : (
            <div className="space-y-3 max-h-[460px] overflow-y-auto pr-1">
              {activity.map((act) => (
                <div key={act.id} className="p-3 rounded-xl bg-navy-900/70 border border-slate-800 text-xs">
                  <p className="text-slate-100 font-medium">{act.description}</p>
                  <p className="text-slate-500 mt-1">
                    {new Date(act.created_at).toLocaleString()}
                  </p>
                </div>
              ))}
            </div>
          )}
        </GlassCard>
      </div>
    </div>
  );
}
