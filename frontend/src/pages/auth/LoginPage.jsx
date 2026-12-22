import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { GraduationCap, Lock, Mail, Sparkles } from "lucide-react";
import { AIBackground } from "../../components/common/AIBackground";
import { useAuth } from "../../context/AuthContext";
import { extractApiError } from "../../utils/errorHelpers";

export function LoginPage() {
  const { login } = useAuth();
  const navigate = useNavigate();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [submitting, setSubmitting] = useState(false);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError("");
    setSubmitting(true);
    try {
      const user = await login(email, password);
      navigate(user.role === "admin" ? "/admin" : "/dashboard");
    } catch (err) {
      setError(extractApiError(err, "Unable to sign in. Please check your credentials."));
    } finally {
      setSubmitting(false);
    }
  };

  const fillDemo = (demoEmail, demoPass) => {
    setEmail(demoEmail);
    setPassword(demoPass);
  };

  return (
    <div className="relative min-h-screen flex items-center justify-center p-4 bg-navy-950 overflow-hidden">
      <AIBackground />
      <div className="relative z-10 w-full max-w-md glass-card p-8 border border-cyan-400/30 shadow-glow bg-gradient-to-br from-navy-850/90 via-navy-900/90 to-indigo-950/85">
        <div className="flex items-center gap-3 mb-5">
          <div className="w-11 h-11 rounded-xl bg-gradient-to-br from-electric-500 via-purple-500 to-cyan-400 flex items-center justify-center shadow-glow">
            <GraduationCap className="w-6 h-6 text-white" />
          </div>
          <div>
            <h1 className="text-xl font-bold text-white">SkillVista AI</h1>
            <p className="text-xs bg-gradient-to-r from-cyan-300 to-purple-300 bg-clip-text text-transparent font-medium">
              AI Student Skill Management Platform
            </p>
          </div>
        </div>

        <div className="flex flex-wrap gap-1.5 mb-5">
          <span className="px-2 py-0.5 rounded-full text-[10px] font-medium bg-cyan-500/15 text-cyan-300 border border-cyan-400/30">
            AI Skill Analysis
          </span>
          <span className="px-2 py-0.5 rounded-full text-[10px] font-medium bg-purple-500/15 text-purple-300 border border-purple-400/30">
            Gap Engine
          </span>
          <span className="px-2 py-0.5 rounded-full text-[10px] font-medium bg-emerald-500/15 text-emerald-300 border border-emerald-400/30">
            Career Match
          </span>
          <span className="px-2 py-0.5 rounded-full text-[10px] font-medium bg-amber-500/15 text-amber-300 border border-amber-400/30">
            Roadmaps
          </span>
        </div>

        <h2 className="text-lg font-semibold text-white">Welcome back</h2>
        <p className="text-sm text-slate-400 mt-1 mb-6">
          Sign in to access your AI skill dashboard and personalized roadmap.
        </p>

        {error && (
          <div className="mb-4 p-3 rounded-xl bg-rose-500/10 border border-rose-500/30 text-rose-200 text-xs">
            {error}
          </div>
        )}

        <form onSubmit={handleSubmit} className="space-y-4">
          <div>
            <label className="block text-xs font-medium text-slate-300 mb-1.5">Email</label>
            <div className="relative">
              <Mail className="w-4 h-4 text-slate-400 absolute left-3.5 top-1/2 -translate-y-1/2" />
              <input
                type="email"
                required
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="you@university.edu"
                className="input-field pl-10"
              />
            </div>
          </div>
          <div>
            <div className="flex items-center justify-between mb-1.5">
              <label className="block text-xs font-medium text-slate-300">Password</label>
              <Link to="/forgot-password" className="text-xs text-cyan-300 hover:underline font-medium">
                Forgot password?
              </Link>
            </div>
            <div className="relative">
              <Lock className="w-4 h-4 text-slate-400 absolute left-3.5 top-1/2 -translate-y-1/2" />
              <input
                type="password"
                required
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                placeholder="••••••••"
                className="input-field pl-10"
              />
            </div>
          </div>

          <button type="submit" disabled={submitting} className="btn-primary w-full py-3">
            {submitting ? "Signing in..." : "Sign In"}
          </button>
        </form>

        <div className="mt-6 pt-5 border-t border-slate-800 space-y-2.5">
          <p className="text-xs text-slate-400 flex items-center gap-1.5">
            <Sparkles className="w-3.5 h-3.5 text-cyan-400" />
            Quick Fill Seeded Demo / Admin Credentials:
          </p>
          <div className="grid grid-cols-2 gap-2">
            <button
              type="button"
              onClick={() => fillDemo("abhinav.demo@skillvista.ai", "Student@1234")}
              className="btn-secondary text-xs py-2"
            >
              Demo Student
            </button>
            <button
              type="button"
              onClick={() => fillDemo("admin@skillvista.ai", "Admin@1234")}
              className="btn-secondary text-xs py-2"
            >
              Platform Admin
            </button>
          </div>
        </div>

        <p className="mt-6 text-center text-xs text-slate-400">
          New to SkillVista AI?{" "}
          <Link to="/register" className="text-cyan-300 hover:underline font-medium">
            Create Student Account
          </Link>
        </p>
      </div>
    </div>
  );
}
