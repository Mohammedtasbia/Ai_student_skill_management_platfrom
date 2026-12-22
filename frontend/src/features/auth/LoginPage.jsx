import React, { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { GraduationCap, Lock, Mail } from "lucide-react";
import { useAuth } from "../../hooks/useAuth";
import { api } from "../../services/api";

export default function LoginPage() {
  const { login } = useAuth();
  const navigate = useNavigate();

  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [busy, setBusy] = useState(false);

  const doLogin = async (targetEmail, targetPassword) => {
    setError("");
    setNotice("");
    setBusy(true);
    try {
      const user = await login(targetEmail, targetPassword);
      navigate(user.role === "admin" ? "/admin" : "/dashboard");
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  };

  const handleSubmit = (e) => {
    e.preventDefault();
    doLogin(email, password);
  };

  const handleForgot = async () => {
    const target = email.trim() || "priya@skillsync.ai";
    try {
      const res = await api.forgotPassword(target);
      setNotice(res.message);
    } catch (err) {
      setError(err.message);
    }
  };

  return (
    <div className="min-h-screen relative overflow-hidden bg-gradient-to-br from-indigo-950 via-blue-900 to-violet-900 flex items-center justify-center p-4">
      <div className="pointer-events-none absolute -top-24 -left-24 w-96 h-96 rounded-full bg-cyan-400/20 blur-3xl" />
      <div className="pointer-events-none absolute -bottom-24 -right-24 w-96 h-96 rounded-full bg-fuchsia-500/20 blur-3xl" />
      <div className="relative bg-white/95 backdrop-blur rounded-3xl shadow-2xl border border-white/40 max-w-md w-full p-8 space-y-6">
        <div className="text-center space-y-2">
          <div className="w-12 h-12 rounded-2xl bg-gradient-to-br from-cyan-500 via-blue-600 to-violet-600 text-white grid place-items-center mx-auto shadow-lg">
            <GraduationCap className="w-6 h-6" />
          </div>
          <h1 className="text-2xl font-extrabold bg-gradient-to-r from-blue-700 via-indigo-700 to-violet-700 bg-clip-text text-transparent">
            Welcome Back!
          </h1>
          <p className="text-sm text-slate-500">Sign in to AI Student Skill Management Platform</p>
        </div>

        {error && <div className="bg-rose-50 border border-rose-200 text-rose-700 text-sm px-4 py-3 rounded-xl">{error}</div>}
        {notice && <div className="bg-sky-50 border border-sky-200 text-sky-800 text-sm px-4 py-3 rounded-xl">{notice}</div>}

        <form onSubmit={handleSubmit} className="space-y-4">
          <label className="block space-y-1.5">
            <span className="text-sm font-semibold text-slate-700">Email Address</span>
            <div className="flex items-center gap-2 border border-slate-300 rounded-xl px-3 py-2.5 focus-within:ring-2 focus-within:ring-blue-500">
              <Mail className="w-4 h-4 text-slate-400" />
              <input
                type="email"
                required
                placeholder="priya@skillsync.ai"
                className="w-full outline-none text-sm"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
              />
            </div>
          </label>

          <label className="block space-y-1.5">
            <span className="text-sm font-semibold text-slate-700">Password</span>
            <div className="flex items-center gap-2 border border-slate-300 rounded-xl px-3 py-2.5 focus-within:ring-2 focus-within:ring-blue-500">
              <Lock className="w-4 h-4 text-slate-400" />
              <input
                type="password"
                required
                placeholder="Enter your password"
                className="w-full outline-none text-sm"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
              />
            </div>
          </label>

          <button
            type="submit"
            disabled={busy}
            className="w-full bg-gradient-to-r from-blue-600 via-indigo-600 to-violet-600 hover:from-blue-700 hover:to-violet-700 text-white font-semibold py-2.5 rounded-xl shadow-md transition disabled:opacity-60"
          >
            {busy ? "Signing In..." : "Login"}
          </button>
        </form>

        <div className="flex items-center justify-between text-xs">
          <button type="button" onClick={handleForgot} className="text-blue-600 font-semibold hover:underline">
            Forgot Password?
          </button>
          <Link to="/register" className="text-slate-600 font-semibold hover:text-blue-600">
            Create an Account →
          </Link>
        </div>

        <div className="pt-4 border-t border-slate-200 space-y-2">
          <p className="text-xs text-center text-slate-400 uppercase tracking-wider font-semibold">
            Quick Demo Access
          </p>
          <div className="grid grid-cols-2 gap-2.5">
            <button
              type="button"
              disabled={busy}
              onClick={() => doLogin("priya@skillsync.ai", "Student@123")}
              className="border border-sky-200 bg-sky-50/70 hover:border-sky-400 hover:bg-sky-100 text-sky-800 text-xs font-semibold py-2 rounded-xl transition"
            >
              Demo Student (Priya)
            </button>
            <button
              type="button"
              disabled={busy}
              onClick={() => doLogin("admin@skillsync.ai", "Admin@123")}
              className="border border-violet-200 bg-violet-50/70 hover:border-violet-400 hover:bg-violet-100 text-violet-800 text-xs font-semibold py-2 rounded-xl transition"
            >
              Demo Professor
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}
