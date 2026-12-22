import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Legend,
  Pie,
  PieChart,
  PolarAngleAxis,
  PolarGrid,
  PolarRadiusAxis,
  Radar,
  RadarChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";

export function SkillRadarChart({ skills = [] }) {
  const data = skills.slice(0, 6).map((s) => ({
    skill: s.skill_name.length > 14 ? `${s.skill_name.slice(0, 12)}…` : s.skill_name,
    score: s.combined_score,
  }));

  if (!data.length) {
    return (
      <div className="h-64 flex items-center justify-center text-sm text-slate-400">
        Complete an assessment or rate skills to view your Skill Radar.
      </div>
    );
  }

  if (data.length < 3) {
    return (
      <div className="space-y-2">
        <ResponsiveContainer width="100%" height={220}>
          <BarChart data={data} margin={{ top: 12, right: 16, left: -12, bottom: 4 }}>
            <CartesianGrid strokeDasharray="3 3" stroke="#1E293B" />
            <XAxis dataKey="skill" tick={{ fill: "#CBD5E1", fontSize: 11 }} />
            <YAxis domain={[0, 100]} tick={{ fill: "#94A3B8", fontSize: 11 }} />
            <Tooltip
              contentStyle={{
                backgroundColor: "#0D1833",
                borderColor: "#1E3A6E",
                borderRadius: "12px",
                color: "#F8FAFC",
              }}
            />
            <Bar dataKey="score" name="Proficiency %" fill="#06B6D4" radius={[8, 8, 0, 0]} barSize={44} />
          </BarChart>
        </ResponsiveContainer>
        <p className="text-[11px] text-center text-cyan-300/80">
          Assess or rate at least 3 skills to unlock the full multi-axis Skill Radar polygon.
        </p>
      </div>
    );
  }

  return (
    <ResponsiveContainer width="100%" height={260}>
      <RadarChart data={data}>
        <PolarGrid stroke="#1E3A6E" />
        <PolarAngleAxis dataKey="skill" tick={{ fill: "#CBD5E1", fontSize: 11 }} />
        <PolarRadiusAxis domain={[0, 100]} tick={{ fill: "#64748B", fontSize: 10 }} />
        <Radar
          name="Proficiency"
          dataKey="score"
          stroke="#06B6D4"
          fill="#2563EB"
          fillOpacity={0.45}
          dot={{ r: 4, fill: "#06B6D4", stroke: "#FFFFFF", strokeWidth: 1.5 }}
        />
        <Tooltip
          contentStyle={{
            backgroundColor: "#0D1833",
            borderColor: "#1E3A6E",
            borderRadius: "12px",
            color: "#F8FAFC",
          }}
        />
      </RadarChart>
    </ResponsiveContainer>
  );
}

export function SkillDonutChart({ overallScore = 0 }) {
  const pct = Math.max(0, Math.min(100, overallScore));
  const data = [
    { name: "Proficiency", value: pct },
    { name: "Remaining", value: 100 - pct },
  ];

  return (
    <div className="relative w-40 h-40 mx-auto">
      <ResponsiveContainer width="100%" height="100%">
        <PieChart>
          <Pie
            data={data}
            innerRadius={52}
            outerRadius={68}
            startAngle={90}
            endAngle={-270}
            dataKey="value"
            stroke="none"
          >
            <Cell fill="#06B6D4" />
            <Cell fill="#122144" />
          </Pie>
        </PieChart>
      </ResponsiveContainer>
      <div className="absolute inset-0 flex flex-col items-center justify-center pointer-events-none">
        <span className="text-2xl font-bold text-white">{pct}%</span>
        <span className="text-[11px] text-slate-400">Skill Score</span>
      </div>
    </div>
  );
}

export function GapComparisonChart({ gaps = [] }) {
  const data = gaps.slice(0, 7).map((g) => ({
    name: g.skill_name.length > 15 ? `${g.skill_name.slice(0, 13)}…` : g.skill_name,
    Current: g.current_score,
    Required: g.required_score,
  }));

  if (!data.length) {
    return (
      <div className="h-64 flex items-center justify-center text-sm text-slate-400">
        Select a target career to compare your current vs. required skills.
      </div>
    );
  }

  return (
    <ResponsiveContainer width="100%" height={280}>
      <BarChart data={data} margin={{ top: 10, right: 16, left: -12, bottom: 10 }}>
        <CartesianGrid strokeDasharray="3 3" stroke="#1E293B" />
        <XAxis dataKey="name" tick={{ fill: "#CBD5E1", fontSize: 11 }} />
        <YAxis domain={[0, 100]} tick={{ fill: "#94A3B8", fontSize: 11 }} />
        <Tooltip
          contentStyle={{
            backgroundColor: "#0D1833",
            borderColor: "#1E3A6E",
            borderRadius: "12px",
            color: "#F8FAFC",
          }}
        />
        <Bar dataKey="Current" fill="#06B6D4" radius={[6, 6, 0, 0]} />
        <Bar dataKey="Required" fill="#6366F1" radius={[6, 6, 0, 0]} />
      </BarChart>
    </ResponsiveContainer>
  );
}

