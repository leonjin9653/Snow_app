import { useEffect, useState } from 'react'
import { flakeVars } from '../lib/flakes.js'

// Leon's art goes here: two frames of the same size, toe edge and heel edge.
// Placeholders are SVGs; swap to '/loading/toe.png' and '/loading/heel.png' when ready.
const FRAMES = {
  toe: '/loading/toe.svg',
  heel: '/loading/heel.svg',
}

const SLOW_AFTER_MS = 4000

// Two stacked frames; CSS flips the top one on and off so the rider carves
function Boarder({ size }) {
  return (
    <span className={`boarder boarder--${size}`} aria-hidden="true">
      <img src={FRAMES.toe} alt="" />
      <img src={FRAMES.heel} alt="" className="boarder__alt" />
    </span>
  )
}

function Flakes({ count }) {
  return (
    <span className="loading-flakes" aria-hidden="true">
      {flakeVars(count).map((vars, i) => (
        <span key={i} className="flake" style={vars} />
      ))}
    </span>
  )
}

// Full screen, first visit only: covers the page until /resorts arrives
export function LoadingScreen() {
  const [slow, setSlow] = useState(false)

  useEffect(() => {
    const timer = setTimeout(() => setSlow(true), SLOW_AFTER_MS)
    return () => clearTimeout(timer)
  }, [])

  return (
    <div className="loading-screen">
      <div className="loading-scene">
        <Flakes count={40} />
        <span className="loading-slope" aria-hidden="true" />
        <Boarder size="large" />
      </div>
      <p className="loading-message" role="status" aria-live="polite">
        {slow
          ? 'Waking up the snow server. The first visit can take up to a minute.'
          : 'Loading…'}
      </p>
    </div>
  )
}

// Small, in place of live numbers that are still on their way
export function LoadingInline() {
  return (
    <div className="loading-inline" role="status">
      <Boarder size="small" />
      <span className="visually-hidden">Loading</span>
    </div>
  )
}
