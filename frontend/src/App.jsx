import { useCallback, useEffect, useRef, useState } from 'react'
import { fetchResorts } from './api.js'
import { LoadingScreen } from './components/Loading.jsx'
import { ResortList } from './components/ResortList.jsx'
import { ResortMap } from './components/ResortMap.jsx'
import { ResortPanel } from './components/ResortPanel.jsx'
import { useSelectedSlug } from './lib/useSelectedSlug.js'

const REFRESH_AFTER_MS = 15 * 60 * 1000

export default function App() {
  const [resorts, setResorts] = useState(null)
  const [error, setError] = useState(null)
  const loadedAt = useRef(0)
  const [selectedSlug, select] = useSelectedSlug()

  const load = useCallback(() => {
    return fetchResorts()
      .then((data) => {
        setResorts(data)
        loadedAt.current = Date.now()
      })
      .catch((e) => setError(e))
  }, [])

  useEffect(() => {
    load()
  }, [load])

  // Coming back to the tab after a while? Get fresh conditions.
  useEffect(() => {
    const onVisible = () => {
      const old = Date.now() - loadedAt.current > REFRESH_AFTER_MS
      if (document.visibilityState === 'visible' && loadedAt.current && old) load()
    }
    document.addEventListener('visibilitychange', onVisible)
    return () => document.removeEventListener('visibilitychange', onVisible)
  }, [load])

  if (!resorts && !error) return <LoadingScreen />

  const summary = resorts?.find((r) => r.slug === selectedSlug)

  return (
    <div className="app">
      <header className="site-header">
        <a className="wordmark" href="/" onClick={(e) => { e.preventDefault(); select(null) }}>
          snowbelt
        </a>
      </header>

      <main className="layout">
        <div className="map-area">
          {resorts && (
            <ResortMap resorts={resorts} selectedSlug={selectedSlug} onSelect={select} />
          )}
        </div>

        <aside className="side">
          {error && !resorts ? (
            <div className="error-note" role="alert">
              <p>Can’t load conditions right now. Check your connection, then try again.</p>
              <button
                type="button"
                onClick={() => {
                  setError(null)
                  load()
                }}
              >
                Try again
              </button>
            </div>
          ) : selectedSlug ? (
            <ResortPanel
              key={selectedSlug}
              slug={selectedSlug}
              summary={summary}
              onClose={() => select(null)}
            />
          ) : (
            <ResortList resorts={resorts} onSelect={select} />
          )}
        </aside>
      </main>

      <footer className="site-footer">
        <p>
          Snow reports from each resort’s website. Weather from{' '}
          <a href="https://open-meteo.com/">Open-Meteo</a>.
        </p>
      </footer>
    </div>
  )
}
