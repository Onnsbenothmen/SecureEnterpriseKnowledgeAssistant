const scale = (name) =>
  Object.fromEntries([50, 100, 200, 300, 400, 500, 600, 700, 800, 900, 950].map((shade) => [shade, `rgb(var(--${name}-${shade}) / <alpha-value>)`]))

export default {
  content: ['./index.html', './src/**/*.{js,jsx}'],
  theme: {
    extend: {
      colors: {
        blue: scale('blue'),
        indigo: scale('indigo'),
        violet: scale('violet'),
        navy: {
          DEFAULT: '#14243A',
          light: '#1D3452',
          dark: '#0C1726'
        },
        brand: {
          DEFAULT: 'rgb(var(--blue-600) / <alpha-value>)',
          dark: 'rgb(var(--blue-700) / <alpha-value>)',
          light: 'rgb(var(--blue-100) / <alpha-value>)'
        },
        canvas: '#F5F7FA'
      },
      boxShadow: {
        card: '0 1px 3px rgba(20, 36, 58, 0.08), 0 8px 24px rgba(20, 36, 58, 0.04)'
      },
      borderRadius: {
        xl: '0.9rem'
      }
    }
  },
  plugins: []
}
