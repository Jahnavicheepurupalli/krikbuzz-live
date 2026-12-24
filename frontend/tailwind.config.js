/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,jsx}"],
  theme: {
    extend: {
      colors: {
        navy: {
          950: "#070d19",
          900: "#0b1426",
          800: "#111f38",
          700: "#1a2d4f",
        },
        pitch: {
          500: "#10b981",
          400: "#34d399",
          600: "#059669",
        },
      },
    },
  },
  plugins: [],
};
