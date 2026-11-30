/** @type {import('tailwindcss').Config} */
module.exports = {
  darkMode: ["class"],
  content: [
    "./src/pages/**/*.{js,ts,jsx,tsx,mdx}",
    "./src/components/**/*.{js,ts,jsx,tsx,mdx}",
    "./src/app/**/*.{js,ts,jsx,tsx,mdx}",
  ],
  theme: {
    extend: {
      colors: {
        background: "#080C16",
        foreground: "#F1F5F9",
        navy: {
          950: "#060A13",
          900: "#080C16",
          850: "#0D1322",
          800: "#121A2D",
          700: "#18233C",
          600: "#223152",
        },
        panel: {
          DEFAULT: "#0D1322",
          header: "#121A2D",
          border: "#1E293B",
          hover: "#172138",
        },
        terminal: {
          accent: "#6366F1", // Institutional Violet
          blue: "#38BDF8",   // Electric Cyan
          emerald: "#10B981",// Upward / Opportunity
          ruby: "#EF4444",   // Downward / Loss
          amber: "#F59E0B",  // Warning / Attention
          muted: "#64748B",  // Secondary labels
          border: "#1E2A42",
        }
      },
      fontFamily: {
        sans: ["var(--font-inter)", "Segoe UI", "sans-serif"],
        mono: ["var(--font-jetbrains)", "Courier New", "monospace"],
      },
      boxShadow: {
        terminal: "0 4px 20px -2px rgba(0, 0, 0, 0.5), 0 0 0 1px rgba(255, 255, 255, 0.05)",
        glow: "0 0 15px -3px rgba(99, 102, 241, 0.25)",
      }
    },
  },
  plugins: [],
};
