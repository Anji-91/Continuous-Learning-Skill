/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        dark: '#0a0a0a',
        'dark-surface': '#171717',
        'dark-border': '#262626',
        accent: '#3b82f6',
      }
    },
  },
  plugins: [],
}
