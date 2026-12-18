import { previousDay } from './day'
import { ITEMS, SECONDS, type Guess, type ShopperId } from './game'

export interface Play {
  guesses: Guess[]
  /** When the current product was first shown, so a refresh does not restart its clock. Null between products. */
  shownAt: number | null
  result?: { score: number; shopper: ShopperId }
  /** Random, new for every game: lets the scores service count this game once without knowing who played. */
  game?: string
}
export type Plays = Record<string, Play>

const KEY = 'latzarchan:v1'

export function load(storage: Pick<Storage, 'getItem'> = localStorage): Plays {
  try {
    const raw: unknown = JSON.parse(storage.getItem(KEY) ?? '{}')
    if (!raw || typeof raw !== 'object' || Array.isArray(raw)) return {}
    return Object.fromEntries(Object.entries(raw as Plays).filter(([, p]) => p && Array.isArray(p.guesses) && p.guesses.length <= ITEMS))
  } catch {
    return {}
  }
}

export function save(plays: Plays) {
  try {
    localStorage.setItem(KEY, JSON.stringify(plays))
  } catch {
    // Private mode or full storage: the game still works, it just is not remembered.
  }
}

export const secondsLeft = (shownAt: number, now: number) => Math.min(SECONDS, SECONDS - (now - shownAt) / 1000)

/** Finished days in a row, ending today, or yesterday when today is still open. */
export function streak(plays: Plays, today: string): number {
  let day = plays[today]?.result ? today : previousDay(today)
  let n = 0
  while (plays[day]?.result) {
    n++
    day = previousDay(day)
  }
  return n
}

export const collected = (plays: Plays) => new Set(Object.values(plays).flatMap(p => (p.result ? [p.result.shopper] : [])))
