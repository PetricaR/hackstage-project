/** @type {import('tailwindcss').Config} */

// Material 3 color roles, resolved from CSS custom properties in src/index.css so
// light and dark themes switch without `dark:` variants on every element.
const role = (name) => `rgb(var(--md-${name}) / <alpha-value>)`;

export default {
  content: ['./index.html', './src/**/*.{js,ts,jsx,tsx}'],
  // `dark:` follows the OS preference unless the user picked a theme (data-theme on <html>).
  darkMode: [
    'variant',
    [
      '@media (prefers-color-scheme: dark) { &:not(:where([data-theme=light] *)) }',
      '&:where([data-theme=dark] *)',
    ],
  ],
  theme: {
    extend: {
      colors: {
        primary: role('primary'),
        'on-primary': role('on-primary'),
        'primary-container': role('primary-container'),
        'on-primary-container': role('on-primary-container'),
        'secondary-container': role('secondary-container'),
        'on-secondary-container': role('on-secondary-container'),
        success: role('success'),
        'success-container': role('success-container'),
        'on-success-container': role('on-success-container'),
        'warning-container': role('warning-container'),
        'on-warning-container': role('on-warning-container'),
        error: role('error'),
        'on-error': role('on-error'),
        'error-container': role('error-container'),
        'on-error-container': role('on-error-container'),
        surface: role('surface'),
        'surface-container-lowest': role('surface-container-lowest'),
        'surface-container-low': role('surface-container-low'),
        'surface-container': role('surface-container'),
        'surface-container-high': role('surface-container-high'),
        'surface-container-highest': role('surface-container-highest'),
        'on-surface': role('on-surface'),
        'on-surface-variant': role('on-surface-variant'),
        outline: role('outline'),
        'outline-variant': role('outline-variant'),
        'inverse-surface': role('inverse-surface'),
        'inverse-on-surface': role('inverse-on-surface'),
        'inverse-primary': role('inverse-primary'),
        scrim: role('scrim'),
        'viz-1': 'rgb(var(--viz-1) / <alpha-value>)',
        'viz-2': 'rgb(var(--viz-2) / <alpha-value>)',
      },
      fontFamily: {
        sans: ['"Google Sans Flex"', '"Google Sans"', 'Roboto', 'system-ui', '-apple-system', 'Segoe UI', 'sans-serif'],
        mono: ['"Google Sans Code"', 'ui-monospace', 'SFMono-Regular', 'Menlo', 'monospace'],
      },
      // Material 3 type scale.
      fontSize: {
        'display-sm': ['2.25rem', { lineHeight: '2.75rem', letterSpacing: '0', fontWeight: '400' }],
        'headline-lg': ['2rem', { lineHeight: '2.5rem', letterSpacing: '0', fontWeight: '400' }],
        'headline-md': ['1.75rem', { lineHeight: '2.25rem', letterSpacing: '0', fontWeight: '400' }],
        'headline-sm': ['1.5rem', { lineHeight: '2rem', letterSpacing: '0', fontWeight: '400' }],
        'title-lg': ['1.375rem', { lineHeight: '1.75rem', letterSpacing: '0', fontWeight: '400' }],
        'title-md': ['1rem', { lineHeight: '1.5rem', letterSpacing: '0.009em', fontWeight: '500' }],
        'title-sm': ['0.875rem', { lineHeight: '1.25rem', letterSpacing: '0.006em', fontWeight: '500' }],
        'body-lg': ['1rem', { lineHeight: '1.625rem', letterSpacing: '0.003em', fontWeight: '400' }],
        'body-md': ['0.875rem', { lineHeight: '1.25rem', letterSpacing: '0.016em', fontWeight: '400' }],
        'body-sm': ['0.75rem', { lineHeight: '1rem', letterSpacing: '0.025em', fontWeight: '400' }],
        'label-lg': ['0.875rem', { lineHeight: '1.25rem', letterSpacing: '0.006em', fontWeight: '500' }],
        'label-md': ['0.75rem', { lineHeight: '1rem', letterSpacing: '0.03em', fontWeight: '500' }],
        'label-sm': ['0.6875rem', { lineHeight: '1rem', letterSpacing: '0.03em', fontWeight: '500' }],
      },
      borderRadius: {
        '4xl': '1.75rem',
      },
      opacity: {
        8: '0.08',
        12: '0.12',
        16: '0.16',
        38: '0.38',
      },
      boxShadow: {
        'elevation-1': '0 1px 2px 0 rgb(0 0 0 / 0.3), 0 1px 3px 1px rgb(0 0 0 / 0.15)',
        'elevation-2': '0 1px 2px 0 rgb(0 0 0 / 0.3), 0 2px 6px 2px rgb(0 0 0 / 0.15)',
        'elevation-3': '0 1px 3px 0 rgb(0 0 0 / 0.3), 0 4px 8px 3px rgb(0 0 0 / 0.15)',
      },
      transitionTimingFunction: {
        standard: 'cubic-bezier(0.2, 0, 0, 1)',
        'emphasized-decelerate': 'cubic-bezier(0.05, 0.7, 0.1, 1)',
        'emphasized-accelerate': 'cubic-bezier(0.3, 0, 0.8, 0.15)',
      },
    },
  },
  plugins: [],
};
