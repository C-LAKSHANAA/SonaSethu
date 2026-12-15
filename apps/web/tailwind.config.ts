import type { Config } from "tailwindcss";

/**
 * SonaSetu design tokens.
 *   bahi     the red cloth of the old bahi-khata account book: brand, primary actions
 *   sona     gold: signatures, locked records, the streak on the touchstone
 *   kasauti  the black touchstone: text and the one dark surface
 *   paper    cool ledger paper: page background
 *   pakka    "confirmed" green: matched and locked
 * `gold` is kept as an alias of sona so older screens pick up the new palette.
 */
const sona = { 50: "#FBF6EA", 100: "#F4E7C6", 200: "#E8CF8F", 300: "#D9B460", 400: "#C99C3E", 500: "#B8862B", 600: "#9A6E1F", 700: "#7A5617", 800: "#5C4011", 900: "#3D2B0B" };

const config: Config = {
  content: ["./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        ink: "#22302C",
        kasauti: { 600: "#34433F", 700: "#2A3834", 800: "#22302C", 900: "#18221F" },
        bahi: { 50: "#FBEDEB", 100: "#F5D3CF", 500: "#B0342B", 600: "#9E2720", 700: "#8C1D18", 800: "#6E1612", 900: "#4F0F0C" },
        sona,
        gold: sona,
        paper: { DEFAULT: "#F3F5F4", deep: "#E6EBE9", line: "#D5DDDA" },
        pakka: { 50: "#E9F5EE", 600: "#1E7A4F", 700: "#17603E" },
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
        lift: "0 1px 0 rgba(34,48,44,0.04), 0 8px 24px -12px rgba(34,48,44,0.18)",
        seal: "0 0 0 3px #FBF6EA, 0 0 0 4px #B8862B",
      },
      keyframes: {
        streak: { "0%": { transform: "scaleX(0)" }, "100%": { transform: "scaleX(1)" } },
        settle: { "0%": { opacity: "0", transform: "translateY(6px)" }, "100%": { opacity: "1", transform: "none" } },
      },
      animation: {
        streak: "streak 900ms cubic-bezier(.2,.7,.2,1) both",
        settle: "settle 500ms ease-out both",
      },
    },
  },
  plugins: [],
};
export default config;
