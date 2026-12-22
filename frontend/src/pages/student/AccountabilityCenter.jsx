import { useEffect, useMemo, useState } from "react";
import {
  AlertTriangle,
  Bell,
  BellOff,
  CalendarClock,
  CheckCircle2,
  Clock,
  Edit3,
  FileBarChart2,
  History,
  Mail,
  Plus,
  RefreshCw,
  ShieldCheck,
  Sparkles,
  Trash2,
  XCircle,
} from "lucide-react";
import { accountabilityApi } from "../../api/endpoints";
import { GlassCard, MetricCard, StatusBadge } from "../../components/common/UIPrimitives";
import { extractApiError } from "../../utils/errorHelpers";

const DAYS_OF_WEEK = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"];

const COMMON_TIMEZONES = [
  "Asia/Kolkata",
  "UTC",
  "America/New_York",
  "America/Los_Angeles",
  "Europe/London",
  "Asia/Singapore",
];

const todayIso = () => new Date().toISOString().slice(0, 10);

export function AccountabilityCenter() {
  const [dashboard, setDashboard] = useState(null);
  const [loading, setLoading] = useState(true);
  const [busyAction, setBusyAction] = useState("");
  const [error, setError] = useState("");
  const [toast, setToast] = useState("");

  // Activity filter & forms
  const [activityTab, setActivityTab] = useState("all");
  const [newActivity, setNewActivity] = useState({
    title: "",
    skill_name: "",
    activity_type: "study",
    priority: "medium",
    estimated_minutes: 60,
    scheduled_date: todayIso(),
    scheduled_start_time: "18:00",
    description: "",
  });

  // Rescheduling state
  const [rescheduleTarget, setRescheduleTarget] = useState(null);
  const [rescheduleForm, setRescheduleForm] = useState({
    scheduled_date: todayIso(),
    scheduled_start_time: "18:00",
    reason: "",
  });

  // Schedule settings state
  const [scheduleSettings, setScheduleSettings] = useState({
    weekly_study_hours_target: 10,
    timezone: "Asia/Kolkata",
    available_days: ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat"],
  });

  // Recovery planner inputs & editable slots
  const [recoveryInput, setRecoveryInput] = useState({
    available_hours: 6,
    preferred_days: ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat"],
    student_note: "",
  });
  const [editedSlots, setEditedSlots] = useState({});

  // Notification preferences state
  const [prefForm, setPrefForm] = useState(null);

  const loadDashboard = async () => {
    setLoading(true);
    setError("");
    try {
      const { data } = await accountabilityApi.getDashboard();
      setDashboard(data);
      if (data.schedule) {
        setScheduleSettings({
          weekly_study_hours_target: data.schedule.weekly_study_hours_target ?? 10,
          timezone: data.schedule.timezone || "Asia/Kolkata",
          available_days: data.schedule.available_days || ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat"],
        });
      }
      if (data.preferences) {
        setPrefForm({
          in_app_enabled: data.preferences.in_app_enabled,
          email_enabled: data.preferences.email_enabled,
          daily_reminder_enabled: data.preferences.daily_reminder_enabled,
          daily_reminder_time: data.preferences.daily_reminder_time || "09:00",
          deadline_reminder_hours: data.preferences.deadline_reminder_hours ?? 24,
          weekly_summary_enabled: data.preferences.weekly_summary_enabled,
          timezone: data.preferences.timezone || "Asia/Kolkata",
          quiet_hours_start: data.preferences.quiet_hours_start || "",
          quiet_hours_end: data.preferences.quiet_hours_end || "",
        });
      }
      if (data.active_recovery_plan?.proposed_slots) {
        const slotMap = {};
        for (const slot of data.active_recovery_plan.proposed_slots) {
          slotMap[slot.activity_id] = {
            scheduled_date: slot.scheduled_date,
            scheduled_start_time: slot.scheduled_start_time || "18:00",
          };
        }
        setEditedSlots(slotMap);
      } else {
        setEditedSlots({});
      }
    } catch (err) {
      setError(extractApiError(err, "Failed to load AI Learning Accountability Center."));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadDashboard();
  }, []);

  const flashToast = (msg) => {
    setToast(msg);
    setTimeout(() => setToast(""), 4500);
  };

  const displayedActivities = useMemo(() => {
    if (!dashboard) return [];
    switch (activityTab) {
      case "overdue":
        return dashboard.overdue_activities || [];
      case "incomplete":
        return dashboard.incomplete_activities || [];
      case "completed":
        return dashboard.completed_activities || [];
      case "upcoming":
        return dashboard.upcoming_deadlines || [];
      default:
        return dashboard.all_activities || [];
    }
  }, [dashboard, activityTab]);

  const handleAddActivity = async (e) => {
    e.preventDefault();
    if (!newActivity.title.trim()) return;
    setBusyAction("add-activity");
    setError("");
    try {
      await accountabilityApi.createActivity({
        ...newActivity,
        schedule_id: dashboard?.schedule?.id || null,
        estimated_minutes: Number(newActivity.estimated_minutes) || 60,
        skill_name: newActivity.skill_name.trim() || null,
        description: newActivity.description.trim() || null,
      });
      setNewActivity((prev) => ({ ...prev, title: "", description: "", skill_name: "" }));
      flashToast("Learning activity scheduled cleanly.");
      await loadDashboard();
    } catch (err) {
      setError(extractApiError(err, "Could not create learning activity."));
    } finally {
      setBusyAction("");
    }
  };

  const handleCompleteActivity = async (activity) => {
    setBusyAction(`complete-${activity.id}`);
    setError("");
    try {
      await accountabilityApi.completeActivity(activity.id, {
        actual_minutes: activity.estimated_minutes,
        notes: "Completed via AI Learning Accountability Center",
      });
      flashToast(`Verified completion for "${activity.title}".`);
      await loadDashboard();
    } catch (err) {
      setError(extractApiError(err, "Could not mark activity completed."));
    } finally {
      setBusyAction("");
    }
  };

  const startReschedule = (activity) => {
    setRescheduleTarget(activity.id);
    setRescheduleForm({
      scheduled_date: activity.scheduled_date,
      scheduled_start_time: activity.scheduled_start_time || "18:00",
      reason: "",
    });
  };

  const handleRescheduleSubmit = async (activityId) => {
    setBusyAction(`reschedule-${activityId}`);
    setError("");
    try {
      await accountabilityApi.updateActivity(activityId, {
        scheduled_date: rescheduleForm.scheduled_date,
        scheduled_start_time: rescheduleForm.scheduled_start_time,
        reason: rescheduleForm.reason.trim() || "Student adjusted study slot",
      });
      setRescheduleTarget(null);
      flashToast("Activity rescheduled and recorded in schedule history.");
      await loadDashboard();
    } catch (err) {
      setError(extractApiError(err, "Could not reschedule activity."));
    } finally {
      setBusyAction("");
    }
  };

  const handleDeleteActivity = async (activityId) => {
    setBusyAction(`delete-${activityId}`);
    setError("");
    try {
      await accountabilityApi.deleteActivity(activityId);
      flashToast("Activity removed from schedule.");
      await loadDashboard();
    } catch (err) {
      setError(extractApiError(err, "Could not delete activity."));
    } finally {
      setBusyAction("");
    }
  };

  const handleSyncRoadmap = async () => {
    setBusyAction("sync");
    setError("");
    try {
      const { data } = await accountabilityApi.syncFromRoadmap();
      flashToast(
        data.added_activities > 0
          ? `Imported ${data.added_activities} activity item(s) from your roadmap and goals.`
          : "All active roadmap and goal items are already scheduled."
      );
      await loadDashboard();
    } catch (err) {
      setError(extractApiError(err, "Failed to sync from roadmap and goals."));
    } finally {
      setBusyAction("");
    }
  };

  const handleSaveScheduleSettings = async (e) => {
    e.preventDefault();
    setBusyAction("save-schedule");
    setError("");
    try {
      await accountabilityApi.saveSchedule({
        weekly_study_hours_target: Number(scheduleSettings.weekly_study_hours_target) || 10,
        timezone: scheduleSettings.timezone,
        available_days: scheduleSettings.available_days,
      });
      flashToast("Weekly target & timezone updated.");
      await loadDashboard();
    } catch (err) {
      setError(extractApiError(err, "Could not update weekly schedule settings."));
    } finally {
      setBusyAction("");
    }
  };

  const handleRunReminders = async () => {
    setBusyAction("reminders");
    setError("");
    try {
      const { data } = await accountabilityApi.runReminders();
      flashToast(
        `Smart alerts checked: ${data.notifications_created} notification(s), ${data.emails_attempted} email dispatch(es).`
      );
      await loadDashboard();
    } catch (err) {
      setError(extractApiError(err, "Failed to evaluate reminders."));
    } finally {
      setBusyAction("");
    }
  };

  const handleMarkNotificationRead = async (id) => {
    setBusyAction(`notif-${id}`);
    try {
      await accountabilityApi.markNotificationRead(id);
      await loadDashboard();
    } catch (err) {
      setError(extractApiError(err, "Failed to update notification."));
    } finally {
      setBusyAction("");
    }
  };

  const handleMarkAllRead = async () => {
    setBusyAction("read-all");
    try {
      await accountabilityApi.markAllNotificationsRead();
      flashToast("All notifications marked as read.");
      await loadDashboard();
    } catch (err) {
      setError(extractApiError(err, "Failed to mark all notifications read."));
    } finally {
      setBusyAction("");
    }
  };

  const handleSavePreferences = async (e) => {
    e.preventDefault();
    if (!prefForm) return;
    setBusyAction("prefs");
    setError("");
    try {
      await accountabilityApi.updatePreferences({
        ...prefForm,
        deadline_reminder_hours: Number(prefForm.deadline_reminder_hours) || 24,
        quiet_hours_start: prefForm.quiet_hours_start || null,
        quiet_hours_end: prefForm.quiet_hours_end || null,
      });
      flashToast("Notification preferences saved.");
      await loadDashboard();
    } catch (err) {
      setError(extractApiError(err, "Could not save notification preferences."));
    } finally {
      setBusyAction("");
    }
  };

  const handleGenerateRecovery = async () => {
    setBusyAction("generate-recovery");
    setError("");
    try {
      await accountabilityApi.generateRecovery({
        available_hours: Number(recoveryInput.available_hours) || 6,
        preferred_days: recoveryInput.preferred_days,
        student_note: recoveryInput.student_note.trim() || null,
      });
      flashToast("LangGraph generated a proposed recovery schedule awaiting your approval.");
      await loadDashboard();
    } catch (err) {
      setError(extractApiError(err, "Could not generate AI recovery plan."));
    } finally {
      setBusyAction("");
    }
  };

  const handleRespondRecovery = async (action) => {
    const plan = dashboard?.active_recovery_plan;
    if (!plan) return;
    setBusyAction(`recovery-${action}`);
    setError("");
    try {
      const payload = { action };
      if (action === "edit") {
        payload.edited_slots = (plan.proposed_slots || []).map((slot) => ({
          activity_id: slot.activity_id,
          scheduled_date: editedSlots[slot.activity_id]?.scheduled_date || slot.scheduled_date,
          scheduled_start_time:
            editedSlots[slot.activity_id]?.scheduled_start_time ||
            slot.scheduled_start_time ||
            "18:00",
        }));
      }
      await accountabilityApi.respondRecovery(plan.id, payload);
      flashToast(
        action === "reject"
          ? "Recovery proposal rejected. Your existing schedule remains unchanged."
          : "Recovery schedule approved and applied to your weekly plan."
      );
      await loadDashboard();
    } catch (err) {
      setError(extractApiError(err, "Could not respond to recovery plan."));
    } finally {
      setBusyAction("");
    }
  };

  const toggleDay = (list, day, setter) => {
    const exists = list.includes(day);
    if (exists && list.length === 1) return;
    setter(exists ? list.filter((d) => d !== day) : [...list, day]);
  };

  if (loading && !dashboard) {
    return (
      <div className="p-8 text-center text-slate-300">
        Loading AI Learning Accountability Center...
      </div>
    );
  }

  const recoveryPlan = dashboard?.active_recovery_plan;

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col lg:flex-row lg:items-center lg:justify-between gap-4">
        <div>
          <div className="flex items-center gap-2 text-cyan-300 text-xs font-semibold uppercase tracking-wider">
            <ShieldCheck className="w-4 h-4" />
            Weekly Schedule Monitoring, Smart Alerts & LangGraph Recovery
          </div>
          <h1 className="text-2xl font-bold text-white mt-1">
            AI Learning Accountability Center
          </h1>
          <p className="text-sm text-slate-400 mt-1">
            Verified weekly progress tracking without penalties. Reschedule flexibly or approve an
            AI-tailored recovery plan whenever weeks get busy.
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-2.5">
          <button
            type="button"
            onClick={handleSyncRoadmap}
            disabled={busyAction === "sync"}
            className="btn-secondary"
          >
            <RefreshCw className={`w-4 h-4 ${busyAction === "sync" ? "animate-spin" : ""}`} />
            Sync Roadmap & Goals
          </button>
          <button
            type="button"
            onClick={handleRunReminders}
            disabled={busyAction === "reminders"}
            className="btn-primary"
          >
            <Bell className="w-4 h-4" />
            {busyAction === "reminders" ? "Checking Alerts..." : "Evaluate Smart Alerts"}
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

      {/* KPI Metrics Row */}
      <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-5 gap-4">
        <MetricCard
          title="Weekly Completion"
          value={`${dashboard?.weekly_completion_percent ?? 0}%`}
          subtitle={`${dashboard?.completed_count ?? 0} of ${dashboard?.planned_count ?? 0} planned`}
          icon={CheckCircle2}
          accent="emerald"
        />
        <MetricCard
          title="Completed"
          value={dashboard?.completed_count ?? 0}
          subtitle={`${dashboard?.completed_minutes ?? 0} / ${dashboard?.total_planned_minutes ?? 0} mins`}
          icon={ShieldCheck}
          accent="cyan"
        />
        <MetricCard
          title="Incomplete"
          value={dashboard?.incomplete_count ?? 0}
          subtitle="Remaining planned tasks"
          icon={Clock}
          accent="blue"
        />
        <MetricCard
          title="Overdue"
          value={dashboard?.overdue_count ?? 0}
          subtitle="Zero penalties — reschedule anytime"
          icon={AlertTriangle}
          accent="amber"
        />
        <MetricCard
          title="Upcoming Deadlines"
          value={dashboard?.upcoming_deadline_count ?? 0}
          subtitle={`Within ${prefForm?.deadline_reminder_hours ?? 24}h window`}
          icon={CalendarClock}
          accent="purple"
        />
      </div>

      {/* Main Grid: Weekly Schedule + AI Recovery Planner */}
      <div className="grid grid-cols-1 xl:grid-cols-12 gap-5">
        {/* Left 7 cols: Weekly Schedule Monitoring & Activity Management */}
        <div className="xl:col-span-7 space-y-5">
          <GlassCard theme="blue">
            <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3 mb-4">
              <div>
                <h2 className="text-base font-semibold text-white flex items-center gap-2">
                  <CalendarClock className="w-4 h-4 text-cyan-400" />
                  {dashboard?.schedule?.title || "Weekly Learning Schedule"}
                </h2>
                <p className="text-xs text-slate-400 mt-0.5">
                  Week: {dashboard?.schedule?.week_start_date} to {dashboard?.schedule?.week_end_date}{" "}
                  • Timezone: {dashboard?.schedule?.timezone}
                </p>
              </div>
              <StatusBadge
                label={`${dashboard?.schedule?.weekly_study_hours_target ?? 10}h / week target`}
                variant="info"
              />
            </div>

            {/* Weekly Target & Timezone Quick Form */}
            <form
              onSubmit={handleSaveScheduleSettings}
              className="p-3.5 rounded-xl bg-navy-900/60 border border-slate-800/90 mb-5 space-y-3"
            >
              <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
                <div>
                  <label className="block text-xs text-slate-400 mb-1">Weekly Hours Target</label>
                  <input
                    type="number"
                    min="1"
                    max="80"
                    step="0.5"
                    className="input-field"
                    value={scheduleSettings.weekly_study_hours_target}
                    onChange={(e) =>
                      setScheduleSettings((p) => ({
                        ...p,
                        weekly_study_hours_target: e.target.value,
                      }))
                    }
                  />
                </div>
                <div>
                  <label className="block text-xs text-slate-400 mb-1">Schedule Timezone</label>
                  <select
                    className="input-field"
                    value={scheduleSettings.timezone}
                    onChange={(e) =>
                      setScheduleSettings((p) => ({ ...p, timezone: e.target.value }))
                    }
                  >
                    {COMMON_TIMEZONES.map((tz) => (
                      <option key={tz} value={tz}>
                        {tz}
                      </option>
                    ))}
                  </select>
                </div>
                <div className="flex items-end">
                  <button
                    type="submit"
                    disabled={busyAction === "save-schedule"}
                    className="btn-secondary w-full"
                  >
                    Save Schedule Target
                  </button>
                </div>
              </div>
              <div className="flex flex-wrap items-center gap-1.5">
                <span className="text-xs text-slate-400 mr-1">Study Days:</span>
                {DAYS_OF_WEEK.map((day) => {
                  const active = scheduleSettings.available_days.includes(day);
                  return (
                    <button
                      key={day}
                      type="button"
                      onClick={() =>
                        toggleDay(scheduleSettings.available_days, day, (next) =>
                          setScheduleSettings((p) => ({ ...p, available_days: next }))
                        )
                      }
                      className={`px-2.5 py-1 rounded-lg text-xs border transition ${
                        active
                          ? "bg-cyan-500/20 text-cyan-200 border-cyan-400/50"
                          : "bg-navy-900/70 text-slate-400 border-slate-700"
                      }`}
                    >
                      {day}
                    </button>
                  );
                })}
              </div>
            </form>

            {/* Add Activity Form */}
            <form
              onSubmit={handleAddActivity}
              className="p-3.5 rounded-xl bg-navy-900/50 border border-slate-800 mb-5 space-y-3"
            >
              <p className="text-xs font-semibold uppercase tracking-wider text-slate-300">
                Schedule New Learning Activity
              </p>
              <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-2.5">
                <input
                  type="text"
                  required
                  placeholder="Activity title (e.g., LangGraph Agents Lab)"
                  className="input-field sm:col-span-2"
                  value={newActivity.title}
                  onChange={(e) => setNewActivity((p) => ({ ...p, title: e.target.value }))}
                />
                <input
                  type="text"
                  placeholder="Skill tag (optional)"
                  className="input-field"
                  value={newActivity.skill_name}
                  onChange={(e) => setNewActivity((p) => ({ ...p, skill_name: e.target.value }))}
                />
                <select
                  aria-label="Priority"
                  className="input-field"
                  value={newActivity.priority}
                  onChange={(e) => setNewActivity((p) => ({ ...p, priority: e.target.value }))}
                >
                  <option value="high">High Priority</option>
                  <option value="medium">Medium Priority</option>
                  <option value="low">Low Priority</option>
                </select>
                <input
                  type="date"
                  aria-label="Scheduled Date"
                  className="input-field"
                  value={newActivity.scheduled_date}
                  onChange={(e) =>
                    setNewActivity((p) => ({ ...p, scheduled_date: e.target.value }))
                  }
                />
                <input
                  type="time"
                  aria-label="Scheduled Start Time"
                  className="input-field"
                  value={newActivity.scheduled_start_time}
                  onChange={(e) =>
                    setNewActivity((p) => ({ ...p, scheduled_start_time: e.target.value }))
                  }
                />
                <input
                  type="number"
                  min="10"
                  max="480"
                  step="5"
                  aria-label="Estimated Minutes"
                  placeholder="Mins"
                  className="input-field"
                  value={newActivity.estimated_minutes}
                  onChange={(e) =>
                    setNewActivity((p) => ({ ...p, estimated_minutes: e.target.value }))
                  }
                />
                <button
                  type="submit"
                  disabled={busyAction === "add-activity"}
                  className="btn-primary"
                >
                  <Plus className="w-4 h-4" />
                  Add Activity
                </button>
              </div>
            </form>

            {/* Activity Filter Tabs */}
            <div className="flex flex-wrap gap-2 mb-4">
              {[
                { key: "all", label: `All (${dashboard?.all_activities?.length ?? 0})` },
                { key: "overdue", label: `Overdue (${dashboard?.overdue_count ?? 0})` },
                { key: "incomplete", label: `Incomplete (${dashboard?.incomplete_count ?? 0})` },
                { key: "upcoming", label: `Upcoming (${dashboard?.upcoming_deadline_count ?? 0})` },
                { key: "completed", label: `Completed (${dashboard?.completed_count ?? 0})` },
              ].map((tab) => (
                <button
                  key={tab.key}
                  type="button"
                  onClick={() => setActivityTab(tab.key)}
                  className={`px-3 py-1.5 rounded-xl text-xs font-medium border transition ${
                    activityTab === tab.key
                      ? "bg-cyan-500/20 text-cyan-200 border-cyan-400/50"
                      : "bg-navy-900/70 text-slate-400 border-slate-800 hover:text-slate-200"
                  }`}
                >
                  {tab.label}
                </button>
              ))}
            </div>

            {/* Activities List */}
            <div className="space-y-3">
              {displayedActivities.length === 0 ? (
                <div className="py-8 text-center text-sm text-slate-400 rounded-xl bg-navy-900/40 border border-slate-800">
                  No activities in this category yet. Add an activity above or sync from your
                  learning roadmap.
                </div>
              ) : (
                displayedActivities.map((act) => {
                  const statusVariant =
                    act.status === "completed"
                      ? "success"
                      : act.is_overdue
                      ? "danger"
                      : act.is_upcoming_deadline
                      ? "warning"
                      : "info";
                  const statusText =
                    act.status === "completed"
                      ? "Completed (Verified)"
                      : act.is_overdue
                      ? "Overdue"
                      : act.is_upcoming_deadline
                      ? "Upcoming Deadline"
                      : "Planned";

                  return (
                    <div
                      key={act.id}
                      className="p-3.5 rounded-xl bg-navy-900/70 border border-slate-800/90 space-y-2.5"
                    >
                      <div className="flex flex-col sm:flex-row sm:items-start sm:justify-between gap-2">
                        <div>
                          <div className="flex flex-wrap items-center gap-2">
                            <span className="text-sm font-semibold text-white">{act.title}</span>
                            <StatusBadge label={statusText} variant={statusVariant} />
                            <StatusBadge
                              label={act.priority.toUpperCase()}
                              variant={act.priority === "high" ? "purple" : "neutral"}
                            />
                          </div>
                          <p className="text-xs text-slate-400 mt-1">
                            {act.skill_name ? `${act.skill_name} • ` : ""}
                            {act.scheduled_date} at {act.scheduled_start_time} • {act.estimated_minutes} min
                            {act.rescheduled_count > 0
                              ? ` • Rescheduled ${act.rescheduled_count}x`
                              : ""}
                          </p>
                          <p className="text-[11px] text-slate-500 mt-0.5">
                            Due: {new Date(act.due_at).toLocaleString()}
                          </p>
                        </div>

                        <div className="flex items-center gap-2 shrink-0">
                          {act.status !== "completed" && (
                            <>
                              <button
                                type="button"
                                onClick={() => handleCompleteActivity(act)}
                                disabled={busyAction === `complete-${act.id}`}
                                className="px-2.5 py-1.5 rounded-lg text-xs font-medium bg-emerald-500/20 text-emerald-300 border border-emerald-500/40 hover:bg-emerald-500/30"
                              >
                                Complete
                              </button>
                              <button
                                type="button"
                                onClick={() => startReschedule(act)}
                                className="px-2.5 py-1.5 rounded-lg text-xs font-medium bg-slate-800 text-slate-200 border border-slate-700 hover:border-cyan-400/50"
                              >
                                Reschedule
                              </button>
                            </>
                          )}
                          <button
                            type="button"
                            aria-label={`Delete ${act.title}`}
                            onClick={() => handleDeleteActivity(act.id)}
                            disabled={busyAction === `delete-${act.id}`}
                            className="p-1.5 rounded-lg text-slate-400 hover:text-rose-300 hover:bg-rose-500/10"
                          >
                            <Trash2 className="w-4 h-4" />
                          </button>
                        </div>
                      </div>

                      {rescheduleTarget === act.id && (
                        <div className="p-3 rounded-xl bg-navy-950/70 border border-cyan-500/30 grid grid-cols-1 sm:grid-cols-4 gap-2">
                          <input
                            type="date"
                            className="input-field"
                            value={rescheduleForm.scheduled_date}
                            onChange={(e) =>
                              setRescheduleForm((p) => ({ ...p, scheduled_date: e.target.value }))
                            }
                          />
                          <input
                            type="time"
                            className="input-field"
                            value={rescheduleForm.scheduled_start_time}
                            onChange={(e) =>
                              setRescheduleForm((p) => ({
                                ...p,
                                scheduled_start_time: e.target.value,
                              }))
                            }
                          />
                          <input
                            type="text"
                            placeholder="Reason (optional)"
                            className="input-field"
                            value={rescheduleForm.reason}
                            onChange={(e) =>
                              setRescheduleForm((p) => ({ ...p, reason: e.target.value }))
                            }
                          />
                          <div className="flex gap-2">
                            <button
                              type="button"
                              onClick={() => handleRescheduleSubmit(act.id)}
                              disabled={busyAction === `reschedule-${act.id}`}
                              className="btn-primary py-1.5 px-3 text-xs flex-1"
                            >
                              Save
                            </button>
                            <button
                              type="button"
                              onClick={() => setRescheduleTarget(null)}
                              className="btn-secondary py-1.5 px-2.5 text-xs"
                            >
                              Cancel
                            </button>
                          </div>
                        </div>
                      )}
                    </div>
                  );
                })
              )}
            </div>
          </GlassCard>

          {/* Schedule Change History */}
          <GlassCard>
            <h3 className="text-sm font-semibold text-white flex items-center gap-2 mb-3">
              <History className="w-4 h-4 text-cyan-400" />
              Schedule Change History
            </h3>
            <div className="space-y-2 max-h-56 overflow-y-auto pr-1">
              {(dashboard?.schedule?.schedule_history || []).length === 0 ? (
                <p className="text-xs text-slate-400">No schedule modifications recorded yet.</p>
              ) : (
                [...(dashboard?.schedule?.schedule_history || [])].reverse().map((entry, idx) => (
                  <div
                    key={`${entry.timestamp}-${idx}`}
                    className="p-2.5 rounded-xl bg-navy-900/60 border border-slate-800/80 text-xs flex items-start justify-between gap-3"
                  >
                    <div>
                      <span className="text-cyan-300 font-medium uppercase mr-2">
                        {String(entry.action || "change").replace(/_/g, " ")}
                      </span>
                      <span className="text-slate-200">{entry.summary}</span>
                    </div>
                    <span className="text-[11px] text-slate-500 shrink-0">
                      {entry.timestamp ? new Date(entry.timestamp).toLocaleString() : ""}
                    </span>
                  </div>
                ))
              )}
            </div>
          </GlassCard>
        </div>

        {/* Right 5 cols: LangGraph AI Recovery Planner */}
        <div className="xl:col-span-5 space-y-5">
          <GlassCard theme="purple">
            <div className="flex items-center justify-between gap-2 mb-2">
              <h2 className="text-base font-semibold text-white flex items-center gap-2">
                <Sparkles className="w-4 h-4 text-purple-300" />
                LangGraph AI Recovery Planner
              </h2>
              <StatusBadge label="Approval Required" variant="purple" />
            </div>
            <p className="text-xs text-slate-300 mb-4">
              Analyzes unfinished & overdue tasks, prioritizes by deadline and skill urgency, and
              proposes a realistic catch-up plan. Your schedule only changes when you{" "}
              <strong>Accept</strong> or <strong>Edit & Apply</strong>.
            </p>

            {/* Planner Inputs */}
            <div className="p-3.5 rounded-xl bg-navy-900/60 border border-purple-400/25 space-y-3 mb-4">
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                <div>
                  <label className="block text-xs text-slate-400 mb-1">
                    Available Study Hours
                  </label>
                  <input
                    type="number"
                    min="0.5"
                    max="80"
                    step="0.5"
                    aria-label="Available Study Hours"
                    className="input-field"
                    value={recoveryInput.available_hours}
                    onChange={(e) =>
                      setRecoveryInput((p) => ({ ...p, available_hours: e.target.value }))
                    }
                  />
                </div>
                <div>
                  <label className="block text-xs text-slate-400 mb-1">
                    Recovery Note (optional)
                  </label>
                  <input
                    type="text"
                    placeholder="e.g., Busy Friday evening"
                    className="input-field"
                    value={recoveryInput.student_note}
                    onChange={(e) =>
                      setRecoveryInput((p) => ({ ...p, student_note: e.target.value }))
                    }
                  />
                </div>
              </div>

              <div className="flex flex-wrap items-center gap-1.5">
                <span className="text-xs text-slate-400 mr-1">Preferred Days:</span>
                {DAYS_OF_WEEK.map((day) => {
                  const active = recoveryInput.preferred_days.includes(day);
                  return (
                    <button
                      key={day}
                      type="button"
                      onClick={() =>
                        toggleDay(recoveryInput.preferred_days, day, (next) =>
                          setRecoveryInput((p) => ({ ...p, preferred_days: next }))
                        )
                      }
                      className={`px-2 py-1 rounded-lg text-xs border transition ${
                        active
                          ? "bg-purple-500/25 text-purple-200 border-purple-400/50"
                          : "bg-navy-900/70 text-slate-400 border-slate-700"
                      }`}
                    >
                      {day}
                    </button>
                  );
                })}
              </div>

              <button
                type="button"
                onClick={handleGenerateRecovery}
                disabled={busyAction === "generate-recovery"}
                className="btn-primary w-full"
              >
                <Sparkles className="w-4 h-4" />
                {busyAction === "generate-recovery"
                  ? "Generating LangGraph Recovery Schedule..."
                  : "Generate AI Recovery Schedule"}
              </button>
            </div>

            {/* Active Recovery Proposal */}
            {recoveryPlan ? (
              <div className="space-y-3">
                <div className="p-3.5 rounded-xl bg-navy-900/80 border border-purple-400/30 space-y-2">
                  <div className="flex items-center justify-between gap-2">
                    <span className="text-xs font-semibold text-purple-300 uppercase">
                      AI Recovery Proposal
                    </span>
                    <StatusBadge
                      label={recoveryPlan.status.replace("_", " ")}
                      variant={
                        recoveryPlan.status === "pending_approval"
                          ? "warning"
                          : recoveryPlan.status === "rejected"
                          ? "danger"
                          : "success"
                      }
                    />
                  </div>
                  <p className="text-xs text-slate-200 leading-relaxed">
                    {recoveryPlan.analysis_summary}
                  </p>
                  {recoveryPlan.coaching_note && (
                    <p className="text-xs text-cyan-300 italic">{recoveryPlan.coaching_note}</p>
                  )}
                  {(recoveryPlan.warnings || []).map((w, i) => (
                    <p
                      key={i}
                      className="text-xs text-amber-300 bg-amber-500/10 border border-amber-500/30 rounded-lg px-2.5 py-1.5"
                    >
                      {w}
                    </p>
                  ))}
                </div>

                {/* Proposed Slots (inline editable when pending) */}
                <div className="space-y-2.5 max-h-80 overflow-y-auto pr-1">
                  {(recoveryPlan.proposed_slots || []).map((slot, idx) => (
                    <div
                      key={slot.activity_id}
                      className="p-3 rounded-xl bg-navy-900/75 border border-slate-800 space-y-2"
                    >
                      <div className="flex items-start justify-between gap-2">
                        <div>
                          <p className="text-xs font-semibold text-white">
                            #{idx + 1} • {slot.title}
                          </p>
                          <p className="text-[11px] text-slate-400 mt-0.5">{slot.rationale}</p>
                        </div>
                        <StatusBadge label={`${slot.estimated_minutes}m`} variant="info" />
                      </div>

                      {recoveryPlan.status === "pending_approval" ? (
                        <div className="grid grid-cols-2 gap-2">
                          <input
                            type="date"
                            aria-label={`Recovery date for ${slot.title}`}
                            className="input-field py-1.5 text-xs"
                            value={
                              editedSlots[slot.activity_id]?.scheduled_date || slot.scheduled_date
                            }
                            onChange={(e) =>
                              setEditedSlots((prev) => ({
                                ...prev,
                                [slot.activity_id]: {
                                  ...prev[slot.activity_id],
                                  scheduled_date: e.target.value,
                                },
                              }))
                            }
                          />
                          <input
                            type="time"
                            aria-label={`Recovery time for ${slot.title}`}
                            className="input-field py-1.5 text-xs"
                            value={
                              editedSlots[slot.activity_id]?.scheduled_start_time ||
                              slot.scheduled_start_time ||
                              "18:00"
                            }
                            onChange={(e) =>
                              setEditedSlots((prev) => ({
                                ...prev,
                                [slot.activity_id]: {
                                  ...prev[slot.activity_id],
                                  scheduled_start_time: e.target.value,
                                },
                              }))
                            }
                          />
                        </div>
                      ) : (
                        <p className="text-xs text-slate-300">
                          Slot: {slot.scheduled_date} at {slot.scheduled_start_time}
                        </p>
                      )}
                    </div>
                  ))}
                </div>

                {recoveryPlan.status === "pending_approval" && (
                  <div className="grid grid-cols-1 sm:grid-cols-3 gap-2 pt-1">
                    <button
                      type="button"
                      onClick={() => handleRespondRecovery("accept")}
                      disabled={Boolean(busyAction)}
                      className="btn-primary text-xs py-2"
                    >
                      <CheckCircle2 className="w-3.5 h-3.5" />
                      Accept Plan
                    </button>
                    <button
                      type="button"
                      onClick={() => handleRespondRecovery("edit")}
                      disabled={Boolean(busyAction)}
                      className="btn-secondary text-xs py-2 border-cyan-400/40 text-cyan-200"
                    >
                      <Edit3 className="w-3.5 h-3.5" />
                      Save Edited
                    </button>
                    <button
                      type="button"
                      onClick={() => handleRespondRecovery("reject")}
                      disabled={Boolean(busyAction)}
                      className="btn-secondary text-xs py-2 border-rose-500/40 text-rose-300 hover:text-rose-200"
                    >
                      <XCircle className="w-3.5 h-3.5" />
                      Reject
                    </button>
                  </div>
                )}
              </div>
            ) : (
              <div className="p-5 rounded-xl bg-navy-900/50 border border-slate-800 text-center text-xs text-slate-400">
                No recovery schedule generated yet. Click{" "}
                <strong>Generate AI Recovery Schedule</strong> whenever you have incomplete or
                overdue tasks to reorganize.
              </div>
            )}
          </GlassCard>

          {/* Latest Weekly Progress Summary Report */}
          <GlassCard theme="emerald">
            <h3 className="text-sm font-semibold text-white flex items-center gap-2 mb-2">
              <FileBarChart2 className="w-4 h-4 text-emerald-400" />
              Weekly Completion Summary Report
            </h3>
            {dashboard?.latest_weekly_report ? (
              <div className="space-y-2">
                <div className="flex items-center justify-between text-xs text-slate-400">
                  <span>
                    {dashboard.latest_weekly_report.week_start_date} –{" "}
                    {dashboard.latest_weekly_report.week_end_date}
                  </span>
                  <StatusBadge
                    label={`${dashboard.latest_weekly_report.completion_percent}% verified`}
                    variant="success"
                  />
                </div>
                <p className="text-xs text-slate-200 leading-relaxed">
                  {dashboard.latest_weekly_report.summary_text}
                </p>
              </div>
            ) : (
              <p className="text-xs text-slate-400">
                Weekly summary reports are generated automatically as you schedule activities and run
                smart alert checks.
              </p>
            )}
          </GlassCard>
        </div>
      </div>

      {/* Bottom Row: Notification History + Notification Preferences */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-5">
        <GlassCard theme="amber" className="lg:col-span-7">
          <div className="flex items-center justify-between gap-3 mb-4">
            <h3 className="text-base font-semibold text-white flex items-center gap-2">
              <Bell className="w-4 h-4 text-amber-300" />
              Notification History
              {(dashboard?.unread_notification_count ?? 0) > 0 && (
                <StatusBadge
                  label={`${dashboard.unread_notification_count} unread`}
                  variant="warning"
                />
              )}
            </h3>
            {(dashboard?.unread_notification_count ?? 0) > 0 && (
              <button
                type="button"
                onClick={handleMarkAllRead}
                disabled={busyAction === "read-all"}
                className="text-xs text-cyan-300 hover:underline"
              >
                Mark all read
              </button>
            )}
          </div>

          <div className="space-y-2.5 max-h-80 overflow-y-auto pr-1">
            {(dashboard?.notifications || []).length === 0 ? (
              <div className="py-8 text-center text-xs text-slate-400 flex flex-col items-center gap-2">
                <BellOff className="w-6 h-6 text-slate-500" />
                No notifications yet. Smart reminders respect your preferences and deduplicate
                alerts automatically.
              </div>
            ) : (
              dashboard.notifications.map((notif) => (
                <div
                  key={notif.id}
                  className={`p-3 rounded-xl border transition ${
                    notif.is_read
                      ? "bg-navy-900/50 border-slate-800/80"
                      : "bg-amber-500/10 border-amber-400/35"
                  }`}
                >
                  <div className="flex items-start justify-between gap-3">
                    <div>
                      <div className="flex flex-wrap items-center gap-2">
                        <p className="text-xs font-semibold text-white">{notif.title}</p>
                        <StatusBadge
                          label={notif.notification_type.replace(/_/g, " ")}
                          variant="info"
                        />
                        {notif.email_status && notif.email_status !== "not_requested" && (
                          <StatusBadge
                            label={`Email: ${notif.email_status.replace(/_/g, " ")}`}
                            variant="neutral"
                          />
                        )}
                      </div>
                      <p className="text-xs text-slate-300 mt-1">{notif.message}</p>
                      <p className="text-[11px] text-slate-500 mt-1">
                        {new Date(notif.created_at).toLocaleString()}
                      </p>
                    </div>
                    {!notif.is_read && (
                      <button
                        type="button"
                        onClick={() => handleMarkNotificationRead(notif.id)}
                        disabled={busyAction === `notif-${notif.id}`}
                        className="text-xs text-cyan-300 hover:underline shrink-0"
                      >
                        Mark read
                      </button>
                    )}
                  </div>
                </div>
              ))
            )}
          </div>
        </GlassCard>

        {/* Notification Preferences */}
        <GlassCard theme="cyan" className="lg:col-span-5">
          <h3 className="text-base font-semibold text-white flex items-center gap-2 mb-4">
            <Mail className="w-4 h-4 text-cyan-300" />
            Smart Notification Preferences
          </h3>
          {prefForm && (
            <form onSubmit={handleSavePreferences} className="space-y-3">
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-2.5 text-xs">
                {[
                  { key: "in_app_enabled", label: "In-App Alerts" },
                  { key: "email_enabled", label: "Email Notifications" },
                  { key: "daily_reminder_enabled", label: "Daily Study Reminders" },
                  { key: "weekly_summary_enabled", label: "Weekly Summary Reports" },
                ].map((item) => (
                  <label
                    key={item.key}
                    className="flex items-center justify-between gap-2 p-2.5 rounded-xl bg-navy-900/60 border border-slate-800 cursor-pointer"
                  >
                    <span className="text-slate-200">{item.label}</span>
                    <input
                      type="checkbox"
                      checked={Boolean(prefForm[item.key])}
                      onChange={(e) =>
                        setPrefForm((p) => ({ ...p, [item.key]: e.target.checked }))
                      }
                      className="rounded border-slate-600 text-cyan-400 focus:ring-cyan-400"
                    />
                  </label>
                ))}
              </div>

              <div className="grid grid-cols-1 sm:grid-cols-3 gap-2.5">
                <div>
                  <label className="block text-xs text-slate-400 mb-1">Daily Alert Time</label>
                  <input
                    type="time"
                    className="input-field"
                    value={prefForm.daily_reminder_time}
                    onChange={(e) =>
                      setPrefForm((p) => ({ ...p, daily_reminder_time: e.target.value }))
                    }
                  />
                </div>
                <div>
                  <label className="block text-xs text-slate-400 mb-1">
                    Deadline Lead (hrs)
                  </label>
                  <input
                    type="number"
                    min="1"
                    max="168"
                    className="input-field"
                    value={prefForm.deadline_reminder_hours}
                    onChange={(e) =>
                      setPrefForm((p) => ({ ...p, deadline_reminder_hours: e.target.value }))
                    }
                  />
                </div>
                <div>
                  <label className="block text-xs text-slate-400 mb-1">Timezone</label>
                  <select
                    className="input-field"
                    value={prefForm.timezone}
                    onChange={(e) => setPrefForm((p) => ({ ...p, timezone: e.target.value }))}
                  >
                    {COMMON_TIMEZONES.map((tz) => (
                      <option key={tz} value={tz}>
                        {tz}
                      </option>
                    ))}
                  </select>
                </div>
              </div>

              <div className="grid grid-cols-2 gap-2.5">
                <div>
                  <label className="block text-xs text-slate-400 mb-1">
                    Quiet Hours Start (optional)
                  </label>
                  <input
                    type="time"
                    className="input-field"
                    value={prefForm.quiet_hours_start}
                    onChange={(e) =>
                      setPrefForm((p) => ({ ...p, quiet_hours_start: e.target.value }))
                    }
                  />
                </div>
                <div>
                  <label className="block text-xs text-slate-400 mb-1">
                    Quiet Hours End (optional)
                  </label>
                  <input
                    type="time"
                    className="input-field"
                    value={prefForm.quiet_hours_end}
                    onChange={(e) =>
                      setPrefForm((p) => ({ ...p, quiet_hours_end: e.target.value }))
                    }
                  />
                </div>
              </div>

              <button
                type="submit"
                disabled={busyAction === "prefs"}
                className="btn-primary w-full"
              >
                Save Notification Preferences
              </button>
            </form>
          )}
        </GlassCard>
      </div>
    </div>
  );
}
