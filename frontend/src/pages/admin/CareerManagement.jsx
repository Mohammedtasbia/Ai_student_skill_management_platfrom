import { useEffect, useState } from "react";
import { Edit2, Plus, Trash2, X } from "lucide-react";
import { adminApi, careerApi, skillsApi } from "../../api/endpoints";
import { GlassCard, StatusBadge } from "../../components/common/UIPrimitives";

export function CareerManagement() {
  const [careers, setCareers] = useState([]);
  const [skills, setSkills] = useState([]);
  const [editingId, setEditingId] = useState(null);
  const [form, setForm] = useState({
    title: "",
    domain: "",
    description: "",
    salary_range: "",
    growth_outlook: "",
    skill_id: "",
    required_score: 80,
  });

  const load = async () => {
    const [cRes, sRes] = await Promise.all([careerApi.list(), skillsApi.list()]);
    setCareers(cRes.data);
    setSkills(sRes.data);
    if (!form.skill_id && sRes.data.length) {
      setForm((f) => ({ ...f, skill_id: sRes.data[0].id }));
    }
  };

  useEffect(() => {
    load();
  }, []);

  const handleSubmit = async (e) => {
    e.preventDefault();
    const payload = {
      title: form.title,
      domain: form.domain,
      description: form.description,
      salary_range: form.salary_range || null,
      growth_outlook: form.growth_outlook || null,
      is_active: true,
      requirements: form.skill_id
        ? [{ skill_id: form.skill_id, required_score: Number(form.required_score), importance_weight: 1.5 }]
        : [],
    };
    if (editingId) {
      await adminApi.updateCareer(editingId, payload);
      setEditingId(null);
    } else {
      await adminApi.createCareer(payload);
    }
    setForm((f) => ({ ...f, title: "", domain: "", description: "", salary_range: "", growth_outlook: "" }));
    await load();
  };

  const startEdit = (career) => {
    setEditingId(career.id);
    setForm((f) => ({
      ...f,
      title: career.title,
      domain: career.domain,
      description: career.description,
      salary_range: career.salary_range || "",
      growth_outlook: career.growth_outlook || "",
      skill_id: career.requirements?.[0]?.skill_id || f.skill_id,
      required_score: career.requirements?.[0]?.required_score || 80,
    }));
  };

  const cancelEdit = () => {
    setEditingId(null);
    setForm((f) => ({ ...f, title: "", domain: "", description: "", salary_range: "", growth_outlook: "" }));
  };

  const handleDelete = async (id) => {
    await adminApi.deleteCareer(id);
    await load();
  };

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-xl font-bold text-white">Career Catalog Management</h2>
        <p className="text-sm text-slate-400">Configure career paths and required competency thresholds.</p>
      </div>

      <GlassCard>
        <div className="flex items-center justify-between mb-3">
          <h3 className="text-base font-semibold text-white">
            {editingId ? "Edit Career Profile" : "Add Career Profile"}
          </h3>
          {editingId && (
            <button onClick={cancelEdit} className="btn-secondary text-xs py-1 px-2.5">
              <X className="w-3.5 h-3.5" /> Cancel Edit
            </button>
          )}
        </div>
        <form onSubmit={handleSubmit} className="space-y-3">
          <div className="grid sm:grid-cols-3 gap-3">
            <input required placeholder="Career Title" className="input-field" value={form.title} onChange={(e) => setForm({ ...form, title: e.target.value })} />
            <input required placeholder="Domain (e.g., AI Engineering)" className="input-field" value={form.domain} onChange={(e) => setForm({ ...form, domain: e.target.value })} />
            <input placeholder="Salary Range" className="input-field" value={form.salary_range} onChange={(e) => setForm({ ...form, salary_range: e.target.value })} />
          </div>
          <div className="grid sm:grid-cols-3 gap-3">
            <input required placeholder="Description (min 10 chars)" className="input-field sm:col-span-2" value={form.description} onChange={(e) => setForm({ ...form, description: e.target.value })} />
            <div className="flex gap-2">
              <select className="input-field" value={form.skill_id} onChange={(e) => setForm({ ...form, skill_id: e.target.value })}>
                {skills.map((s) => (
                  <option key={s.id} value={s.id}>{s.name}</option>
                ))}
              </select>
              <input type="number" min="10" max="100" className="input-field w-24" value={form.required_score} onChange={(e) => setForm({ ...form, required_score: e.target.value })} />
            </div>
          </div>
          <button type="submit" className="btn-primary">
            <Plus className="w-4 h-4" /> {editingId ? "Update Career" : "Create Career"}
          </button>
        </form>
      </GlassCard>

      <div className="grid md:grid-cols-2 gap-4">
        {careers.map((c) => (
          <GlassCard key={c.id} className="space-y-2">
            <div className="flex justify-between items-start">
              <div>
                <StatusBadge label={c.domain} variant="info" />
                <h4 className="text-base font-bold text-white mt-1.5">{c.title}</h4>
              </div>
              <div className="flex items-center gap-1">
                <button onClick={() => startEdit(c)} className="text-cyan-300 hover:text-cyan-200 p-1" aria-label={`Edit ${c.title}`}>
                  <Edit2 className="w-4 h-4" />
                </button>
                <button onClick={() => handleDelete(c.id)} className="text-rose-400 hover:text-rose-300 p-1" aria-label={`Delete ${c.title}`}>
                  <Trash2 className="w-4 h-4" />
                </button>
              </div>
            </div>
            <p className="text-xs text-slate-300">{c.description}</p>
            <div className="flex flex-wrap gap-1.5 pt-2">
              {c.requirements.map((r) => (
                <StatusBadge key={r.skill_id} label={`${r.skill_name}: ${r.required_score}%`} variant="neutral" />
              ))}
            </div>
          </GlassCard>
        ))}
      </div>
    </div>
  );
}
