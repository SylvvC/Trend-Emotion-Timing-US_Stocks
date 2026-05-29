/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,ts,jsx,tsx}'],
  theme: {
    extend: {
      colors: {
        uptrend: '#16a34a',
        downtrend: '#dc2626',
        neutral: '#6b7280',
        timing: '#ca8a04',
      },
    },
  },
  plugins: [],
}
