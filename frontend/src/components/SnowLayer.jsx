import L from 'leaflet'
import { useMemo } from 'react'
import { Marker } from 'react-leaflet'
import { flakesHtml } from '../lib/flakes.js'
import { snowIntensity } from '../lib/format.js'

const FLAKES = { light: 8, moderate: 16, heavy: 30 }

function snowIcon(intensity) {
  return L.divIcon({
    className: 'snow-icon',
    iconSize: [0, 0],
    html: `<span class="snowfall snowfall--${intensity}">${flakesHtml(FLAKES[intensity])}</span>`,
  })
}

// Falling snow around every resort where the latest hour of weather has snowfall.
// Only shows snow we have data for: our own Open-Meteo observations.
export function SnowLayer({ resorts }) {
  const snowing = useMemo(
    () =>
      resorts
        .map((r) => ({ resort: r, intensity: snowIntensity(r.weather?.snowfall_cm) }))
        .filter((s) => s.intensity),
    [resorts],
  )
  const icons = useMemo(
    () => Object.fromEntries(Object.keys(FLAKES).map((k) => [k, snowIcon(k)])),
    [],
  )

  return snowing.map(({ resort, intensity }) => (
    <Marker
      key={`snow-${resort.slug}`}
      position={[resort.latitude, resort.longitude]}
      icon={icons[intensity]}
      interactive={false}
      keyboard={false}
      zIndexOffset={-1000}
    />
  ))
}
