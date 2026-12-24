import type { Config } from 'tailwindcss'
import { tokens } from './src/theme/tokens'

export default {
  content: ['./index.html', './src/**/*.{ts,tsx}'],
  theme: {
    extend: {
      colors: {
        canvas: tokens.canvas,
        card: tokens.card,
        line: tokens.line,
        well: tokens.well,
        'well-line': tokens.wellLine,
        'input-bg': tokens.inputBg,
        'input-border': tokens.inputBorder,
        'selected-row': tokens.selectedRow,
        'hover-tint': tokens.hoverTint,
        'chip-bg': tokens.chipBg,
        tint: tokens.tint,
        fill: tokens.fill,
        'navy-ink': tokens.navyInk,
        'navy-brand': tokens.navyBrand,
        'navy-hover': tokens.navyHover,
        'steel-blue': tokens.steelBlue,
        'slate-blue': tokens.slateBlue,
        'ice-blue': tokens.iceBlue,
        navy: tokens.navyBrand,
        ink: tokens.ink,
        body: tokens.body,
        secondary: tokens.secondary,
        slate: tokens.slate,
        seafoam: tokens.seafoam,
        teal: {
          DEFAULT: tokens.accentTeal,
          hover: tokens.accentTealHover,
          text: tokens.tealText,
        },
        crimson: {
          DEFAULT: tokens.crimson,
          tint: tokens.crimsonTint,
          border: tokens.crimsonBorder,
        },
        amber: {
          DEFAULT: tokens.amber,
          tint: tokens.amberTint,
          border: tokens.amberBorder,
        },
        emerald: {
          DEFAULT: tokens.emerald,
          tint: tokens.emeraldTint,
        },
      },
      fontFamily: {
        display: ['Merriweather', 'Georgia', 'serif'],
        sans: ['Prompt', 'Inter Variable', 'Inter', 'system-ui', 'sans-serif'],
        mono: ['JetBrains Mono', 'JetBrains Mono Variable', 'ui-monospace', 'monospace'],
      },
      fontSize: {
        xs: ['12px', '18px'],
        sm: ['14px', '20px'],
        base: ['14px', '22px'],
        lg: ['16px', '24px'],
        xl: ['20px', '28px'],
        display: ['28px', '36px'],
      },
      borderRadius: {
        card: '20px',
        control: '12px',
        rail: '28px',
        header: '20px',
      },
      boxShadow: {
        card: '0 2px 8px rgba(11, 30, 51, 0.10)',
        'card-hover': '0 4px 12px rgba(11, 30, 51, 0.14)',
        well: 'none',
        rail: '2px 0 12px rgba(11, 30, 51, 0.12)',
      },
      maxWidth: {
        content: '1440px',
      },
    },
  },
  plugins: [],
} satisfies Config
