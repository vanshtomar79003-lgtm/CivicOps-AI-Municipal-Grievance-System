/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,jsx}"],
  theme: {
    extend: {
      colors: {
        civic: {
          navy: "#0F2942",
          blue: "#1D4E89",
          teal: "#0D9488",
          mint: "#CCFBF1",
          amber: "#D97706",
          crimson: "#DC2626",
          surface: "#F4F7FA",
        },
      },
      fontFamily: {
        sans: ['"Plus Jakarta Sans"', 'Inter', 'system-ui', 'sans-serif'],
      },
    },
  },
  plugins: [],
}
