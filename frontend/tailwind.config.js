/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,jsx,ts,tsx}'],
  theme: {
    extend: {
      colors: {
        forest: {
          50: '#f1f8f4',
          100: '#dcefe3',
          200: '#bcdfc9',
          300: '#8ec7a5',
          400: '#5ba77c',
          500: '#37895c',
          600: '#256c46',
          700: '#1d5638',
          800: '#19452f',
          900: '#143927',
          950: '#0a2016',
        },
        leaf: {
          50: '#f4faeb',
          100: '#e6f4d3',
          200: '#cee9ac',
          300: '#add87b',
          400: '#8bc34a',
          500: '#6ea832',
          600: '#548523',
        },
        cream: {
          50: '#fdfcf8',
          100: '#f9f6ee',
          200: '#f2ecda',
          300: '#e6dcbe',
        },
      },
      fontFamily: {
        sans: ['Inter', 'Noto Sans Kannada', 'Noto Sans Devanagari', 'system-ui', 'sans-serif'],
      },
    },
  },
  plugins: [],
};
