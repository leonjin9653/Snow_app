// Plain functions that turn API data into what the page shows.
// No React in here, so they're easy to test and reuse on the resort pages later.

export const TIME_ZONE = 'America/Toronto'
export const STALE_AFTER_HOURS = 36

const HOUR_MS = 60 * 60 * 1000

// One of: 'open', 'closed', 'unknown' (report exists, status unclear), 'none' (no report yet)
export function statusOf(resort) {
  return resort.latest_report ? resort.latest_report.status : 'none'
}

export const STATUS_LABELS = {
  open: 'Open',
  closed: 'Closed',
  unknown: 'Status not reported',
  none: 'No report yet',
}

// Open resorts first, then A–Z. Ranking comes later; this is only an order.
export function sortResorts(resorts) {
  return [...resorts].sort((a, b) => {
    const aOpen = statusOf(a) === 'open' ? 0 : 1
    const bOpen = statusOf(b) === 'open' ? 0 : 1
    return aOpen - bOpen || a.name.localeCompare(b.name)
  })
}

const clockFormat = new Intl.DateTimeFormat('en-US', {
  timeZone: TIME_ZONE,
  hour: 'numeric',
  minute: '2-digit',
})
const dayFormat = new Intl.DateTimeFormat('en-US', {
  timeZone: TIME_ZONE,
  month: 'short',
  day: 'numeric',
})
// en-CA formats dates as YYYY-MM-DD, handy as a key for "which Toronto day"
const dateKeyFormat = new Intl.DateTimeFormat('en-CA', { timeZone: TIME_ZONE })
const weekdayFormat = new Intl.DateTimeFormat('en-US', { timeZone: TIME_ZONE, weekday: 'long' })

export function torontoDateKey(date) {
  return dateKeyFormat.format(date)
}

function clock(date) {
  return clockFormat.format(date).replace('AM', 'am').replace('PM', 'pm')
}

export function timeAgo(date, now) {
  const minutes = Math.floor((now - date) / 60000)
  if (minutes < 1) return 'just now'
  if (minutes < 60) return `${minutes} min ago`
  const hours = Math.floor(minutes / 60)
  if (hours < 48) return `${hours} h ago`
  return `${Math.floor(hours / 24)} days ago`
}

// "7:40 am, 3 h ago" today; "Dec 23, 7:40 am, 2 days ago" on an earlier day
export function formatReportTime(iso, now = new Date()) {
  const date = new Date(iso)
  const sameDay = torontoDateKey(date) === torontoDateKey(now)
  const when = sameDay ? clock(date) : `${dayFormat.format(date)}, ${clock(date)}`
  return `${when}, ${timeAgo(date, now)}`
}

export function isStale(iso, now = new Date()) {
  return now - new Date(iso) > STALE_AFTER_HOURS * HOUR_MS
}

// Snowfall in the latest hour (cm) -> how hard the map's snow falls, or null for none
export function snowIntensity(cm) {
  if (cm == null || cm <= 0) return null
  if (cm < 0.5) return 'light'
  if (cm < 2) return 'moderate'
  return 'heavy'
}

// Centimetres for display: one decimal under 10 cm, whole numbers above. null stays null.
export function formatCm(cm) {
  if (cm == null) return null
  const rounded = cm < 10 ? Math.round(cm * 10) / 10 : Math.round(cm)
  return `${rounded} cm`
}

// Uses a real minus sign (−), which lines up with the digits better than a hyphen
export function formatTemp(c) {
  if (c == null) return null
  const rounded = Math.round(c) || 0 // Math.round(-0.4) is -0; show 0
  return `${rounded < 0 ? '−' : ''}${Math.abs(rounded)}°C`
}

export function formatWind(kmh) {
  return kmh == null ? null : `${Math.round(kmh)} km/h`
}

// "14 of 20" or null when either number is missing
export function formatCount(open, total) {
  if (open == null || total == null) return null
  return `${open} of ${total}`
}

function maxOf(values) {
  const known = values.filter((v) => v != null)
  return known.length ? Math.max(...known) : null
}
function minOf(values) {
  const known = values.filter((v) => v != null)
  return known.length ? Math.min(...known) : null
}
function sumOf(values) {
  const known = values.filter((v) => v != null)
  return known.length ? known.reduce((a, b) => a + b, 0) : null
}

// Hourly forecast -> one summary per Toronto calendar day (up to `days` of them)
export function dailySummaries(forecast, now = new Date(), days = 3) {
  const byDay = new Map()
  for (const hour of forecast) {
    const key = torontoDateKey(new Date(hour.valid_at))
    if (!byDay.has(key)) byDay.set(key, [])
    byDay.get(key).push(hour)
  }

  const todayKey = torontoDateKey(now)
  const tomorrowKey = torontoDateKey(new Date(now.getTime() + 24 * HOUR_MS))

  return [...byDay.entries()].slice(0, days).map(([key, hours]) => {
    let label = weekdayFormat.format(new Date(hours[0].valid_at))
    if (key === todayKey) label = 'Today'
    else if (key === tomorrowKey) label = 'Tomorrow'
    return {
      date: key,
      label,
      snowfall_cm: sumOf(hours.map((h) => h.snowfall_cm)),
      high_c: maxOf(hours.map((h) => h.temperature_c)),
      low_c: minOf(hours.map((h) => h.temperature_c)),
      peak_wind_kmh: maxOf(hours.map((h) => h.wind_kmh)),
    }
  })
}
