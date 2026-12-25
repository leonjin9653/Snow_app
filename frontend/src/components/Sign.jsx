import { STATUS_LABELS } from '../lib/format.js'

// The status sign used in the list and the panel: solid colour, white condensed text.
export function StatusSign({ status }) {
  return <span className={`sign sign--${status}`}>{STATUS_LABELS[status]}</span>
}
