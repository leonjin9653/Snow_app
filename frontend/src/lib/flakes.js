// Positions and timings for falling snowflakes, shared by the map and the loading screen.
// "Random" but the same every time, so flakes don't jump around on re-render.
function seeded(i) {
  const x = Math.sin(i * 12.9898) * 43758.5453
  return x - Math.floor(x)
}

// count -> list of CSS custom properties, one object per flake
export function flakeVars(count) {
  return Array.from({ length: count }, (_, i) => ({
    '--x': `${Math.round(seeded(i) * 100)}%`,
    '--y': `${Math.round(seeded(i + 250) * 100)}%`, // resting spot when motion is reduced
    '--size': `${(2 + seeded(i + 50) * 3).toFixed(1)}px`,
    '--drift': `${Math.round((seeded(i + 100) - 0.5) * 24)}px`,
    '--duration': `${(2.4 + seeded(i + 150) * 2.4).toFixed(2)}s`,
    '--delay': `-${(seeded(i + 200) * 4).toFixed(2)}s`,
  }))
}

// Same flakes as an HTML string, for Leaflet icons (which take HTML, not JSX)
export function flakesHtml(count) {
  return flakeVars(count)
    .map((vars) => {
      const style = Object.entries(vars)
        .map(([k, v]) => `${k}:${v}`)
        .join(';')
      return `<span class="flake" style="${style}"></span>`
    })
    .join('')
}
