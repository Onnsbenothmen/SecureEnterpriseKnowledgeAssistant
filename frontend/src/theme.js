import colors from 'tailwindcss/colors'

export const SHADES = [50, 100, 200, 300, 400, 500, 600, 700, 800, 900, 950]

// Version bleue : couleurs d'accent de l'interface.
const THEMES = { ocean: ['blue', 'indigo', 'violet'] }

const rgb = (hex) => [1, 3, 5].map((i) => parseInt(hex.slice(i, i + 2), 16)).join(' ')

export function applyTheme(key) {
  const scales = THEMES[key] || THEMES.ocean
  ;['blue', 'indigo', 'violet'].forEach((slot, i) => {
    SHADES.forEach((shade) => {
      document.documentElement.style.setProperty(`--${slot}-${shade}`, rgb(colors[scales[i]][shade]))
    })
  })
}
