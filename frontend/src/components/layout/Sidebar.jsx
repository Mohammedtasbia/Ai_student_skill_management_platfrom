import { NavLink } from "react-router-dom";
import {
  Award,
  BarChart3,
  BookOpen,
  Briefcase,
  CalendarClock,
  CheckSquare,
  Compass,
  Crown,
  FileBarChart,
  FileText,
  FolderKanban,
  GraduationCap,
  LayoutDashboard,
  LogOut,
  Sparkles,
  Target,
  TrendingUp,
  User,
  Users,
  WifiOff,
  X,
} from "lucide-react";
import { useAuth } from "../../context/AuthContext";

const STUDENT_LINKS = [
  { to: "/dashboard", label: "Dashboard", icon: LayoutDashboard, color: "text-cyan-300 bg-cyan-500/15" },
  { to: "/profile", label: "Profile", icon: User, color: "text-blue-300 bg-blue-500/15" },
  { to: "/resume", label: "Resume Analyzer", icon: FileText, color: "text-cyan-300 bg-cyan-500/15" },
  { to: "/certifications", label: "Certifications", icon: Award, color: "text-purple-300 bg-purple-500/15" },
  { to: "/assessments", label: "Skill Assessment", icon: CheckSquare, color: "text-emerald-300 bg-emerald-500/15" },
  { to: "/skill-analysis", label: "Skill Analysis", icon: Sparkles, color: "text-purple-300 bg-purple-500/15" },
  { to: "/skill-gaps", label: "Skill Gap Analysis", icon: Target, color: "text-amber-300 bg-amber-500/15" },
  { to: "/careers", label: "Career Recommendations", icon: Briefcase, color: "text-indigo-300 bg-indigo-500/15" },
  { to: "/roadmap", label: "Learning Roadmap", icon: Compass, color: "text-teal-300 bg-teal-500/15" },
  { to: "/resources", label: "Learning Resources", icon: BookOpen, color: "text-blue-300 bg-blue-500/15" },
  { to: "/offline-library", label: "Offline Library", icon: WifiOff, color: "text-cyan-300 bg-cyan-500/15" },
  { to: "/accountability", label: "AI Accountability", icon: CalendarClock, color: "text-amber-300 bg-amber-500/15" },
  { to: "/progress", label: "Progress Tracking", icon: TrendingUp, color: "text-sky-300 bg-sky-500/15" },
  { to: "/reports", label: "Reports & Analytics", icon: FileBarChart, color: "text-rose-300 bg-rose-500/15" },
];

const ADMIN_LINKS = [
  { to: "/admin", label: "Admin Dashboard", icon: Crown, end: true, color: "text-amber-300 bg-amber-500/15" },
  { to: "/admin/students", label: "Student Management", icon: Users, color: "text-cyan-300 bg-cyan-500/15" },
  { to: "/admin/skills", label: "Skill Management", icon: Sparkles, color: "text-purple-300 bg-purple-500/15" },
  { to: "/admin/assessments", label: "Assessment Management", icon: CheckSquare, color: "text-emerald-300 bg-emerald-500/15" },
  { to: "/admin/certificates", label: "Certificates & Audit", icon: Award, color: "text-amber-300 bg-amber-500/15" },
  { to: "/admin/careers", label: "Career Management", icon: Briefcase, color: "text-indigo-300 bg-indigo-500/15" },
  { to: "/admin/resources", label: "Learning Resources", icon: BookOpen, color: "text-sky-300 bg-sky-500/15" },
  { to: "/admin/analytics", label: "Reports & Analytics", icon: BarChart3, color: "text-rose-300 bg-rose-500/15" },
];

export function Sidebar({ open, onClose }) {
  const { user, logout } = useAuth();
  const links = user?.role === "admin" || user?.role === "teacher" ? ADMIN_LINKS : STUDENT_LINKS;

  return (
    <>
      {open && (
        <div
          className="fixed inset-0 bg-black/60 z-30 lg:hidden"
          onClick={onClose}
        />
      )}
      <aside
        className={`fixed lg:static inset-y-0 left-0 z-40 w-64 bg-gradient-to-b from-navy-900/95 via-navy-900/90 to-indigo-950/90 backdrop-blur-xl border-r border-indigo-500/20 flex flex-col transition-transform duration-200 ${
          open ? "translate-x-0" : "-translate-x-full lg:translate-x-0"
        }`}
      >
        <div className="p-5 flex items-center justify-between border-b border-indigo-500/20">
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 rounded-xl bg-gradient-to-br from-electric-500 via-purple-500 to-cyan-400 flex items-center justify-center shadow-glow">
              <GraduationCap className="w-6 h-6 text-white" />
            </div>
            <div>
              <h1 className="text-base font-bold text-white tracking-tight">SkillVista AI</h1>
              <p className="text-[11px] bg-gradient-to-r from-cyan-300 to-purple-300 bg-clip-text text-transparent font-medium">
                Analyze • Learn • Grow
              </p>
            </div>
          </div>
          <button
            onClick={onClose}
            className="lg:hidden p-1.5 text-slate-400 hover:text-white"
            aria-label="Close sidebar"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        <nav className="flex-1 px-3 py-4 space-y-1.5 overflow-y-auto">
          {links.map((item) => {
            const Icon = item.icon;
            return (
              <NavLink
                key={item.to}
                to={item.to}
                end={item.end}
                onClick={onClose}
                className={({ isActive }) =>
                  `flex items-center gap-3 px-3 py-2.5 rounded-xl text-sm font-medium transition-all ${
                    isActive
                      ? "bg-gradient-to-r from-electric-500 via-purple-500/90 to-cyan-500/85 text-white shadow-glow"
                      : "text-slate-300 hover:bg-navy-800/80 hover:text-white"
                  }`
                }
              >
                {({ isActive }) => (
                  <>
                    <span
                      className={`w-7 h-7 rounded-lg flex items-center justify-center shrink-0 ${
                        isActive ? "bg-white/20 text-white" : item.color
                      }`}
                    >
                      <Icon className="w-4 h-4" />
                    </span>
                    <span className="truncate">{item.label}</span>
                  </>
                )}
              </NavLink>
            );
          })}
        </nav>

        <div className="p-4 border-t border-indigo-500/20 space-y-3">
          <div className="px-3 py-2.5 rounded-xl bg-gradient-to-br from-electric-600/20 via-purple-600/20 to-cyan-600/15 border border-cyan-400/25 text-center">
            <FolderKanban className="w-5 h-5 text-amber-300 mx-auto mb-1" />
            <p className="text-xs font-semibold text-white">Aim Higher, Achieve More</p>
            <p className="text-[11px] text-cyan-200/80">
              {user?.role === "admin" ? "Admin Console" : "LangGraph AI Enabled"}
            </p>
          </div>
          <button
            onClick={logout}
            className="w-full flex items-center gap-3 px-3.5 py-2.5 rounded-xl text-sm font-medium text-rose-300 hover:bg-rose-500/15 transition"
          >
            <LogOut className="w-4 h-4" />
            <span>Logout</span>
          </button>
        </div>
      </aside>
    </>
  );
}
