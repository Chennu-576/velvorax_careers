/** @type {import('tailwindcss').Config} */
module.exports = {
  content: [
    "./app/**/*.{js,ts,jsx,tsx,mdx}",
    "./pages/**/*.{js,ts,jsx,tsx,mdx}",
    "./components/**/*.{js,ts,jsx,tsx,mdx}",
  ],
  theme: {
    extend: {
      colors: {
        brand: {
          yellow: "#FACC15",
          yellowHover: "#EAB308",
          gold: "#FFD700",
          goldHover: "#E5C100",
          deepNavy: "#0E1726",
          secondaryNavy: "#101B2D",
          corpBlue: "#24466F",
          // Dark Theme Surfaces
          darkBg: "#030308",
          darkAlt: "#0A0A0A",
          darkSurface: "#0D1016",
          darkCard: "#0D1016",
          darkCardHover: "#131822",
          darkBorder: "rgba(255, 255, 255, 0.08)",
          darkBorderHover: "rgba(250, 204, 21, 0.3)",
          textLight: "#F8FAFC",
          textMuted: "#94A3B8",
          textDim: "#64748B",
          // Legacy mappings for backward compatibility
          softBg: "#0A0A0A",
          surface: "#0D1016",
          textPrimary: "#F8FAFC",
          textSecondary: "#94A3B8",
          border: "rgba(255, 255, 255, 0.08)",
          success: "#16A34A",
          error: "#DC2626",
          warning: "#D97706"
        }
      },
      fontFamily: {
        sans: ["Inter", "Plus Jakarta Sans", "Manrope", "system-ui", "sans-serif"]
      }
    },
  },
  plugins: [],
}
