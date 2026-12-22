const CARD_THEMES = {
  default: "",
  blue: "bg-gradient-to-br from-navy-850/90 via-electric-600/15 to-navy-900/90 border-electric-400/35",
  purple: "bg-gradient-to-br from-navy-850/90 via-purple-600/20 to-indigo-950/85 border-purple-400/35",
  cyan: "bg-gradient-to-br from-navy-850/90 via-cyan-600/15 to-teal-950/80 border-cyan-400/35",
  emerald: "bg-gradient-to-br from-navy-850/90 via-emerald-600/15 to-teal-950/80 border-emerald-400/35",
  amber: "bg-gradient-to-br from-navy-850/90 via-amber-500/15 to-orange-950/75 border-amber-400/35",
  rose: "bg-gradient-to-br from-navy-850/90 via-rose-500/15 to-purple-950/80 border-rose-400/35",
};

export function GlassCard({ children, className = "", hover = false, theme = "default" }) {
  return (
    <div
      className={`${hover ? "glass-card-hover" : "glass-card"} p-5 ${CARD_THEMES[theme] || ""} ${className}`}
    >
      {children}
    </div>
  );
}

export function MetricCard({ title, value, subtitle, icon: Icon, accent = "blue" }) {
  const cardTints = {
    blue: "bg-gradient-to-br from-electric-600/20 via-navy-850/85 to-cyan-600/10 border-electric-400/35",
    cyan: "bg-gradient-to-br from-cyan-500/20 via-navy-850/85 to-teal-500/10 border-cyan-400/35",
    purple: "bg-gradient-to-br from-purple-600/20 via-navy-850/85 to-indigo-500/15 border-purple-400/35",
    amber: "bg-gradient-to-br from-amber-500/20 via-navy-850/85 to-orange-500/10 border-amber-400/35",
    emerald: "bg-gradient-to-br from-emerald-500/20 via-navy-850/85 to-teal-500/10 border-emerald-400/35",
  };
  const accents = {
    blue: "from-electric-500/30 to-cyan-500/20 text-electric-400 border-electric-400/40",
    cyan: "from-cyan-500/30 to-teal-500/20 text-cyan-300 border-cyan-400/40",
    purple: "from-indigo-500/30 to-purple-500/25 text-purple-300 border-purple-400/40",
    amber: "from-amber-500/30 to-orange-500/20 text-amber-300 border-amber-400/40",
    emerald: "from-emerald-500/30 to-teal-500/20 text-emerald-300 border-emerald-400/40",
  };

  return (
    <div
      className={`glass-card-hover p-5 flex items-center justify-between gap-4 ${cardTints[accent] || cardTints.blue}`}
    >
      <div>
        <p className="text-xs font-medium uppercase tracking-wider text-slate-300">{title}</p>
        <p className="mt-1.5 text-2xl font-bold text-white">{value}</p>
        {subtitle && <p className="mt-1 text-xs text-cyan-300/95">{subtitle}</p>}
      </div>
      {Icon && (
        <div
          className={`w-12 h-12 rounded-xl bg-gradient-to-br border flex items-center justify-center shrink-0 ${accents[accent] || accents.blue}`}
        >
          <Icon className="w-6 h-6" />
        </div>
      )}
    </div>
  );
}

export function StatusBadge({ label, variant = "info" }) {
  const styles = {
    info: "bg-cyan-500/15 text-cyan-300 border-cyan-500/35",
    purple: "bg-purple-500/15 text-purple-300 border-purple-400/35",
    success: "bg-emerald-500/15 text-emerald-300 border-emerald-500/35",
    warning: "bg-amber-500/15 text-amber-300 border-amber-500/35",
    danger: "bg-rose-500/15 text-rose-300 border-rose-500/35",
    neutral: "bg-slate-700/40 text-slate-300 border-slate-600/40",
  };
  return (
    <span
      className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium border ${styles[variant] || styles.info}`}
    >
      {label}
    </span>
  );
}

export function DemoDataBanner({ isDemo }) {
  if (!isDemo) return null;
  return (
    <div className="mb-5 px-4 py-2.5 rounded-xl bg-gradient-to-r from-amber-500/15 via-orange-500/10 to-purple-500/10 border border-amber-400/35 text-amber-200 text-xs flex items-center justify-between gap-3">
      <span>
        <strong>Demonstration Account:</strong> You are viewing sample demonstration data seeded for
        platform preview. Register a fresh student account to track live personal records.
      </span>
      <StatusBadge label="DEMO DATA" variant="warning" />
    </div>
  );
}
