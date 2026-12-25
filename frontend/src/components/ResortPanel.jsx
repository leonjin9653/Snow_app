import { useEffect, useRef, useState } from 'react'
import { fetchResort, NotFoundError } from '../api.js'
import {
  dailySummaries,
  formatCm,
  formatCount,
  formatReportTime,
  formatTemp,
  formatWind,
  isStale,
  statusOf,
} from '../lib/format.js'
import { LoadingInline } from './Loading.jsx'
import { StatusSign } from './Sign.jsx'

// One row of a facts list. Missing values say "Not reported", never 0.
function Fact({ label, value }) {
  return (
    <div className="fact">
      <dt>{label}</dt>
      <dd className={value == null ? 'is-missing' : undefined}>{value ?? 'Not reported'}</dd>
    </div>
  )
}

function Forecast({ forecast }) {
  const days = dailySummaries(forecast)
  if (days.length === 0) return <p className="muted">No forecast yet.</p>
  return (
    <table className="forecast">
      <thead>
        <tr>
          <th scope="col">Day</th>
          <th scope="col">Snow</th>
          <th scope="col">High / low</th>
          <th scope="col">Wind</th>
        </tr>
      </thead>
      <tbody>
        {days.map((day) => (
          <tr key={day.date}>
            <th scope="row">{day.label}</th>
            <td>{formatCm(day.snowfall_cm) ?? '–'}</td>
            <td>
              {formatTemp(day.high_c) ?? '–'} / {formatTemp(day.low_c) ?? '–'}
            </td>
            <td>{formatWind(day.peak_wind_kmh) ?? '–'}</td>
          </tr>
        ))}
      </tbody>
    </table>
  )
}

function Source({ resort }) {
  const report = resort.latest_report
  const reportLink = resort.report_url ?? resort.website_url
  const stale = report && isStale(report.scraped_at)
  return (
    <footer className="panel-source">
      {report ? (
        <p className={stale ? 'is-stale' : undefined}>
          Snow report from{' '}
          {reportLink ? <a href={reportLink}>{resort.name}'s website</a> : `${resort.name}'s website`},
          checked {formatReportTime(report.scraped_at)}.
          {stale && ' It may be out of date.'}
        </p>
      ) : (
        <p>No snow report yet. Weather is from Open-Meteo.</p>
      )}
      {resort.weather && (
        <p>
          Weather from <a href="https://open-meteo.com/">Open-Meteo</a>, for{' '}
          {formatReportTime(resort.weather.valid_at)}.
        </p>
      )}
    </footer>
  )
}

export function ResortPanel({ slug, summary, onClose }) {
  const [detail, setDetail] = useState(null)
  const [error, setError] = useState(null)
  const [attempt, setAttempt] = useState(0)
  const headingRef = useRef(null)
  const retry = () => {
    setError(null)
    setAttempt((n) => n + 1)
  }

  // App renders the panel with key={slug}, so each resort starts with fresh state
  useEffect(() => {
    let current = true // ignore a response that arrives after the panel closed
    fetchResort(slug)
      .then((data) => current && setDetail(data))
      .catch((e) => current && setError(e))
    return () => {
      current = false
    }
  }, [slug, attempt])

  // Move keyboard and screen-reader focus to the panel when it opens
  useEffect(() => {
    headingRef.current?.focus()
  }, [slug])

  const back = (
    <button type="button" className="back-button" onClick={onClose}>
      Back to all resorts
    </button>
  )

  if (error instanceof NotFoundError) {
    return (
      <section className="panel">
        {back}
        <h2 ref={headingRef} tabIndex={-1}>Resort not found</h2>
        <p>snowbelt has no resort called “{slug}”. Pick one from the list or the map.</p>
      </section>
    )
  }

  // Show what the list already knows straight away; the detail call adds the rest
  const resort = detail ?? summary
  if (!resort) {
    return (
      <section className="panel">
        {back}
        {error ? (
          <ErrorNote onRetry={retry} />
        ) : (
          <LoadingInline />
        )}
      </section>
    )
  }

  const report = resort.latest_report
  const weather = resort.weather
  const snowfall24h = summary?.snowfall_24h_cm
  const stale = report && isStale(report.scraped_at)

  return (
    <section className={stale ? 'panel is-stale' : 'panel'} aria-labelledby="panel-title">
      {back}

      <header className="panel-header">
        <h2 id="panel-title" ref={headingRef} tabIndex={-1}>
          {resort.name}
        </h2>
        <StatusSign status={statusOf(resort)} />
      </header>

      {report ? (
        <>
          <dl className="facts">
            <Fact label="Runs open" value={formatCount(report.runs_open, report.runs_total)} />
            <Fact label="Lifts open" value={formatCount(report.lifts_open, report.lifts_total)} />
          </dl>
          <h3>Snow</h3>
          <dl className="facts">
            <Fact label="Base depth" value={formatCm(report.base_depth_cm)} />
            <Fact label="New snow, 24 h" value={formatCm(report.new_snow_24h_cm)} />
            <Fact label="New snow, 7 days" value={formatCm(report.new_snow_7d_cm)} />
            {snowfall24h !== undefined && (
              <Fact label="Snowfall here, 24 h" value={formatCm(snowfall24h)} />
            )}
          </dl>
        </>
      ) : (
        <>
          <p className="no-report">No snow report yet. Weather is from Open-Meteo.</p>
          {snowfall24h !== undefined && (
            <dl className="facts">
              <Fact label="Snowfall here, 24 h" value={formatCm(snowfall24h)} />
            </dl>
          )}
        </>
      )}

      <h3>Weather now</h3>
      {weather ? (
        <dl className="facts">
          <Fact label="Temperature" value={formatTemp(weather.temperature_c)} />
          <Fact label="Wind" value={formatWind(weather.wind_kmh)} />
          <Fact label="Snowfall this hour" value={formatCm(weather.snowfall_cm)} />
        </dl>
      ) : (
        <p className="muted">No weather data yet.</p>
      )}

      <h3>Next 3 days</h3>
      {detail ? (
        <Forecast forecast={detail.forecast} />
      ) : error ? (
        <ErrorNote onRetry={retry} />
      ) : (
        <LoadingInline />
      )}

      {detail && (
        <>
          <h3>Hours and prices</h3>
          <p className={detail.hours_text ? undefined : 'muted'}>
            {detail.hours_text ?? 'Hours not listed yet. Check the resort’s website.'}
          </p>
          {detail.notes && <p>{detail.notes}</p>}
          <ul className="panel-links">
            {detail.website_url && (
              <li>
                <a href={detail.website_url}>{detail.name} website</a>
              </li>
            )}
            {detail.pricing_url && (
              <li>
                <a href={detail.pricing_url}>Lift ticket prices</a>
              </li>
            )}
          </ul>
        </>
      )}

      <Source resort={resort} />
    </section>
  )
}

function ErrorNote({ onRetry }) {
  return (
    <div className="error-note" role="alert">
      <p>Can’t load this resort right now. Check your connection, then try again.</p>
      <button type="button" onClick={onRetry}>
        Try again
      </button>
    </div>
  )
}
