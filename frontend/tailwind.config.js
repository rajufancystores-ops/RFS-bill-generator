/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,ts,jsx,tsx}'],
  theme: {
    extend: {
      colors: {
        ivory: '#FDF9F0',
        beige: '#F9F1DF',
        charcoal: '#1D1D1D',
        gold: {
          DEFAULT: '#C99E38',
          light: '#E3C778',
          dark: '#9D7824',
        },
      },
      fontFamily: {
        serifDisplay: ['"Playfair Display"', 'Georgia', 'serif'],
        serifBody: ['"Noto Serif"', 'Georgia', 'serif'],
        sansBody: ['"Noto Sans"', 'system-ui', 'sans-serif'],
      },
    },
  },
  plugins: [],
}
