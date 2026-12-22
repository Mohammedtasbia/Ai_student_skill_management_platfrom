import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { GraduationCap } from "lucide-react";
import { AIBackground } from "../../components/common/AIBackground";
import { useAuth } from "../../context/AuthContext";
import { extractApiError } from "../../utils/errorHelpers";

export function RegisterPage() {
  const { register } = useAuth();
  const navigate = useNavigate();
  const [form, setForm] = useState({
    full_name: "",
    academic_no: "",
    email: "",
    password: "",
    university: "",
    degree: "B.Tech",
    major: "Computer Science",
    graduation_year: 2027,
  });
  const [error, setError] = useState("");
  const [submitting, setSubmitting] = useState(false);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError("");
    setSubmitting(true);
    try {
      await register({
        ...form,
        graduation_year: form.graduation_year ? Number(form.graduation_year) : null,
      });
      navigate("/dashboard");
    } catch (err) {
      setError(extractApiError(err, "Registration failed. Check your inputs."));
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="relative min-h-screen flex items-center justify-center p-4 bg-navy-950 overflow-hidden">
      <AIBackground />
      <div className="relative z-10 w-full max-w-lg glass-card p-8 border border-purple-400/30 shadow-glow bg-gradient-to-br from-navy-850/90 via-navy-900/90 to-indigo-950/85">
        <div className="flex items-center gap-3 mb-5">
          <div className="w-10 h-10 rounded-xl bg-gradient-to-br from-electric-500 via-purple-500 to-cyan-400 flex items-center justify-center shadow-glow">
            <GraduationCap className="w-5 h-5 text-white" />
          </div>
          <div>
            <h1 className="text-lg font-bold text-white">Create Student Account</h1>
            <p className="text-xs bg-gradient-to-r from-cyan-300 to-purple-300 bg-clip-text text-transparent font-medium">
              AI Student Skill Management Platform • Start tracking verified skills
            </p>
          </div>
        </div>

        {error && (
          <div className="mb-4 p-3 rounded-xl bg-rose-500/10 border border-rose-500/30 text-rose-200 text-xs">
            {error}
          </div>
        )}

        <form onSubmit={handleSubmit} className="space-y-4">
          <div className="grid sm:grid-cols-2 gap-3">
            <div>
              <label className="block text-xs font-medium text-slate-300 mb-1">Full Name</label>
              <input
                required
                value={form.full_name}
                onChange={(e) => setForm({ ...form, full_name: e.target.value })}
                className="input-field"
                placeholder="Aarav Sharma"
              />
            </div>
            <div>
              <label className="block text-xs font-medium text-slate-300 mb-1">
                Academic No / Roll No <span className="text-slate-500">(optional)</span>
              </label>
              <input
                value={form.academic_no}
                onChange={(e) =>
                  setForm({ ...form, academic_no: e.target.value.toUpperCase() })
                }
                className="input-field uppercase"
                placeholder="e.g., 22281A0501"
              />
            </div>
          </div>
          <div className="grid sm:grid-cols-2 gap-3">
            <div>
              <label className="block text-xs font-medium text-slate-300 mb-1">Email</label>
              <input
                type="email"
                required
                value={form.email}
                onChange={(e) => setForm({ ...form, email: e.target.value })}
                className="input-field"
                placeholder="aarav@college.edu"
              />
            </div>
            <div>
              <label className="block text-xs font-medium text-slate-300 mb-1">
                Password (min 8 chars)
              </label>
              <input
                type="password"
                required
                minLength={8}
                value={form.password}
                onChange={(e) => setForm({ ...form, password: e.target.value })}
                className="input-field"
                placeholder="••••••••"
              />
            </div>
          </div>
          <div className="grid sm:grid-cols-2 gap-3">
            <div>
              <label className="block text-xs font-medium text-slate-300 mb-1">University</label>
              <input
                value={form.university}
                onChange={(e) => setForm({ ...form, university: e.target.value })}
                className="input-field"
                placeholder="Institute of Technology"
              />
            </div>
            <div>
              <label className="block text-xs font-medium text-slate-300 mb-1">Major</label>
              <input
                value={form.major}
                onChange={(e) => setForm({ ...form, major: e.target.value })}
                className="input-field"
                placeholder="Computer Science"
              />
            </div>
          </div>
          <div className="grid sm:grid-cols-2 gap-3">
            <div>
              <label className="block text-xs font-medium text-slate-300 mb-1">Degree</label>
              <input
                value={form.degree}
                onChange={(e) => setForm({ ...form, degree: e.target.value })}
                className="input-field"
              />
            </div>
            <div>
              <label className="block text-xs font-medium text-slate-300 mb-1">
                Graduation Year
              </label>
              <input
                type="number"
                value={form.graduation_year}
                onChange={(e) => setForm({ ...form, graduation_year: e.target.value })}
                className="input-field"
              />
            </div>
          </div>

          <button type="submit" disabled={submitting} className="btn-primary w-full py-3">
            {submitting ? "Creating account..." : "Register & Launch Dashboard"}
          </button>
        </form>

        <p className="mt-5 text-center text-xs text-slate-400">
          Already registered?{" "}
          <Link to="/login" className="text-cyan-300 hover:underline font-medium">
            Sign in here
          </Link>
        </p>
      </div>
    </div>
  );
}
