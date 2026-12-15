import type { Config } from "tailwindcss";

/**
 * SonaSetu design tokens — Warm Beige & Deep Chocolate Brown palette.
 *   paper    warm ivory / off-white & soft beige surfaces (#F7F3EB, #EFE6D8, #E4D5C1)
 *   ink      dark warm espresso-brown for crisp readable text (#3F3026)
 *   kasauti  warm taupe & espresso neutrals
 *   bahi     deep chocolate brown for primary actions, headings & accents (#634832)
 *   sona     muted antique gold / warm sand for highlights & signatures (#C5AD91, #8B7055)
 *   pakka    muted sage-forest green for confirmed & matched states
 *   gold     alias of sona so all existing screens inherit the cohesive palette
 */
const sona = {
  50: "#FAF5EC",
  100: "#F2E6D2",
  200: "#E4D0B1",
  300: "#C5AD91",
  400: "#A88B6A",
  500: "#8B7055",
  600: "#735A42",
  700: "#5C4733",
  800: "#463525",
  900: "#33261A",
};

const config: Config = {
  content: ["./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        ink: "#3F3026",
        kasauti: {
          500: "#8B7055",
          600: "#6B5440",
          700: "#523F30",
          800: "#3F3026",
          900: "#2C2018",
        },
        bahi: {
          50: "#F5ECE4",
          100: "#E8D6C5",
          500: "#8B7055",
          600: "#75583F",
          700: "#634832",
          800: "#4F3826",
          900: "#3B291B",
        },
        sona,
        gold: sona,
        paper: {
          DEFAULT: "#F7F3EB",
          card: "#FCF9F3",
          deep: "#EFE6D8",
          sand: "#E4D5C1",
          line: "#DFD1BD",
        },
        pakka: {
          50: "#ECF3ED",
          600: "#3B6E4C",
          700: "#2D563B",
        },
        terracotta: {
          50: "#F9ECE8",
          500: "#A64B3A",
          700: "#8A3829",
          800: "#6B2A1E",
        },
      },
      fontFamily: {
        sans: ["Hind", "Hind Mysuru", "system-ui", "-apple-system", "Segoe UI", "Roboto", "Noto Sans", "sans-serif"],
        display: ["Tiro Devanagari Hindi", "Tiro Kannada", "Georgia", "serif"],
        // weights and money: the body face with tabular figures reads better than a code font
        mono: ["Hind", "Hind Mysuru", "system-ui", "sans-serif"],
      },
      minHeight: { tap: "48px" },
      minWidth: { tap: "48px" },
      boxShadow: {
        lift: "0 1px 2px rgba(63,48,38,0.05), 0 10px 26px -14px rgba(63,48,38,0.16)",
        card: "0 1px 3px rgba(63,48,38,0.04), 0 6px 18px -10px rgba(63,48,38,0.10)",
        seal: "0 0 0 3px #FAF5EC, 0 0 0 4px #8B7055",
      },
      keyframes: {
        streak: { "0%": { transform: "scaleX(0)" }, "100%": { transform: "scaleX(1)" } },
        settle: { "0%": { opacity: "0", transform: "translateY(6px)" }, "100%": { opacity: "1", transform: "none" } },
        fadeIn: { "0%": { opacity: "0", transform: "translateY(4px)" }, "100%": { opacity: "1", transform: "none" } },
        modalIn: { "0%": { opacity: "0", transform: "scale(0.97) translateY(6px)" }, "100%": { opacity: "1", transform: "scale(1) translateY(0)" } },
      },
      animation: {
        streak: "streak 900ms cubic-bezier(.2,.7,.2,1) both",
        settle: "settle 450ms ease-out both",
        fadeIn: "fadeIn 280ms cubic-bezier(0.22, 1, 0.36, 1) both",
        modalIn: "modalIn 240ms cubic-bezier(0.22, 1, 0.36, 1) both",
      },
    },
  },
  plugins: [],
};
export default config;
