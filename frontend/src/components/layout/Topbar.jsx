import { useEffect, useState } from "react";
import { Menu, Search, Sparkles, Wifi, WifiOff } from "lucide-react";
import { useNavigate } from "react-router-dom";
import { useAuth } from "../../context/AuthContext";
import { StatusBadge } from "../common/UIPrimitives";

export function Topbar({ onMenuClick }) {
  const { user } = useAuth();
  const [search, setSearch] = useState("");
  const [isOnline, setIsOnline] = useState(
    typeof navigator !== "undefined" ? navigator.onLine : true
  );
  const navigate = useNavigate();

  useEffect(() => {
    const onOnline = () => setIsOnline(true);
    const onOffline = () => setIsOnline(false);
    window.addEventListener("online", onOnline);
    window.addEventListener("offline", onOffline);
    return () => {
      window.removeEventListener("online", onOnline);
      window.removeEventListener("offline", onOffline);
    };
  }, []);

  const handleSearch = (e) => {
    e.preventDefault();
    if (!search.trim()) return;
    if (user?.role === "admin" || user?.role === "teacher") {
      navigate(`/admin/resources?q=${encodeURIComponent(search.trim())}`);
    } else {
      navigate(`/resources?q=${encodeURIComponent(search.trim())}`);
    }
  };

  return (
    <header className="sticky top-0 z-20 h-16 px-4 lg:px-6 bg-navy-900/80 backdrop-blur-xl border-b border-slate-800/80 flex items-center justify-between gap-4">
      <div className="flex items-center gap-3 flex-1 max-w-xl">
        <button
          onClick={onMenuClick}
          className="lg:hidden p-2 rounded-lg text-slate-300 hover:bg-navy-800"
          aria-label="Open menu"
        >
          <Menu className="w-5 h-5" />
        </button>

        <form onSubmit={handleSearch} className="relative flex-1">
          <Search className="w-4 h-4 text-slate-400 absolute left-3.5 top-1/2 -translate-y-1/2" />
          <input
            type="text"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Search skills, careers, or learning resources..."
            className="w-full pl-10 pr-4 py-2 rounded-xl bg-navy-850/90 border border-slate-700/60 text-sm text-slate-200 placeholder-slate-400 focus:outline-none focus:border-cyan-400"
          />
        </form>
      </div>

      <div className="flex items-center gap-3">
        <div
          className={`hidden sm:flex items-center gap-1.5 px-3 py-1 rounded-full text-xs font-medium border ${
            isOnline
              ? "bg-emerald-500/15 text-emerald-300 border-emerald-500/35"
              : "bg-amber-500/15 text-amber-300 border-amber-500/40"
          }`}
          title={isOnline ? "Connected to SkillVista Cloud" : "Offline mode — Offline Library ready"}
        >
          {isOnline ? <Wifi className="w-3.5 h-3.5" /> : <WifiOff className="w-3.5 h-3.5" />}
          <span>{isOnline ? "Online" : "Offline"}</span>
        </div>
        {user?.is_demo && <StatusBadge label="Demo Mode" variant="warning" />}
        <div className="hidden sm:flex items-center gap-2 px-3 py-1.5 rounded-xl bg-navy-850 border border-slate-700/60">
          <Sparkles className="w-3.5 h-3.5 text-cyan-400" />
          <span className="text-xs font-medium text-slate-300 capitalize">{user?.role}</span>
        </div>
        <div className="flex items-center gap-2.5 pl-2">
          <div className="w-9 h-9 rounded-full bg-gradient-to-br from-electric-500 to-cyan-400 flex items-center justify-center text-white font-bold text-sm">
            {(user?.full_name || user?.email || "U")[0].toUpperCase()}
          </div>
          <div className="hidden md:block text-left">
            <p className="text-xs font-semibold text-white leading-tight">
              {user?.full_name || user?.email}
            </p>
            <p className="text-[11px] text-slate-400">{user?.email}</p>
          </div>
        </div>
      </div>
    </header>
  );
}