export function ProgressTrendChart({ data = [], loading = false }) {
  if (loading) {
    return (
      <div className="h-60 flex items-center justify-center text-sm text-slate-400">
        Loading progress trend...
      </div>
    );
  }

  if (!data.length) {
    return (
      <div className="h-56 flex items-center justify-center text-sm text-slate-400 text-center px-4">
        Complete assessments or learning goals to visualize your progress trend.
      </div>
    );
  }

  const hasAssessmentSeries = data.some((d) => d.assessment_score !== null && d.assessment_score !== undefined);
  const hasGoalSeries = data.some((d) => d.goal_progress !== null && d.goal_progress !== undefined);
  const hasBenchmarkSeries = data.some((d) => d.benchmark !== null && d.benchmark !== undefined);

  return (
    <ResponsiveContainer width="100%" height={260}>
      <AreaChart data={data} margin={{ top: 12, right: 18, left: -12, bottom: 4 }}>
        <defs>
          <linearGradient id="assessGrad" x1="0" y1="0" x2="0" y2="1">
            <stop offset="5%" stopColor="#06B6D4" stopOpacity={0.42} />
            <stop offset="95%" stopColor="#06B6D4" stopOpacity={0.02} />
          </linearGradient>
          <linearGradient id="goalGrad" x1="0" y1="0" x2="0" y2="1">
            <stop offset="5%" stopColor="#EC4899" stopOpacity={0.35} />
            <stop offset="95%" stopColor="#8B5CF6" stopOpacity={0.02} />
          </linearGradient>
          <linearGradient id="benchGrad" x1="0" y1="0" x2="0" y2="1">
            <stop offset="5%" stopColor="#6366F1" stopOpacity={0.22} />
            <stop offset="95%" stopColor="#6366F1" stopOpacity={0.02} />
          </linearGradient>
        </defs>
        <CartesianGrid strokeDasharray="3 3" stroke="#1E293B" />
        <XAxis dataKey="label" tick={{ fill: "#CBD5E1", fontSize: 11 }} />
        <YAxis domain={[0, 100]} tick={{ fill: "#94A3B8", fontSize: 11 }} />
        <Tooltip
          contentStyle={{
            backgroundColor: "#0D1833",
            borderColor: "#4F46E5",
            borderRadius: "12px",
            color: "#F8FAFC",
          }}
        />
        <Legend wrapperStyle={{ fontSize: "12px", color: "#CBD5E1" }} />
        {hasAssessmentSeries && (
          <Area
            type="monotone"
            dataKey="assessment_score"
            name="Assessment Score %"
            stroke="#06B6D4"
            strokeWidth={2.5}
            connectNulls
            dot={{ r: 4, fill: "#06B6D4", stroke: "#FFFFFF", strokeWidth: 1.5 }}
            activeDot={{ r: 6 }}
            fillOpacity={1}
            fill="url(#assessGrad)"
          />
        )}
        {hasGoalSeries && (
          <Area
            type="monotone"
            dataKey="goal_progress"
            name="Goal Progress %"
            stroke="#EC4899"
            strokeWidth={2.5}
            connectNulls
            dot={{ r: 4, fill: "#EC4899", stroke: "#FFFFFF", strokeWidth: 1.5 }}
            activeDot={{ r: 6 }}
            fillOpacity={1}
            fill="url(#goalGrad)"
          />
        )}
        {!hasAssessmentSeries && !hasGoalSeries && (
          <Area
            type="monotone"
            dataKey="score"
            name="Progress %"
            stroke="#06B6D4"
            strokeWidth={2.5}
            dot={{ r: 4, fill: "#06B6D4", stroke: "#FFFFFF", strokeWidth: 1.5 }}
            activeDot={{ r: 6 }}
            fillOpacity={1}
            fill="url(#assessGrad)"
          />
        )}
        {hasBenchmarkSeries && (
          <Area
            type="monotone"
            dataKey="benchmark"
            name="Target Benchmark %"
            stroke="#8B5CF6"
            strokeWidth={1.75}
            strokeDasharray="5 4"
            dot={false}
            fillOpacity={1}
            fill="url(#benchGrad)"
          />
        )}
      </AreaChart>
    </ResponsiveContainer>
  );
}

