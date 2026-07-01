/** @type {import('tailwindcss').Config} */
module.exports = {
  content: [
    './app/**/*.{js,ts,jsx,tsx}',
    './components/**/*.{js,ts,jsx,tsx}',
    './lib/**/*.{js,ts,jsx,tsx}',
  ],
  theme: {
    extend: {
      colors: {
        bg: '#0A0A0F',
        card: 'rgba(255,255,255,0.04)',
        accent: '#6C63FF',
        success: '#00D2A0',
        'text-primary': '#F0F0F5',
        'text-secondary': '#8A8A9A',
      },
    },
  },
  plugins: [],
}
