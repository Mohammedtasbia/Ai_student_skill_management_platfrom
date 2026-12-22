export function AIBackground() {
  return (
    <div
      aria-hidden="true"
      className="pointer-events-none fixed inset-0 overflow-hidden z-0"
    >
      {/* Colorful AI aura glows */}
      <div className="absolute -top-32 -left-24 w-[460px] h-[460px] rounded-full bg-electric-500/20 blur-[120px]" />
      <div className="absolute top-1/4 -right-24 w-[440px] h-[440px] rounded-full bg-purple-600/20 blur-[130px]" />
      <div className="absolute bottom-0 left-1/3 w-[420px] h-[360px] rounded-full bg-cyan-500/15 blur-[120px]" />
      <div className="absolute -bottom-24 right-1/4 w-[320px] h-[320px] rounded-full bg-emerald-500/10 blur-[110px]" />

      {/* Subtle AI neural network & circuit grid overlay */}
      <svg
        className="absolute inset-0 w-full h-full opacity-25"
        xmlns="http://www.w3.org/2000/svg"
      >
        <defs>
          <pattern
            id="ai-skill-grid"
            width="64"
            height="64"
            patternUnits="userSpaceOnUse"
          >
            <path
              d="M 64 0 L 0 0 0 64"
              fill="none"
              stroke="rgba(56, 189, 248, 0.14)"
              strokeWidth="0.75"
            />
            <circle cx="0" cy="0" r="1.6" fill="rgba(129, 140, 248, 0.45)" />
            <circle cx="32" cy="32" r="1.2" fill="rgba(6, 182, 212, 0.35)" />
          </pattern>
          <linearGradient id="neural-line" x1="0%" y1="0%" x2="100%" y2="100%">
            <stop offset="0%" stopColor="#38BDF8" stopOpacity="0.35" />
            <stop offset="50%" stopColor="#818CF8" stopOpacity="0.3" />
            <stop offset="100%" stopColor="#34D399" stopOpacity="0.25" />
          </linearGradient>
        </defs>
        <rect width="100%" height="100%" fill="url(#ai-skill-grid)" />
        {/* Neural connection arcs */}
        <path
          d="M 80 140 Q 340 40 620 190 T 1180 130"
          fill="none"
          stroke="url(#neural-line)"
          strokeWidth="1.4"
          strokeDasharray="6 6"
        />
        <path
          d="M 140 520 Q 480 390 790 540 T 1320 440"
          fill="none"
          stroke="url(#neural-line)"
          strokeWidth="1.2"
          strokeDasharray="4 8"
        />
        <circle cx="80" cy="140" r="4" fill="#38BDF8" opacity="0.5" />
        <circle cx="620" cy="190" r="4.5" fill="#A78BFA" opacity="0.55" />
        <circle cx="1180" cy="130" r="4" fill="#34D399" opacity="0.5" />
        <circle cx="480" cy="455" r="3.5" fill="#06B6D4" opacity="0.5" />
        <circle cx="790" cy="540" r="4" fill="#F59E0B" opacity="0.45" />
      </svg>
    </div>
  );
}
