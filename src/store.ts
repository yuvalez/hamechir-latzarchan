import type { Rival } from './challenge'
import { previousDay } from './day'
import { ITEMS, SECONDS, type Guess, type ShopperId } from './game'

/** The basket game: the chosen products by id, and whether it is over: they went through the till, or it was skipped to see the prices. */
export interface Cart { picks: string[]; done: boolean; skipped?: boolean }

export interface Play {
  guesses: Guess[]
  /** When the current product was first shown, so a refresh does not restart its clock. Null between products. */
  shownAt: number | null
  result?: { score: number; shopper: ShopperId }
  /** Random, new for every game: lets the scores service count this game once without knowing who played. */
  game?: string
  cart?: Cart
  /** From a friend's link, for this day's products. */
  rival?: Rival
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

/** Whether a game was started before this day; a challenge that was only opened is not a game. */
export const playedBefore = (plays: Plays, day: string) =>
  Object.entries(plays).some(([d, p]) => d < day && (p.guesses.length > 0 || p.shownAt !== null))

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

/**
 * Puts a product in or takes it out; a basket that went through the till no longer changes.
 * Says which of the two rather than flipping, because a saved change may be applied more than once.
 */
export const setPick = (cart: Cart, id: string, on: boolean): Cart =>
  cart.done || cart.picks.includes(id) === on ? cart : { ...cart, picks: on ? [...cart.picks, id] : cart.picks.filter(p => p !== id) }

/** Gives up the basket to see the receipt; one that already went through the till stays. */
export const skipCart = (cart?: Cart): Cart => (cart?.done ? cart : { picks: [], done: true, skipped: true })

/** How many times a shopper came up before this day. */
export const timesMet = (plays: Plays, day: string, id: ShopperId) =>
  Object.entries(plays).filter(([d, p]) => d < day && p.result?.shopper === id).length

export const collected = (plays: Plays) => new Set(Object.values(plays).flatMap(p => (p.result ? [p.result.shopper] : [])))
