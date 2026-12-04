export default {
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: { extend: {
    fontFamily: { mono: ["JetBrains Mono", "ui-monospace", "monospace"], sans: ["Inter", "system-ui", "sans-serif"] },
    colors: { ink: "#06080c", amber: { DEFAULT: "#ffb000" }, cyan2: "#22d3ee", up: "#34d399", dn: "#f87171", vio: "#a78bfa" },
  } },
};
