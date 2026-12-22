import React, { useState } from "react";
import { NavLink, Outlet, useNavigate } from "react-router-dom";
import {
  Activity,
  Award,
  BookOpen,
  Bot,
  Briefcase,
  ClipboardCheck,
  FileText,
  GraduationCap,
  LayoutDashboard,
  LogOut,
  Menu,
  RefreshCw,
  ShieldCheck,
  Target,
  User,
  Wrench,
  X,
} from "lucide-react";
import { useAuth } from "../hooks/useAuth";
import { api } from "../services/api";

const STUDENT_LINKS = [
  { to: "/dashboard", label: "Dashboard", icon: LayoutDashboard },
  { to: "/profile", label: "Student Profile", icon: User },
  { to: "/skills", label: "Skill Management", icon: Wrench },
  { to: "/assessments", label: "Assessments", icon: ClipboardCheck },
  { to: "/skill-analysis", label: "AI Skill Analysis", icon: Activity },
  { to: "/skill-gaps", label: "Skill Gap Analysis", icon: Target },
  { to: "/careers", label: "Career Paths", icon: Briefcase },
  { to: "/roadmap", label: "Learning Roadmap", icon: BookOpen },
  { to: "/reports", label: "Reports & PDF", icon: FileText },
];

const PROFESSOR_LINKS = [
  { to: "/admin", label: "Professor Console", icon: ShieldCheck },
  { to: "/reports", label: "Reports & PDF", icon: FileText },
];

export default function AppLayout() {
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [running, setRunning] = useState(false);
  const [toast, setToast] = useState("");

  const isProfessor = user?.role === "admin" || user?.role === "professor";
  const links = isProfessor ? PROFESSOR_LINKS : STUDENT_LINKS;

  const handleRunLangGraph = async () => {
    setRunning(true);
    setToast("");
    try {
      const res = await api.runAgents();
      setToast(`LangGraph completed (${res.agents_executed.length} agents): ${res.progress_summary}`);
      window.dispatchEvent(new CustomEvent("skillsync:refresh"));
    } catch (err) {
      setToast(err.message);
    } finally {
      setRunning(false);
    }
  };

  const handleLogout = () => {
    logout();
    navigate("/login");
  };

  return (
    <div className="min-h-screen flex bg-slate-50">
      {sidebarOpen && (
        <div
          className="fixed inset-0 bg-slate-900/50 z-30 lg:hidden"
          onClick={() => setSidebarOpen(false)}
        />
      )}

      <aside
        className={`fixed lg:sticky lg:top-0 lg:h-screen shrink-0 inset-y-0 left-0 z-40 w-64 bg-gradient-to-b from-brand-950 to-brand-900 text-white flex flex-col transition-transform duration-200 ${
          sidebarOpen ? "translate-x-0" : "-translate-x-full lg:translate-x-0"
        }`}
      >
        <div className="flex items-center justify-between px-5 py-5 border-b border-white/10">
          <div className="flex items-center gap-3">
            <div className="w-9 h-9 rounded-xl bg-sky-400/20 text-sky-300 grid place-items-center">
              <GraduationCap className="w-5 h-5" />
            </div>
            <div>
              <div className="font-bold text-base tracking-tight">SkillSync AI</div>
              <div className="text-[11px] text-sky-200/80 uppercase tracking-wider">
                {isProfessor ? "Professor Portal" : "Student Portal"}
              </div>
            </div>
          </div>
          <button
            type="button"
            className="lg:hidden text-white/70 hover:text-white"
            onClick={() => setSidebarOpen(false)}
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        <nav className="flex-1 px-3 py-4 space-y-1 overflow-y-auto">
          {links.map((item) => {
            const Icon = item.icon;
            return (
              <NavLink
                key={item.to}
                to={item.to}
                onClick={() => setSidebarOpen(false)}
                className={({ isActive }) =>
                  `flex items-center gap-3 px-3 py-2.5 rounded-xl text-sm font-medium transition-colors ${
                    isActive
                      ? "bg-gradient-to-r from-blue-600 to-sky-500 text-white shadow-md"
                      : "text-slate-300 hover:bg-white/10 hover:text-white"
                  }`
                }
              >
                <Icon className="w-4 h-4 shrink-0" />
                <span>{item.label}</span>
              </NavLink>
            );
          })}
        </nav>

        <div className="p-4 border-t border-white/10 space-y-3">
          <div className="flex items-center gap-3">
            <div className="w-9 h-9 rounded-full bg-sky-400 text-brand-950 font-bold grid place-items-center">
              {user?.full_name?.[0] || "U"}
            </div>
            <div className="min-w-0">
              <div className="text-sm font-semibold truncate">{user?.full_name}</div>
              <div className="text-xs text-slate-300 capitalize">{isProfessor ? "Professor" : "Student"}</div>
            </div>
          </div>
          <button
            type="button"
            onClick={handleLogout}
            className="w-full flex items-center justify-center gap-2 py-2 rounded-xl border border-white/20 text-xs font-semibold hover:bg-white/10 transition"
          >
            <LogOut className="w-4 h-4" /> Sign Out
          </button>
        </div>
      </aside>

      <div className="flex-1 flex flex-col min-w-0">
        <header className="bg-white border-b border-slate-200 px-4 lg:px-8 py-3.5 flex items-center justify-between gap-4 sticky top-0 z-20">
          <div className="flex items-center gap-3">
            <button
              type="button"
              className="lg:hidden p-2 rounded-lg border border-slate-200 text-slate-600"
              onClick={() => setSidebarOpen(true)}
            >
              <Menu className="w-5 h-5" />
            </button>
            <div className="hidden sm:flex items-center gap-2 text-xs font-semibold text-slate-500 bg-slate-100 px-3 py-1.5 rounded-full">
              <Bot className="w-4 h-4 text-blue-600" />
              <span>LangGraph 7-Agent Engine Active</span>
            </div>
          </div>

          {user?.role === "student" && (
            <button
              type="button"
              onClick={handleRunLangGraph}
              disabled={running}
              className="inline-flex items-center gap-2 bg-gradient-to-r from-blue-600 to-indigo-600 hover:from-blue-700 hover:to-indigo-700 text-white text-sm font-semibold px-4 py-2 rounded-xl shadow-sm transition disabled:opacity-60"
            >
              <RefreshCw className={`w-4 h-4 ${running ? "animate-spin" : ""}`} />
              {running ? "Running 7 AI Agents..." : "Run LangGraph AI Agents"}
            </button>
          )}
        </header>

        {toast && (
          <div className="mx-4 lg:mx-8 mt-4 bg-sky-50 border border-sky-200 text-sky-900 px-4 py-3 rounded-xl text-sm flex items-center justify-between gap-3">
            <div className="flex items-center gap-2">
              <Award className="w-4 h-4 text-sky-600 shrink-0" />
              <span>{toast}</span>
            </div>
            <button type="button" onClick={() => setToast("")} className="text-sky-700 font-semibold text-xs">
              Dismiss
            </button>
          </div>
        )}

        <main className="flex-1 p-4 lg:p-8 max-w-7xl w-full mx-auto">
          <Outlet />
        </main>
      </div>
    </div>
  );
}
