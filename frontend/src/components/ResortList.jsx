import { formatCm, formatCount, formatTemp, sortResorts, statusOf } from '../lib/format.js'
import { StatusSign } from './Sign.jsx'

// What a row says under the name: runs open, the temperature now, and snow in 24 h.
// "No report yet" is already on the sign, so it isn't repeated here.
function rowFacts(resort) {
  const facts = []
  const report = resort.latest_report
  const runs = report && formatCount(report.runs_open, report.runs_total)
  if (runs) facts.push(`${runs} runs`)

  const temp = formatTemp(resort.weather?.temperature_c)
  if (temp) facts.push(`${temp} now`)

  // snowfall_24h_cm comes from our weather data (Open-Meteo), for every resort
  const fell = resort.snowfall_24h_cm
  if (fell === 0) facts.push('No snow in 24 h')
  else if (fell != null) facts.push(`${formatCm(fell)} fell in 24 h`)
  return facts
}

export function ResortList({ resorts, onSelect }) {
  return (
    <nav aria-label="Resorts">
      <ul className="resort-list">
        {sortResorts(resorts).map((resort) => (
          <li key={resort.slug}>
            <button
              type="button"
              className="resort-row"
              onClick={() => onSelect(resort.slug)}
            >
              <span className="resort-row__name">{resort.name}</span>
              <StatusSign status={statusOf(resort)} />
              <span className="resort-row__facts">
                {rowFacts(resort).map((fact) => (
                  <span key={fact}>{fact}</span>
                ))}
              </span>
            </button>
          </li>
        ))}
      </ul>
    </nav>
  )
}
