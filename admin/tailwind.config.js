/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        paper: 'var(--color-paper)',
        'paper-2': 'var(--color-paper-2)',
        'paper-3': 'var(--color-paper-3)',
        surface: 'var(--color-surface)',
        ink: 'oklch(var(--color-ink-lch) / <alpha-value>)',
        'ink-2': 'var(--color-ink-2)',
        muted: 'var(--color-muted)',
        rule: 'var(--color-rule)',
        'field-border': 'var(--color-field-border)',
        accent: {
          DEFAULT: 'var(--color-accent)',
          hover: 'var(--color-accent-hover)',
          ink: 'var(--color-accent-ink)',
          wash: 'var(--color-accent-wash)',
          rule: 'var(--color-accent-rule)',
        },
        ok: {
          DEFAULT: 'var(--color-success)',
          bg: 'var(--color-success-bg)',
          rule: 'var(--color-success-rule)',
        },
        warn: {
          DEFAULT: 'var(--color-warning)',
          bg: 'var(--color-warning-bg)',
          rule: 'var(--color-warning-rule)',
        },
        danger: {
          DEFAULT: 'var(--color-danger)',
          bg: 'var(--color-danger-bg)',
          rule: 'var(--color-danger-rule)',
        },
      },
      fontFamily: {
        sans: ['var(--font-body)'],
        display: ['var(--font-display)'],
        mono: ['var(--font-mono)'],
      },
      borderRadius: {
        card: 'var(--radius-card)',
        input: 'var(--radius-input)',
      },
    },
  },
  plugins: [],
};
