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
        // BugLens Light Workspace Design System
        ws: {
          // Core surfaces
          bg: '#f8fafc',           // slate-50 - page background
          surface: '#ffffff',       // white - cards, panels
          elevated: '#f1f5f9',      // slate-100 - subtle elevation
          hover: '#e2e8f0',         // slate-200 - hover states

          // Borders
          border: '#e2e8f0',        // slate-200 - default borders
          'border-strong': '#cbd5e1', // slate-300 - emphasized borders
          'border-subtle': '#f1f5f9', // slate-100 - subtle dividers

          // Text
          'text-primary': '#0f172a',   // slate-900 - primary text
          'text-secondary': '#334155', // slate-700 - secondary text
          'text-muted': '#64748b',     // slate-500 - muted text
          'text-faint': '#94a3b8',     // slate-400 - faint text

          // Brand - Electric Cobalt
          cobalt: '#385bff',
          'cobalt-hover': '#2d4ae8',
          'cobalt-light': '#eef1ff',
          'cobalt-subtle': '#dbe4ff',

          // Accent - Glacier Cyan
          cyan: '#a9e8ff',
          'cyan-light': '#f0faff',

          // Accent - Restrained Lime
          lime: '#c8f36a',
          'lime-light': '#f5fcd9',

          // Status colors (for investigation status badges)
          status: {
            pending: '#64748b',     // slate-500
            running: '#385bff',     // cobalt
            completed: '#16a34a',   // green-600
            failed: '#dc2626',      // red-600
            blocked: '#ea580c',     // orange-600
            needs_review: '#ca8a04', // yellow-600
          },

          // Severity (for report badges)
          severity: {
            critical: '#dc2626',
            high: '#ea580c',
            medium: '#ca8a04',
            low: '#385bff',
            info: '#64748b',
          },
        },
      },
      fontFamily: {
        sans: ['IBM Plex Sans', 'Inter', 'system-ui', 'sans-serif'],
        mono: ['IBM Plex Mono', 'JetBrains Mono', 'Fira Code', 'monospace'],
      },
      boxShadow: {
        'ws-card': '0 1px 3px rgba(15, 23, 42, 0.06), 0 1px 2px rgba(15, 23, 42, 0.04)',
        'ws-card-hover': '0 4px 12px rgba(15, 23, 42, 0.08), 0 2px 4px rgba(15, 23, 42, 0.04)',
        'ws-elevated': '0 10px 30px rgba(15, 23, 42, 0.08), 0 4px 8px rgba(15, 23, 42, 0.04)',
        'ws-sidebar': '4px 0 20px rgba(15, 23, 42, 0.04)',
      },
      borderRadius: {
        'ws': '6px',
        'ws-sm': '4px',
        'ws-lg': '8px',
        'ws-xl': '12px',
      },
      spacing: {
        'ws-xs': '4px',
        'ws-sm': '8px',
        'ws-md': '12px',
        'ws-lg': '16px',
        'ws-xl': '24px',
        'ws-2xl': '32px',
      },
      transitionDuration: {
        'ws-fast': '120ms',
        'ws-normal': '180ms',
        'ws-slow': '240ms',
      },
    },
  },
  plugins: [],
}