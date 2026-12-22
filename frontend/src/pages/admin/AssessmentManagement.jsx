import { useEffect, useState } from "react";
import { Plus, Trash2 } from "lucide-react";
import { adminApi, assessmentApi, skillsApi } from "../../api/endpoints";
import { GlassCard, StatusBadge } from "../../components/common/UIPrimitives";

export function AssessmentManagement() {
  const [assessments, setAssessments] = useState([]);
  const [skills, setSkills] = useState([]);
  const [form, setForm] = useState({
    skill_id: "",
    title: "",
    description: "",
    difficulty: "intermediate",
    duration_minutes: 15,
    question_text: "",
    opt1: "",
    opt2: "",
    opt3: "",
    opt4: "",
    correct_answer: "",
  });

  const load = async () => {
    const [aRes, sRes] = await Promise.all([assessmentApi.list(), skillsApi.list()]);
    setAssessments(aRes.data);
    setSkills(sRes.data);
    if (!form.skill_id && sRes.data.length) {
      setForm((f) => ({ ...f, skill_id: sRes.data[0].id }));
    }
  };

  useEffect(() => {
    load();
  }, []);

  const handleCreate = async (e) => {
    e.preventDefault();
    const options = [form.opt1, form.opt2, form.opt3, form.opt4].filter(Boolean);
    await adminApi.createAssessment({
      skill_id: form.skill_id,
      title: form.title,
      description: form.description,
      difficulty: form.difficulty,
      duration_minutes: Number(form.duration_minutes),
      passing_score: 60,
      is_published: true,
      questions: [
        {
          question_text: form.question_text,
          question_type: "mcq",
          options,
          correct_answer: form.correct_answer || options[0],
          weight: 1.0,
        },
      ],
    });
    setForm((f) => ({
      ...f,
      title: "",
      description: "",
      question_text: "",
      opt1: "",
      opt2: "",
      opt3: "",
      opt4: "",
      correct_answer: "",
    }));
    await load();
  };

  const handleDelete = async (id) => {
    await adminApi.deleteAssessment(id);
    await load();
  };

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-xl font-bold text-white">Assessment Management</h2>
        <p className="text-sm text-slate-400">Publish verified skill assessments and manage question banks.</p>
      </div>

      <GlassCard>
        <h3 className="text-base font-semibold text-white mb-3">Create Assessment</h3>
        <form onSubmit={handleCreate} className="space-y-3">
          <div className="grid sm:grid-cols-3 gap-3">
            <select
              className="input-field"
              value={form.skill_id}
              onChange={(e) => setForm({ ...form, skill_id: e.target.value })}
            >
              {skills.map((s) => (
                <option key={s.id} value={s.id}>{s.name}</option>
              ))}
            </select>
            <input
              required
              placeholder="Assessment Title"
              className="input-field"
              value={form.title}
              onChange={(e) => setForm({ ...form, title: e.target.value })}
            />
            <input
              type="number"
              min="5"
              className="input-field"
              value={form.duration_minutes}
              onChange={(e) => setForm({ ...form, duration_minutes: e.target.value })}
              placeholder="Minutes"
            />
          </div>
          <input
            required
            placeholder="Question 1 prompt"
            className="input-field"
            value={form.question_text}
            onChange={(e) => setForm({ ...form, question_text: e.target.value })}
          />
          <div className="grid sm:grid-cols-5 gap-2">
            <input required placeholder="Option A" className="input-field" value={form.opt1} onChange={(e) => setForm({ ...form, opt1: e.target.value })} />
            <input required placeholder="Option B" className="input-field" value={form.opt2} onChange={(e) => setForm({ ...form, opt2: e.target.value })} />
            <input placeholder="Option C" className="input-field" value={form.opt3} onChange={(e) => setForm({ ...form, opt3: e.target.value })} />
            <input placeholder="Option D" className="input-field" value={form.opt4} onChange={(e) => setForm({ ...form, opt4: e.target.value })} />
            <input required placeholder="Exact Correct Option" className="input-field" value={form.correct_answer} onChange={(e) => setForm({ ...form, correct_answer: e.target.value })} />
          </div>
          <button type="submit" className="btn-primary">
            <Plus className="w-4 h-4" /> Publish Assessment
          </button>
        </form>
      </GlassCard>

      <GlassCard>
        <div className="space-y-2.5">
          {assessments.map((a) => (
            <div key={a.id} className="p-3.5 rounded-xl bg-navy-900/75 border border-slate-800 flex items-center justify-between">
              <div>
                <div className="flex items-center gap-2">
                  <StatusBadge label={a.skill_name} variant="info" />
                  <span className="text-xs text-slate-400">{a.question_count} Questions • {a.duration_minutes}m</span>
                </div>
                <p className="font-semibold text-white mt-1">{a.title}</p>
              </div>
              <button onClick={() => handleDelete(a.id)} className="text-rose-400 hover:text-rose-300 p-1">
                <Trash2 className="w-4 h-4" />
              </button>
            </div>
          ))}
        </div>
      </GlassCard>
    </div>
  );
}
