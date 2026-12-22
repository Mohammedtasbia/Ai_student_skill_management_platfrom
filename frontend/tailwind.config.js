/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,jsx,ts,tsx}"],
  theme: {
    extend: {
      colors: {
        navy: {
          950: "#050B18",
          900: "#081126",
          850: "#0D1833",
          800: "#122144",
          700: "#1A2E5C",
        },
        electric: {
          400: "#38BDF8",
          500: "#2563EB",
          600: "#1D4ED8",
        },
        cyanGlow: "#06B6D4",
      },
      fontFamily: {
        sans: ["Inter", "system-ui", "-apple-system", "sans-serif"],
      },
      boxShadow: {
        glow: "0 0 28px rgba(37, 99, 235, 0.25)",
        cyanGlow: "0 0 24px rgba(6, 182, 212, 0.2)",
      },
    },
  },
  plugins: [],
};
