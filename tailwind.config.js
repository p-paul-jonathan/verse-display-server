/** @type {import('tailwindcss').Config} */
module.exports = {
  content: ['./templates/**/*.html', './static/*.js'],
  darkMode: 'class',
  theme: {
    extend: {
      fontFamily: {inter: ['Inter', 'system-ui', 'sans-serif']},
      colors: {
        brand: '#9333EA',
        page: {DEFAULT: '#ECEDF0', dark: '#18202F'},
        card: {dark: '#111827'},
        tile: {DEFAULT: '#FAF5FF', dark: '#261844'},
        field: {dark: '#1F2937'},
      },
      boxShadow: {
        drop: '4px 4px 4px rgba(0, 0, 0, 0.25)',
        inset: 'inset 4px 4px 4px rgba(0, 0, 0, 0.25)',
      },
    },
  },
};
