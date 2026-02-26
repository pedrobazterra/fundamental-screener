/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        bg: '#0f1117',
        surface: '#1a1d2e',
        accent: '#3b82f6',
        positive: '#22c55e',
        negative: '#ef4444',
        neutral: '#eab308',
        'text-primary': '#f1f5f9',
        'text-secondary': '#94a3b8',
        border: '#2d3748',
      },
      fontFamily: {
        sans: ['Inter', 'system-ui', 'sans-serif'],
      },
    },
  },
  plugins: [],
}
