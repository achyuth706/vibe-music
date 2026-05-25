/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,jsx}'],
  theme: {
    extend: {
      colors: {
        // Background layers — near-black with a warm, slightly purple undertone
        night:   '#0c0a10',  // page base
        studio:  '#1a1720',  // surface / cards
        lifted:  '#242030',  // elevated / hover states

        // Accent palette
        gold:     '#f4a443', // warm amber/gold
        electric: '#9b6dff', // soft electric violet

        // Text scale
        cream:  '#f0ead6',   // primary text
        silver: '#b8b0c8',   // secondary text
        faint:  '#6b6478',   // muted / placeholder
      },
      fontFamily: {
        display: ['"Fraunces"', 'Georgia', 'serif'],
        body:    ['"IBM Plex Sans"', 'system-ui', 'sans-serif'],
      },
      keyframes: {
        'fade-up': {
          from: { opacity: '0', transform: 'translateY(16px)' },
          to:   { opacity: '1', transform: 'translateY(0)' },
        },
        'pulse-ring': {
          '0%, 100%': { opacity: '0.6', transform: 'scale(1)' },
          '50%':       { opacity: '1',   transform: 'scale(1.02)' },
        },
      },
      animation: {
        'fade-up':    'fade-up 0.5s ease forwards',
        'pulse-ring': 'pulse-ring 2s ease-in-out infinite',
      },
    },
  },
  plugins: [],
}

