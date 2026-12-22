import { useEffect, useState } from "react";
import { AlertTriangle, CheckCircle2, Lock, Plus, ShieldCheck, Trash2, Unlock } from "lucide-react";
import { adminApi } from "../../api/endpoints";
import { GlassCard, StatusBadge } from "../../components/common/UIPrimitives";
import { extractApiError } from "../../utils/errorHelpers";

export function StudentManagement() {
  const [students, setStudents] = useState([]);
  const [registry, setRegistry] = useState([]);
  const [editingUserId, setEditingUserId] = useState(null);
  const [rollEdit, setRollEdit] = useState({
    expected_academic_no: "",
    lock: true,
    sync_to_profile: true,
  });
  const [regForm, setRegForm] = useState({
    roll_no: "",
    student_email: "",
    student_name: "",
  });
  const [error, setError] = useState("");
  const [toast, setToast] = useState("");

  const load = async () => {
    const [stuRes, regRes] = await Promise.all([
      adminApi.students(),
      adminApi.listRollRegistry().catch(() => ({ data: [] })),
    ]);
    setStudents(stuRes.data || []);
    setRegistry(regRes.data || []);
  };

  useEffect(() => {
    load();
  }, []);

  const toggleStatus = async (s) => {
    setError("");
    await adminApi.toggleStudentStatus(s.user_id, !s.is_active);
    await load();
  };

  const openRollEditor = (s) => {
    setError("");
    setEditingUserId(s.user_id);
    setRollEdit({
      expected_academic_no: s.expected_academic_no || s.academic_no || "",
      lock: s.academic_no_locked ?? true,
      sync_to_profile: true,
    });
  };

  const saveStudentRoll = async (e, userId) => {
    e.preventDefault();
    setError("");
    setToast("");
    try {
      await adminApi.setStudentAcademicNo(userId, {
        expected_academic_no: rollEdit.expected_academic_no.trim().toUpperCase() || null,
        lock: rollEdit.lock,
        sync_to_profile: rollEdit.sync_to_profile,
      });
      setEditingUserId(null);
      setToast("Student official Academic Roll Number updated.");
      await load();
    } catch (err) {
      setError(extractApiError(err, "Could not assign Academic Roll Number."));
    }
  };

  const handleAddRegistry = async (e) => {
    e.preventDefault();
    setError("");
    setToast("");
    try {
      await adminApi.addRollRegistry({
        roll_no: regForm.roll_no.trim().toUpperCase(),
        student_email: regForm.student_email.trim() || null,
        student_name: regForm.student_name.trim() || null,
      });
      setRegForm({ roll_no: "", student_email: "", student_name: "" });
      setToast("Added official Roll Number to registry.");
      await load();
    } catch (err) {
      setError(extractApiError(err, "Could not add Roll Number to registry."));
    }
  };

  const handleDeleteRegistry = async (entryId) => {
    setError("");
    await adminApi.deleteRollRegistry(entryId);
    setToast("Removed Roll Number from registry.");
    await load();
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div>
          <h2 className="text-xl font-bold text-white">Student Management &amp; Roll Verification</h2>
          <p className="text-sm text-slate-400">
            Review student progress, assign official Academic Roll Numbers, and detect mismatched roll entries.
          </p>
        </div>
        {toast && <StatusBadge label={toast} variant="success" />}
      </div>

      {error && (
        <div
          role="alert"
          className="p-3 rounded-xl bg-rose-500/15 border border-rose-500/40 text-rose-200 text-xs flex items-center gap-2"
        >
          <AlertTriangle className="w-4 h-4 text-rose-400 shrink-0" />
          <span>{error}</span>
        </div>
      )}

      <GlassCard>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-sm">
            <thead className="text-xs text-slate-400 border-b border-slate-800">
              <tr>
                <th className="py-2">Student</th>
                <th>Academic / Roll No</th>
                <th>Major</th>
                <th>CGPA</th>
                <th>Avg Skill</th>
                <th>Type</th>
                <th>Status</th>
                <th className="text-right">Action</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800/60">
              {students.map((s) => (
                <tr key={s.id} className="text-slate-200 align-top">
                  <td className="py-3">
                    <p className="font-medium text-white">{s.full_name}</p>
                    <p className="text-xs text-slate-400">{s.email}</p>
                  </td>
                  <td className="py-3">
                    {editingUserId === s.user_id ? (
                      <form onSubmit={(e) => saveStudentRoll(e, s.user_id)} className="space-y-2 min-w-[230px]">
                        <input
                          className="input-field text-xs py-1 uppercase"
                          value={rollEdit.expected_academic_no}
                          onChange={(e) =>
                            setRollEdit({
                              ...rollEdit,
                              expected_academic_no: e.target.value.toUpperCase(),
                            })
                          }
                          placeholder="e.g., 22281A0501"
                        />
                        <div className="flex flex-wrap gap-3 text-[11px] text-slate-300">
                          <label className="inline-flex items-center gap-1 cursor-pointer">
                            <input
                              type="checkbox"
                              checked={rollEdit.lock}
                              onChange={(e) => setRollEdit({ ...rollEdit, lock: e.target.checked })}
                            />
                            <span>Lock Roll No</span>
                          </label>
                          <label className="inline-flex items-center gap-1 cursor-pointer">
                            <input
                              type="checkbox"
                              checked={rollEdit.sync_to_profile}
                              onChange={(e) =>
                                setRollEdit({ ...rollEdit, sync_to_profile: e.target.checked })
                              }
                            />
                            <span>Apply to profile</span>
                          </label>
                        </div>
                        <div className="flex items-center gap-1.5">
                          <button type="submit" className="btn-primary text-[11px] py-1 px-2.5">
                            Save
                          </button>
                          <button
                            type="button"
                            onClick={async () => {
                              setError("");
                              setToast("");
                              try {
                                await adminApi.setStudentAcademicNo(s.user_id, {
                                  expected_academic_no: null,
                                  lock: false,
                                  sync_to_profile: true,
                                });
                                setEditingUserId(null);
                                setToast("Student Academic Roll Number reset & unlocked.");
                                await load();
                              } catch (err) {
                                setError(extractApiError(err, "Could not reset Roll Number."));
                              }
                            }}
                            className="px-2 py-1 rounded-lg text-[11px] bg-rose-500/15 border border-rose-500/30 text-rose-200 hover:bg-rose-500/25"
                          >
                            Reset
                          </button>
                          <button
                            type="button"
                            onClick={() => setEditingUserId(null)}
                            className="btn-secondary text-[11px] py-1 px-2.5"
                          >
                            Cancel
                          </button>
                        </div>
                      </form>
                    ) : (
                      <div className="space-y-1">
                        <div className="flex items-center gap-1.5">
                          <span className="font-mono text-xs text-cyan-200">
                            {s.academic_no || s.expected_academic_no || "—"}
                          </span>
                          {s.academic_no_verified && (
                            <CheckCircle2
                              className="w-3.5 h-3.5 text-emerald-400"
                              title="Verified against official record"
                            />
                          )}
                          {s.academic_no_locked && (
                            <Lock
                              className="w-3 h-3 text-purple-300"
                              title="Locked by Admin"
                            />
                          )}
                        </div>
                        {s.expected_academic_no && s.academic_no && s.expected_academic_no !== s.academic_no && (
                          <p className="text-[11px] text-rose-300">
                            Expected: {s.expected_academic_no}
                          </p>
                        )}
                        <button
                          type="button"
                          onClick={() => openRollEditor(s)}
                          className="text-[11px] text-cyan-300 hover:underline inline-flex items-center gap-1"
                        >
                          {s.academic_no_locked ? (
                            <Unlock className="w-3 h-3" />
                          ) : (
                            <ShieldCheck className="w-3 h-3" />
                          )}
                          {s.expected_academic_no || s.academic_no ? "Edit / Lock Roll" : "Assign Roll No"}
                        </button>
                      </div>
                    )}
                  </td>
                  <td className="py-3 text-xs">{s.major || "—"}</td>
                  <td className="py-3">{s.cgpa ?? "—"}</td>
                  <td className="py-3 font-semibold">{s.avg_skill_score}%</td>
                  <td className="py-3">
                    <StatusBadge
                      label={s.is_demo ? "Demo" : "Live"}
                      variant={s.is_demo ? "warning" : "info"}
                    />
                  </td>
                  <td className="py-3">
                    <StatusBadge
                      label={s.is_active ? "Active" : "Disabled"}
                      variant={s.is_active ? "success" : "danger"}
                    />
                  </td>
                  <td className="py-3 text-right">
                    <button
                      onClick={() => toggleStatus(s)}
                      className="btn-secondary text-xs py-1 px-2.5"
                    >
                      {s.is_active ? "Deactivate" : "Activate"}
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </GlassCard>

      <GlassCard theme="blue">
        <div className="mb-4">
          <h3 className="text-base font-semibold text-white flex items-center gap-2">
            <ShieldCheck className="w-4 h-4 text-cyan-300" /> Official Academic Roll Number Registry
          </h3>
          <p className="text-xs text-slate-400 mt-0.5">
            Register approved college Roll Numbers (optionally bound to a student&apos;s email). Any student entering a wrong or unassigned Roll Number is automatically warned.
          </p>
        </div>

        <form onSubmit={handleAddRegistry} className="grid sm:grid-cols-4 gap-2.5 mb-4">
          <input
            required
            className="input-field text-xs uppercase"
            placeholder="Roll No (e.g. 22281A0501)"
            value={regForm.roll_no}
            onChange={(e) => setRegForm({ ...regForm, roll_no: e.target.value.toUpperCase() })}
          />
          <input
            type="email"
            className="input-field text-xs"
            placeholder="Student Email (optional)"
            value={regForm.student_email}
            onChange={(e) => setRegForm({ ...regForm, student_email: e.target.value })}
          />
          <input
            className="input-field text-xs"
            placeholder="Student Name (optional)"
            value={regForm.student_name}
            onChange={(e) => setRegForm({ ...regForm, student_name: e.target.value })}
          />
          <button type="submit" className="btn-primary text-xs justify-center">
            <Plus className="w-3.5 h-3.5" /> Add Official Roll No
          </button>
        </form>

        {registry.length === 0 ? (
          <p className="text-xs text-slate-400">No roll registry entries added yet.</p>
        ) : (
          <div className="grid sm:grid-cols-2 lg:grid-cols-3 gap-2.5">
            {registry.map((entry) => (
              <div
                key={entry.id}
                className="p-2.5 rounded-xl bg-navy-900/75 border border-slate-800 flex items-center justify-between gap-2"
              >
                <div className="min-w-0">
                  <p className="font-mono text-xs font-semibold text-cyan-200 truncate">
                    {entry.roll_no}
                  </p>
                  <p className="text-[11px] text-slate-400 truncate">
                    {entry.student_email || entry.student_name || "General Approved Roll"}
                  </p>
                </div>
                <button
                  type="button"
                  onClick={() => handleDeleteRegistry(entry.id)}
                  className="p-1.5 rounded-lg text-rose-300 hover:bg-rose-500/15"
                  aria-label={`Remove ${entry.roll_no}`}
                >
                  <Trash2 className="w-3.5 h-3.5" />
                </button>
              </div>
            ))}
          </div>
        )}
      </GlassCard>
    </div>
  );
}
