import type { Config } from "tailwindcss";



const config: Config = {

  darkMode: "class",

  content: ["./src/**/*.{js,ts,jsx,tsx,mdx}"],

  theme: {

    extend: {

      colors: {

        // Premium dark fintech palette

        surface: {

          DEFAULT: "#0a0e1a",

          raised: "#111827",

          overlay: "#1a2236",

          subtle: "#1e293b",

        },

        accent: {

          DEFAULT: "#6366f1",

          hover: "#818cf8",

          muted: "#4f46e5",

          subtle: "rgba(99, 102, 241, 0.1)",

        },

        success: {

          DEFAULT: "#10b981",

          muted: "#059669",

          subtle: "rgba(16, 185, 129, 0.1)",

        },

        danger: {

          DEFAULT: "#ef4444",

          muted: "#dc2626",

          subtle: "rgba(239, 68, 68, 0.1)",

        },

        warning: {

          DEFAULT: "#f59e0b",

          muted: "#d97706",

          subtle: "rgba(245, 158, 11, 0.1)",

        },

        neutral: {

          50: "#f8fafc",

          100: "#f1f5f9",

          200: "#e2e8f0",

          300: "#cbd5e1",

          400: "#94a3b8",

          500: "#64748b",

          600: "#475569",

          700: "#334155",

          800: "#1e293b",

          900: "#0f172a",

          950: "#020617",

        },

      },

      fontFamily: {

        sans: [

          "Inter",

          "-apple-system",

          "BlinkMacSystemFont",

          "system-ui",

          "sans-serif",

        ],

        mono: ["JetBrains Mono", "SF Mono", "Fira Code", "monospace"],

        display: ["Cal Sans", "Inter", "sans-serif"],

      },

      fontSize: {

        "2xs": ["0.625rem", { lineHeight: "0.875rem" }],

      },

      borderRadius: {

        "4xl": "2rem",

      },

      backgroundImage: {

        "gradient-radial": "radial-gradient(var(--tw-gradient-stops))",

        "hero-glow":

          "radial-gradient(ellipse 80% 50% at 50% -20%, rgba(99, 102, 241, 0.15), transparent)",

        "card-shine":

          "linear-gradient(115deg, transparent 0%, transparent 40%, rgba(255,255,255,0.03) 50%, transparent 60%, transparent 100%)",

      },

      boxShadow: {

        glow: "0 0 20px rgba(99, 102, 241, 0.15)",

        "glow-lg": "0 0 40px rgba(99, 102, 241, 0.2)",

        "inner-glow": "inset 0 1px 0 0 rgba(255, 255, 255, 0.05)",

      },

      animation: {

        "fade-in": "fadeIn 0.5s ease-out",

        "slide-up": "slideUp 0.5s ease-out",

        "slide-down": "slideDown 0.3s ease-out",

        shimmer: "shimmer 2s infinite linear",

        "pulse-slow": "pulse 3s infinite",

        "gradient-x": "gradientX 3s ease infinite",

        float: "float 6s ease-in-out infinite",

      },

      keyframes: {

        fadeIn: {

          "0%": { opacity: "0" },

          "100%": { opacity: "1" },

        },

        slideUp: {

          "0%": { opacity: "0", transform: "translateY(10px)" },

          "100%": { opacity: "1", transform: "translateY(0)" },

        },

        slideDown: {

          "0%": { opacity: "0", transform: "translateY(-10px)" },

          "100%": { opacity: "1", transform: "translateY(0)" },

        },

        shimmer: {

          "0%": { backgroundPosition: "-200% 0" },

          "100%": { backgroundPosition: "200% 0" },

        },

        gradientX: {

          "0%, 100%": { backgroundPosition: "0% 50%" },

          "50%": { backgroundPosition: "100% 50%" },

        },

        float: {

          "0%, 100%": { transform: "translateY(0px)" },

          "50%": { transform: "translateY(-10px)" },

        },

      },

    },

  },

  plugins: [],

};



export default config;


