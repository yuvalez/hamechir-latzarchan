/** Brings saved games over from the old address, whose page (old-address/) forwards here with them after the #. */
import { ITEMS } from './game'
import { SHOPPERS } from './shoppers'
import type { Play, Plays } from './store'

const PREFIX = '#history='
const DAYS = ['2026-12-18', '2026-12-19', '2026-12-20'] // the only days the game could be played there

const num = (x: unknown): x is number => typeof x === 'number' && Number.isFinite(x)

/** Anyone can write such a link, so only a complete, well-formed game is taken, and only its known fields. */
function clean(raw: unknown): Play | null {
  const p = raw as Partial<Play> | null
  if (!p || typeof p !== 'object' || !Array.isArray(p.guesses) || p.guesses.length > ITEMS) return null
  if (!p.guesses.every(g => g === null || (num(g) && g > 0))) return null
  if (p.shownAt !== null && !num(p.shownAt)) return null
  const play: Play = { guesses: [...p.guesses], shownAt: p.shownAt }
  if (typeof p.game === 'string' && /^[0-9a-f-]{36}$/.test(p.game)) play.game = p.game
  if (p.result !== undefined) {
    const r = p.result
    if (!r || !num(r.score) || !SHOPPERS.some(s => s.id === r.shopper) || play.guesses.length !== ITEMS) return null
    play.result = { score: r.score, shopper: r.shopper }
  }
  const c = p.cart
  if (c && typeof c === 'object' && Array.isArray(c.picks) && c.picks.every(id => typeof id === 'string') && typeof c.done === 'boolean')
    play.cart = { picks: [...c.picks], done: c.done }
  return play
}

/** The saved games with the old ones added, or null when the link brings none. A day played here stays, unless only the old game was finished. */
export function handover(hash: string, here: Plays): Plays | null {
  if (!hash.startsWith(PREFIX)) return null
  try {
    const old: unknown = JSON.parse(decodeURIComponent(hash.slice(PREFIX.length)))
    if (!old || typeof old !== 'object') return null
    const all = { ...here }
    for (const day of DAYS) {
      const play = clean((old as Record<string, unknown>)[day])
      if (play && (!all[day] || (play.result && !all[day].result))) all[day] = play
    }
    return all
  } catch {
    return null
  }
}
