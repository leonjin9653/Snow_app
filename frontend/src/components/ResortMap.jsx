import L from 'leaflet'
import { useEffect, useMemo, useState } from 'react'
import { MapContainer, Marker, TileLayer, useMap, useMapEvents } from 'react-leaflet'
import { statusOf } from '../lib/format.js'
import { estimateSignWidth, placeLabels } from '../lib/mapLabels.js'
import { useReducedMotion } from '../lib/useReducedMotion.js'
import { SnowLayer } from './SnowLayer.jsx'

// CARTO's Positron tiles. Since Sept 2026 they need a free key (carto.com/basemaps/apikey).
// The key is public by design (every tile URL carries it); restrict it to our domain
// in CARTO's dashboard. Without a key the tiles show an "API KEY REQUIRED" watermark.
const CARTO_KEY = import.meta.env.VITE_CARTO_KEY ?? ''
const TILES = `https://{s}.basemaps.cartocdn.com/rastertiles/light_all/{z}/{x}/{y}.png?key=${encodeURIComponent(CARTO_KEY)}`
const ATTRIBUTION =
  '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>, ' +
  '&copy; <a href="https://carto.com/attribution/">CARTO</a>'

if (!CARTO_KEY) console.warn('VITE_CARTO_KEY is not set, so map tiles will be watermarked.')

function escapeHtml(text) {
  const span = document.createElement('span')
  span.textContent = text
  return span.innerHTML
}

// A dot at the resort, a short post, and the name sign on the chosen side.
// iconSize [0, 0] puts the element exactly on the point; CSS positions the parts.
function signIcon(resort, side, selected) {
  const status = statusOf(resort)
  const classes = ['map-marker', `map-marker--${status}`, `map-marker--${side}`]
  if (selected) classes.push('is-selected')
  return L.divIcon({
    className: 'map-marker-icon',
    iconSize: [0, 0],
    html:
      `<span class="${classes.join(' ')}">` +
      '<span class="map-marker__dot"></span>' +
      '<span class="map-marker__post"></span>' +
      `<span class="map-marker__sign">${escapeHtml(resort.name)}</span>` +
      '</span>',
  })
}

// Re-runs label placement whenever the zoom changes
function useLabelSides(resorts) {
  const map = useMap()
  const [zoom, setZoom] = useState(() => map.getZoom())
  useMapEvents({ zoomend: () => setZoom(map.getZoom()) })

  return useMemo(() => {
    const items = resorts.map((r) => {
      const point = map.project([r.latitude, r.longitude], zoom)
      return { slug: r.slug, x: point.x, y: point.y, width: estimateSignWidth(r.name) }
    })
    return placeLabels(items)
  }, [resorts, map, zoom])
}

// When a resort is picked from the list, slide the map to it if it's off screen
function FollowSelection({ resort }) {
  const map = useMap()
  const reduced = useReducedMotion()
  useEffect(() => {
    if (!resort) return
    const point = L.latLng(resort.latitude, resort.longitude)
    if (!map.getBounds().pad(-0.15).contains(point)) {
      map.panTo(point, { animate: !reduced })
    }
  }, [resort, map, reduced])
  return null
}

function Signs({ resorts, selectedSlug, onSelect }) {
  const sides = useLabelSides(resorts)
  // Build icons only when something they show changes; a new icon replaces the DOM node
  const icons = useMemo(
    () =>
      Object.fromEntries(
        resorts.map((r) => [
          r.slug,
          signIcon(r, sides[r.slug] ?? 'right', r.slug === selectedSlug),
        ]),
      ),
    [resorts, sides, selectedSlug],
  )
  return resorts.map((resort) => {
    const selected = resort.slug === selectedSlug
    return (
      <Marker
        key={resort.slug}
        position={[resort.latitude, resort.longitude]}
        icon={icons[resort.slug]}
        title={resort.name}
        alt={resort.name}
        keyboard
        zIndexOffset={selected ? 1000 : 0}
        eventHandlers={{ click: () => onSelect(resort.slug) }}
      />
    )
  })
}

export function ResortMap({ resorts, selectedSlug, onSelect }) {
  const bounds = useMemo(
    () => L.latLngBounds(resorts.map((r) => [r.latitude, r.longitude])),
    [resorts],
  )
  const selected = resorts.find((r) => r.slug === selectedSlug)

  return (
    <MapContainer
      className="map"
      bounds={bounds}
      boundsOptions={{ padding: [60, 60] }}
      zoomSnap={0.5}
      minZoom={6}
      maxZoom={13}
      scrollWheelZoom
    >
      <TileLayer url={TILES} attribution={ATTRIBUTION} subdomains="abcd" />
      <SnowLayer resorts={resorts} />
      <Signs resorts={resorts} selectedSlug={selectedSlug} onSelect={onSelect} />
      <FollowSelection resort={selected} />
    </MapContainer>
  )
}
