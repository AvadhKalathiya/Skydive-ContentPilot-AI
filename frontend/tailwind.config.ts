import type { Config } from "tailwindcss";

const config: Config = {
  content: [
    "./src/pages/**/*.{js,ts,jsx,tsx,mdx}",
    "./src/components/**/*.{js,ts,jsx,tsx,mdx}",
    "./src/app/**/*.{js,ts,jsx,tsx,mdx}",
  ],
  theme: {
    extend: {
      colors: {
        canvas: "#F7F9FC",
        surface: "#FFFFFF",
        ink: "#172033",
        slate: "#64748B",
        borderLight: "#E2E8F0",
        brandBlue: "#2563EB",
        brandBlueHover: "#1D4ED8",
        brandBlueSoft: "#EFF6FF",
      },
    },
  },
  plugins: [],
};

export default config;
