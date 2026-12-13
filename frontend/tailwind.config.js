export default {
  content: ['./index.html', './src/**/*.{js,jsx}'],
  theme: {
    extend: {
      colors: {
        navy: {
          DEFAULT: '#14243A',
          light: '#1D3452',
          dark: '#0C1726'
        },
        brand: {
          DEFAULT: '#2563EB',
          dark: '#1D4ED8',
          light: '#DBEAFE'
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
