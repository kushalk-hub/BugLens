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
        // Bauhaus light system (Stitch source of truth)
        bg: {
          base: '#f5f0e8',
          surface: '#ffffff',
          elevated: '#eee9e0',
          card: '#ffffff',
          hover: '#e8e3da',
        },
        ink: {
          DEFAULT: '#1a1a1a',
          muted: '#4f4f4f',
          faint: '#5f5f5f',
        },
        accent: {
          yellow: '#ffcc00',
          'yellow-hover': '#ffd633',
          'yellow-active': '#e6b800',
          'yellow-soft': '#fff6d6',
          red: '#b83227',
          'red-bright': '#e63b2e',
          'red-soft': '#fbeceb',
          blue: '#0055ff',
          green: '#0f7a58',
          'green-bright': '#10b981',
          'green-soft': '#e6f4ee',
        },
        border: {
          DEFAULT: '#1a1a1a',
          subtle: '#d0cbc3',
          bright: '#1a1a1a',
          muted: '#e8e3da',
        },
        text: {
          primary: '#1a1a1a',
          secondary: '#4a4a4a',
          muted: '#4f4f4f',
          accent: '#0055ff',
          dim: '#5f5f5f',
        },
        // Legacy names remapped onto the light system (removed as pages are rebuilt)
        severity: {
          critical: '#cc0000',
          high: '#e63b2e',
          medium: '#ffcc00',
          low: '#0055ff',
          info: '#4a4a4a',
        },
        status: {
          pending: '#6b6b6b',
          running: '#0055ff',
          completed: '#10b981',
          failed: '#e63b2e',
          blocked: '#e63b2e',
          needs_review: '#ffcc00',
        },
        surface: {
          DEFAULT: '#f5f0e8',
          bright: '#faf7f2',
          container: '#eee9e0',
          high: '#e8e3da',
          highest: '#e2ddd4',
          low: '#f2ede5',
          lowest: '#ffffff',
        },
        outline: {
          DEFAULT: '#1a1a1a',
          variant: '#d0cbc3',
        },
      },
      fontFamily: {
        sans: ['Inter', 'system-ui', 'sans-serif'],
        headline: ['Space Grotesk', 'Inter', 'sans-serif'],
        display: ['Space Grotesk', 'Inter', 'sans-serif'],
        body: ['Inter', 'system-ui', 'sans-serif'],
        mono: ['JetBrains Mono', 'Fira Code', 'monospace'],
      },
      boxShadow: {
        'brutal-sm': '2px 2px 0px #1a1a1a',
        'brutal': '3px 3px 0px #1a1a1a',
        'brutal-lg': '5px 5px 0px #1a1a1a',
        'brutal-xl': '6px 6px 0px #1a1a1a',
        'card': '3px 3px 0px #1a1a1a',
        'card-hover': '5px 5px 0px #1a1a1a',
        'soft': '0 1px 2px rgba(26, 26, 26, 0.06), 0 4px 12px rgba(26, 26, 26, 0.04)',
        'soft-lg': '0 2px 6px rgba(26, 26, 26, 0.06), 0 12px 28px rgba(26, 26, 26, 0.07)',
      },
      borderRadius: {
        DEFAULT: '2px',
        sm: '2px',
        md: '4px',
        lg: '4px',
        xl: '6px',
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
        'grid-pattern': 'radial-gradient(#1a1a1a 1px, transparent 1px)',
        'gradient-radial': 'radial-gradient(var(--tw-gradient-stops))',
      },
      backgroundSize: {
        'grid': '28px 28px',
      }
    },
  },
  plugins: [],
}
