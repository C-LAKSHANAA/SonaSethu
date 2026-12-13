import type { Config } from "tailwindcss";

const config: Config = {
  content: ["./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        ink: "#1a1a1a",
        gold: { 50: "#fdf8e7", 100: "#f9edc2", 600: "#9a6b00", 700: "#7a5400" },
      },
      minHeight: { tap: "48px" },
      minWidth: { tap: "48px" },
    },
  },
  plugins: [],
};
export default config;
