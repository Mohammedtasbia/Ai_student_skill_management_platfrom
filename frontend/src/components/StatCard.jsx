import React from "react";

export default function StatCard({ title, value, subtitle, icon: Icon, tone = "blue" }) {
  const tones = {
    blue: {
      card: "border-t-4 border-t-blue-500 bg-gradient-to-br from-white to-blue-50/50",
      icon: "bg-gradient-to-br from-blue-500 to-indigo-600 text-white shadow-sm",
    },
    teal: {
      card: "border-t-4 border-t-cyan-500 bg-gradient-to-br from-white to-cyan-50/50",
      icon: "bg-gradient-to-br from-cyan-500 to-teal-600 text-white shadow-sm",
    },
    violet: {
      card: "border-t-4 border-t-violet-500 bg-gradient-to-br from-white to-violet-50/50",
      icon: "bg-gradient-to-br from-violet-500 to-purple-600 text-white shadow-sm",
    },
    emerald: {
      card: "border-t-4 border-t-emerald-500 bg-gradient-to-br from-white to-emerald-50/50",
      icon: "bg-gradient-to-br from-emerald-500 to-teal-600 text-white shadow-sm",
    },
    amber: {
      card: "border-t-4 border-t-amber-500 bg-gradient-to-br from-white to-amber-50/50",
      icon: "bg-gradient-to-br from-amber-500 to-orange-500 text-white shadow-sm",
    },
  };
  const style = tones[tone] || tones.blue;

  return (
    <div className={`rounded-2xl border border-slate-200/80 p-5 shadow-sm flex items-center gap-4 ${style.card}`}>
      <div className={`w-12 h-12 rounded-xl grid place-items-center shrink-0 ${style.icon}`}>
        {Icon && <Icon className="w-6 h-6" />}
      </div>
      <div className="min-w-0">
        <p className="text-sm font-medium text-slate-500 truncate">{title}</p>
        <p className="text-2xl font-bold text-slate-900 mt-0.5">{value}</p>
        {subtitle && <p className="text-xs text-slate-500 mt-0.5 truncate">{subtitle}</p>}
      </div>
    </div>
  );
}
