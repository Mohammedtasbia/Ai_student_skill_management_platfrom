import { useEffect, useState } from "react";
import { Edit2, Plus, Trash2, X } from "lucide-react";
import { adminApi, skillsApi } from "../../api/endpoints";
import { GlassCard, StatusBadge } from "../../components/common/UIPrimitives";
import { extractApiError } from "../../utils/errorHelpers";

export function SkillManagement() {
  const [skills, setSkills] = useState([]);
  const [form, setForm] = useState({ name: "", category: "Programming", description: "" });
  const [editingId, setEditingId] = useState(null);
  const [error, setError] = useState("");

  const load = async () => {
    const res = await skillsApi.list();
    setSkills(res.data);
  };

  useEffect(() => {
    load();
  }, []);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError("");
    try {
      if (editingId) {
        await adminApi.updateSkill(editingId, form);
        setEditingId(null);
      } else {
        await adminApi.createSkill(form);
      }
      setForm({ name: "", category: "Programming", description: "" });
      await load();
    } catch (err) {
      setError(extractApiError(err, "Could not save skill."));
    }
  };

  const startEdit = (skill) => {
    setEditingId(skill.id);
    setForm({
      name: skill.name,
      category: skill.category,
      description: skill.description || "",
    });
  };

  const cancelEdit = () => {
    setEditingId(null);
    setForm({ name: "", category: "Programming", description: "" });
  };

  const handleDelete = async (id) => {
    await adminApi.deleteSkill(id);
    await load();
  };

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-xl font-bold text-white">Skill Taxonomy Management</h2>
        <p className="text-sm text-slate-400">Add or remove skills available across assessments and career benchmarks.</p>
      </div>

      <GlassCard>
        <div className="flex items-center justify-between mb-3">
          <h3 className="text-base font-semibold text-white">
            {editingId ? "Edit Skill" : "Add New Skill"}
          </h3>
          {editingId && (
            <button onClick={cancelEdit} className="btn-secondary text-xs py-1 px-2.5">
              <X className="w-3.5 h-3.5" /> Cancel Edit
            </button>
          )}
        </div>
        {error && <p className="text-xs text-rose-300 mb-2">{error}</p>}
        <form onSubmit={handleSubmit} className="grid sm:grid-cols-4 gap-3">
          <input
            required
            placeholder="Skill name (e.g., Kubernetes)"
            className="input-field"
            value={form.name}
            onChange={(e) => setForm({ ...form, name: e.target.value })}
          />
          <input
            required
            placeholder="Category (e.g., Backend & Cloud)"
            className="input-field"
            value={form.category}
            onChange={(e) => setForm({ ...form, category: e.target.value })}
          />
          <input
            placeholder="Short description"
            className="input-field"
            value={form.description}
            onChange={(e) => setForm({ ...form, description: e.target.value })}
          />
          <button type="submit" className="btn-primary">
            <Plus className="w-4 h-4" /> {editingId ? "Update Skill" : "Add Skill"}
          </button>
        </form>
      </GlassCard>

      <GlassCard>
        <div className="grid sm:grid-cols-2 lg:grid-cols-3 gap-3">
          {skills.map((s) => (
            <div key={s.id} className="p-3.5 rounded-xl bg-navy-900/75 border border-slate-800 flex items-start justify-between gap-2">
              <div>
                <StatusBadge label={s.category} variant="info" />
                <p className="font-semibold text-white mt-1.5">{s.name}</p>
                <p className="text-xs text-slate-400 mt-0.5">{s.description}</p>
              </div>
              <div className="flex items-center gap-1 shrink-0">
                <button onClick={() => startEdit(s)} className="text-cyan-300 hover:text-cyan-200 p-1" aria-label={`Edit ${s.name}`}>
                  <Edit2 className="w-4 h-4" />
                </button>
                <button onClick={() => handleDelete(s.id)} className="text-rose-400 hover:text-rose-300 p-1" aria-label={`Delete ${s.name}`}>
                  <Trash2 className="w-4 h-4" />
                </button>
              </div>
            </div>
          ))}
        </div>
      </GlassCard>
    </div>
  );
}
