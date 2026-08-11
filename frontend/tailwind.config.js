/** @type {import('tailwindcss').Config} */
module.exports = {
  content: ['./index.html', './src/**/*.{ts,tsx}'],
  theme: {
    extend: {
      colors: {
        sidebar: '#171717',
      },
      keyframes: {
        'pulse-ring': {
          '0%':   { transform: 'scale(1)',   opacity: '0.45' },
          '100%': { transform: 'scale(2.4)', opacity: '0' },
        },
        'mic-pulse': {
          '0%, 100%': { transform: 'scale(1)',    opacity: '1' },
          '50%':      { transform: 'scale(1.35)', opacity: '0.65' },
        },
        blink: {
          '0%, 100%': { opacity: '1' },
          '50%': { opacity: '0' },
        },
        'fade-in': {
          from: { opacity: '0', transform: 'translateY(4px)' },
          to:   { opacity: '1', transform: 'translateY(0)' },
        },
      },
      animation: {
        'pulse-ring': 'pulse-ring 1.8s ease-out infinite',
        'mic-pulse':  'mic-pulse 1.6s ease-in-out infinite',
        blink:        'blink 0.8s step-end infinite',
        'fade-in':    'fade-in 0.15s ease-out',
      },
    },
  },
  plugins: [],
}
