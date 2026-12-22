import React, { useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { GraduationCap, Lock, Mail, User } from "lucide-react";
import { useAuth } from "../../hooks/useAuth";
import { api } from "../../services/api";

const FALLBACK_ROLES = [
  "Data Scientist",
  "AI/ML Engineer",
  "Full-Stack AI Developer",
  "Cloud & MLOps Engineer",
  "Backend Software Engineer",
  "Frontend React Developer",
  "Data Engineer",
  "Generative AI & LLM Engineer",
  "DevOps & Cloud Architect",
  "Product & Technical Analyst",
];

export default function RegisterPage() {
  const { register } = useAuth();
  const navigate = useNavigate();

  const [careerRoles, setCareerRoles] = useState(FALLBACK_ROLES);
  const [form, setForm] = useState({
    full_name: "",
    email: "",
    password: "",
    degree: "B.Tech Computer Science",
    target_career_role: "Data Scientist",
  });
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    api
      .getCareerRolesCatalog()
      .then((list) => {
        if (Array.isArray(list) && list.length) {
          setCareerRoles(list.map((r) => r.title));
        }
      })
      .catch(() => {});
  }, []);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError("");
    setBusy(true);
    try {
      await register(form);
      navigate("/dashboard");
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="min-h-screen relative overflow-hidden bg-gradient-to-br from-indigo-950 via-blue-900 to-violet-900 flex items-center justify-center p-4">
      <div className="pointer-events-none absolute -top-24 -right-24 w-96 h-96 rounded-full bg-cyan-400/20 blur-3xl" />
      <div className="pointer-events-none absolute -bottom-24 -left-24 w-96 h-96 rounded-full bg-violet-500/20 blur-3xl" />
      <div className="relative bg-white/95 backdrop-blur rounded-3xl shadow-2xl border border-white/40 max-w-md w-full p-8 space-y-6">
        <div className="text-center space-y-2">
          <div className="w-12 h-12 rounded-2xl bg-gradient-to-br from-cyan-500 via-blue-600 to-violet-600 text-white grid place-items-center mx-auto shadow-lg">
            <GraduationCap className="w-6 h-6" />
          </div>
          <h1 className="text-2xl font-extrabold bg-gradient-to-r from-blue-700 via-indigo-700 to-violet-700 bg-clip-text text-transparent">
            Create Student Account
          </h1>
          <p className="text-sm text-slate-500">Launch your AI-guided skill &amp; career roadmap</p>
        </div>

        {error && <div className="bg-rose-50 border border-rose-200 text-rose-700 text-sm px-4 py-3 rounded-xl">{error}</div>}

        <form onSubmit={handleSubmit} className="space-y-3.5">
          <label className="block space-y-1">
            <span className="text-sm font-semibold text-slate-700">Full Name</span>
            <div className="flex items-center gap-2 border border-slate-300 rounded-xl px-3 py-2.5">
              <User className="w-4 h-4 text-slate-400" />
              <input
                type="text"
                required
                placeholder="Priya Sharma"
                className="w-full outline-none text-sm"
                value={form.full_name}
                onChange={(e) => setForm({ ...form, full_name: e.target.value })}
              />
            </div>
          </label>

          <label className="block space-y-1">
            <span className="text-sm font-semibold text-slate-700">Email Address</span>
            <div className="flex items-center gap-2 border border-slate-300 rounded-xl px-3 py-2.5">
              <Mail className="w-4 h-4 text-slate-400" />
              <input
                type="email"
                required
                placeholder="student@university.edu"
                className="w-full outline-none text-sm"
                value={form.email}
                onChange={(e) => setForm({ ...form, email: e.target.value })}
              />
            </div>
          </label>

          <label className="block space-y-1">
            <span className="text-sm font-semibold text-slate-700">Degree / Program</span>
            <input
              type="text"
              required
              className="w-full border border-slate-300 rounded-xl px-3 py-2.5 text-sm outline-none"
              value={form.degree}
              onChange={(e) => setForm({ ...form, degree: e.target.value })}
            />
          </label>

          <label className="block space-y-1">
            <span className="text-sm font-semibold text-slate-700">Target Career Role</span>
            <select
              className="w-full border border-slate-300 rounded-xl px-3 py-2.5 text-sm outline-none bg-white"
              value={form.target_career_role}
              onChange={(e) => setForm({ ...form, target_career_role: e.target.value })}
            >
              {careerRoles.map((roleTitle) => (
                <option key={roleTitle} value={roleTitle}>{roleTitle}</option>
              ))}
            </select>
          </label>

          <label className="block space-y-1">
            <span className="text-sm font-semibold text-slate-700">Password</span>
            <div className="flex items-center gap-2 border border-slate-300 rounded-xl px-3 py-2.5">
              <Lock className="w-4 h-4 text-slate-400" />
              <input
                type="password"
                required
                minLength={6}
                placeholder="Minimum 6 characters"
                className="w-full outline-none text-sm"
                value={form.password}
                onChange={(e) => setForm({ ...form, password: e.target.value })}
              />
            </div>
          </label>

          <button
            type="submit"
            disabled={busy}
            className="w-full bg-gradient-to-r from-blue-600 via-indigo-600 to-violet-600 hover:from-blue-700 hover:to-violet-700 text-white font-semibold py-2.5 rounded-xl shadow-md transition disabled:opacity-60"
          >
            {busy ? "Creating Account..." : "Register"}
          </button>
        </form>

        <p className="text-center text-xs text-slate-500">
          Already registered?{" "}
          <Link to="/login" className="text-blue-600 font-semibold hover:underline">
            Sign in here
          </Link>
        </p>
      </div>
    </div>
  );
}
