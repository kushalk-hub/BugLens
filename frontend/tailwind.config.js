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

        /**
         * Intelligence Console design system (from frontend/design/ …
         * buglens_intelligence_console/DESIGN.md — "Brand & Style" palette).
         * Named namespaces (bg/surface/text/border) back the utility classes the
         * page code already references; values match the design tokens file.
         */
        accent: {
          green: '#15966A',            // success / resolved
          'green-dim': '#0f6b4b',
          blue: '#2463eb',             // interactive blue
          amber: '#E7A328',            // warning / flaky
          red: '#D94B54',              // critical / regression
          slate: '#8792A5',            // inactive / suppressed
        },
        bg: {
          base: '#F4F7FB',             // main canvas ground
          card: '#ffffff',             // elevated working surfaces
          elevated: '#FFFFFF',
          surface: '#F4F7FB',
          subtle: '#E8EEF6',           // slightly darker canvas band
        },
        shell: {
          navy: '#10213F',             // primary deep navy frame
          navy2: '#0B1930',            // nested sub-rail / terminal
        },
        text: {
          primary: '#17243B',          // dark navy high-contrast text
          secondary: '#44546E',
          muted: '#66758D',            // metadata / auxiliary labels
          faint: '#8792A5',
          inverse: '#ECF0FF',
        },
        border: {
          DEFAULT: '#E1E7F0',          // hairline 1px structural boundaries
          bright: '#C7D0DE',
        },
        status: {                      // design-doc semantic states
          failed: '#D94B54',
          passed: '#15966A',
          running: '#2463EB',
          queued: '#8792A5',
          needs_review: '#E7A328',
          planned: '#8792A5',
          skipped: '#8792A5',
        },
        severity: {
          high: '#D94B54',
          medium: '#E7A328',
          low: '#8792A5',
        },
      },
      fontFamily: {
        sans: ['IBM Plex Sans', 'Inter', 'system-ui', 'sans-serif'],
        mono: ['IBM Plex Mono', 'JetBrains Mono', 'Fira Code', 'monospace'],
        headline: ['Inter', 'IBM Plex Sans', 'system-ui', 'sans-serif'],
        body: ['Inter', 'IBM Plex Sans', 'system-ui', 'sans-serif'],
        code: ['JetBrains Mono', 'IBM Plex Mono', 'monospace'],
      },
      boxShadow: {
        'ws-card': '0 1px 3px rgba(15, 23, 42, 0.06), 0 1px 2px rgba(15, 23, 42, 0.04)',
        'ws-card-hover': '0 4px 12px rgba(15, 23, 42, 0.08), 0 2px 4px rgba(15, 23, 42, 0.04)',
        'ws-elevated': '0 10px 30px rgba(15, 23, 42, 0.08), 0 4px 8px rgba(15, 23, 42, 0.04)',
        'ws-sidebar': '4px 0 20px rgba(15, 23, 42, 0.04)',
        // Intelligence Console elevation levels (navy-tinted micro shadows)
        'ic-1': '0 1px 3px 0 rgba(16, 33, 63, 0.06)',
        'ic-2': '0 4px 12px 0 rgba(16, 33, 63, 0.10)',
        'ic-3': '0 12px 32px -4px rgba(16, 33, 63, 0.16)',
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