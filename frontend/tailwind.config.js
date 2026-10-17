/** @type {import('tailwindcss').Config} */
export default {
  darkMode: 'class',
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        // BugLens design system
        bg: {
          base: '#060a0a',
          surface: '#0a1010',
          elevated: '#0f1818',
          card: '#111c1c',
          hover: '#162020',
        },
        accent: {
          green: '#00ff88',
          'green-dim': '#00cc6a',
          'green-muted': '#00553a',
          'green-glow': 'rgba(0,255,136,0.15)',
          'green-border': 'rgba(0,255,136,0.25)',
        },
        border: {
          DEFAULT: '#1a2a2a',
          subtle: '#121e1e',
          bright: '#00ff88',
          muted: '#152020',
        },
        text: {
          primary: '#e8f0f0',
          secondary: '#8aacac',
          muted: '#4a6666',
          accent: '#00ff88',
          dim: '#2a4040',
        },
        severity: {
          critical: '#ff3b3b',
          high: '#ff8c42',
          medium: '#ffd60a',
          low: '#00b4d8',
          info: '#8aacac',
        },
        status: {
          pending: '#4a6666',
          running: '#00b4d8',
          completed: '#00ff88',
          failed: '#ff3b3b',
          blocked: '#ff8c42',
          needs_review: '#ffd60a',
        }
      },
      fontFamily: {
        sans: ['Inter', 'system-ui', 'sans-serif'],
        mono: ['JetBrains Mono', 'Fira Code', 'monospace'],
        headline: ['"Space Grotesk"', 'Inter', 'system-ui', 'sans-serif'],
        body: ['Inter', 'system-ui', 'sans-serif'],
      },
      boxShadow: {
        'glow-green': '0 0 20px rgba(0,255,136,0.3)',
        'glow-green-sm': '0 0 10px rgba(0,255,136,0.2)',
        'card': '0 1px 3px rgba(0,0,0,0.5)',
        'card-hover': '0 4px 16px rgba(0,0,0,0.6)',
        'brutal': '4px 4px 0px #000000',
        'brutal-sm': '2px 2px 0px #000000',
        'brutal-lg': '6px 6px 0px #000000',
      },
      animation: {
        'pulse-slow': 'pulse 3s cubic-bezier(0.4, 0, 0.6, 1) infinite',
        'spin-slow': 'spin 2s linear infinite',
        'fade-in': 'fadeIn 0.3s ease-out',
        'slide-in': 'slideIn 0.3s ease-out',
      },
      keyframes: {
        fadeIn: {
          '0%': { opacity: '0', transform: 'translateY(4px)' },
          '100%': { opacity: '1', transform: 'translateY(0)' },
        },
        slideIn: {
          '0%': { opacity: '0', transform: 'translateX(-8px)' },
          '100%': { opacity: '1', transform: 'translateX(0)' },
        },
      },
      backgroundImage: {
        'grid-pattern': 'radial-gradient(circle, #1a2a2a 1px, transparent 1px)',
        'gradient-radial': 'radial-gradient(var(--tw-gradient-stops))',
      },
      backgroundSize: {
        'grid': '32px 32px',
      }
    },
  },
  plugins: [],
}
