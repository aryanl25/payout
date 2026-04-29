import type { Config } from "tailwindcss";

const config: Config = {
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        canvas: "#f6f7f4",
        panel: "#ffffff",
        panelMuted: "#f0f4ef",
        line: "#d9ded7",
        ink: "#20251f",
        inkMuted: "#66705f",
        positive: "#177245",
        caution: "#aa6b00",
        negative: "#b42318",
        accent: "#246bfe"
      },
      boxShadow: {
        panel: "0 12px 30px rgba(28, 36, 24, 0.08)"
      }
    }
  },
  plugins: []
};

export default config;