const SCORE_PIE_COLORS = [
  "#06B6D4",
  "#6366F1",
  "#EC4899",
  "#10B981",
  "#F59E0B",
  "#8B5CF6",
  "#38BDF8",
  "#F43F5E",
];

function AssessmentPieTooltip({ active, payload }) {
  if (!active || !payload?.length) return null;
  const item = payload[0]?.payload;
  if (!item) return null;

  return (
    <div className="rounded-xl border border-indigo-500/50 bg-[#0D1833] px-3 py-2 text-xs text-slate-100 shadow-lg">
      <p className="font-semibold text-white">{item.label}</p>
      {item.title && item.title !== item.label && (
        <p className="text-slate-400 mt-0.5">{item.title}</p>
      )}
      <p className="mt-1 text-cyan-300 font-semibold">Score: {item.score}%</p>
      {item.date && <p className="text-slate-400 mt-0.5">{item.date}</p>}
    </div>
  );
}

export function AssessmentScorePieChart({ data = [] }) {
  if (!data.length) {
    return (
      <div className="h-56 flex items-center justify-center text-sm text-slate-400 text-center px-4">
        Complete assessments to visualize your score breakdown.
      </div>
    );
  }

  const totalScore = data.reduce((sum, item) => sum + Math.max(Number(item.score) || 0, 0), 0);
  const chartData = data.map((item, idx) => {
    const numericScore = Math.max(Number(item.score) || 0, 0);
    return {
      ...item,
      score: numericScore,
      displayValue: totalScore > 0 ? numericScore : 1,
      color: SCORE_PIE_COLORS[idx % SCORE_PIE_COLORS.length],
    };
  });

  return (
    <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-center">
      <div className="lg:col-span-6">
        <ResponsiveContainer width="100%" height={270}>
          <PieChart>
            <Pie
              data={chartData}
              dataKey="displayValue"
              nameKey="label"
              cx="50%"
              cy="50%"
              outerRadius={105}
              stroke="#0B132B"
              strokeWidth={2}
              labelLine={false}
              label={({ cx, cy, midAngle, innerRadius, outerRadius, percent, payload }) => {
                if (percent < 0.08) return null;
                const RADIAN = Math.PI / 180;
                const radius = innerRadius + (outerRadius - innerRadius) * 0.62;
                const x = cx + radius * Math.cos(-midAngle * RADIAN);
                const y = cy + radius * Math.sin(-midAngle * RADIAN);
                return (
                  <text
                    x={x}
                    y={y}
                    fill="#FFFFFF"
                    textAnchor="middle"
                    dominantBaseline="central"
                    fontSize={11}
                    fontWeight={600}
                  >
                    {`${payload.score}%`}
                  </text>
                );
              }}
            >
              {chartData.map((entry, idx) => (
                <Cell key={`${entry.label}-${idx}`} fill={entry.color} />
              ))}
            </Pie>
            <Tooltip content={<AssessmentPieTooltip />} />
          </PieChart>
        </ResponsiveContainer>
      </div>

      <div className="lg:col-span-6 space-y-2 max-h-64 overflow-y-auto pr-1">
        {chartData.map((item, idx) => (
          <div
            key={`${item.label}-${idx}`}
            className="flex items-center justify-between gap-3 rounded-xl border border-slate-800/80 bg-slate-900/50 px-3 py-2"
          >
            <div className="flex items-center gap-2.5 min-w-0">
              <span
                className="w-3 h-3 rounded-full shrink-0"
                style={{ backgroundColor: item.color }}
              />
              <div className="min-w-0">
                <p className="text-xs font-medium text-white truncate">{item.label}</p>
                {(item.title || item.date) && (
                  <p className="text-[11px] text-slate-400 truncate">
                    {[item.title, item.date].filter(Boolean).join(" • ")}
                  </p>
                )}
              </div>
            </div>
            <span className="text-xs font-semibold text-cyan-300 shrink-0">{item.score}%</span>
          </div>
        ))}
      </div>
    </div>
  );
}
