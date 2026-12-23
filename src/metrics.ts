/** Anonymous daily totals of what players do: only counts are sent, with nothing that links one to a person. */
import type { Source } from './challenge'
import type { ShopperId } from './game'

export type Method = 'slider' | 'buttons' | 'typed'
export type Metric =
  | 'visit' | 'returning' | 'help' | `item${number}` | `lock_${Method}` | 'timeout' | 'perfect' | 'seconds'
  | `result_${ShopperId}` | 'share_tap' | 'share_done'
  | `from_${Source}` | 'duel_done' | 'duel_win' | 'duel_expired' | 'more_stopper' | 'more_shem' | 'more_tikun'
  | 'cart_open' | 'cart_done' | 'cart_win' | 'cart_share'

const URL_BASE: string = import.meta.env.VITE_SCORES_URL ?? ''
const on = URL_BASE !== '' && !navigator.webdriver // automated browsers are not players
let waiting: Partial<Record<Metric, number>> = {}

export function track(name: Metric, n = 1) {
  if (on && n > 0) waiting[name] = (waiting[name] ?? 0) + n
}

/** Sent together when the page is hidden or closed, so playing never waits for it. */
function flush() {
  if (Object.keys(waiting).length === 0) return
  // Plain text: a beacon sent while closing cannot wait for a cross-site permission check.
  if (navigator.sendBeacon(`${URL_BASE}events`, JSON.stringify(waiting))) waiting = {}
}

export function startMetrics() {
  if (!on) return
  document.addEventListener('visibilitychange', () => { if (document.visibilityState === 'hidden') flush() })
  addEventListener('pagehide', flush)
}

/** Counts a browser once a day, with the link that brought it, if any. */
export function trackVisit(day: string, playedBefore: boolean, source: Source | null) {
  if (!on) return
  try {
    if (localStorage.getItem('latzarchan:seen') === day) return
    localStorage.setItem('latzarchan:seen', day)
  } catch {
    // Private mode: counted on every load.
  }
  track('visit')
  if (playedBefore) track('returning')
  if (source) track(`from_${source}`)
}
