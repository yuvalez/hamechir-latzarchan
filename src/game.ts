export interface Item { id: string; name: string; size: string; cat: string; img: string | null; price: number }
export interface Puzzle { number: number; date: string; chain: string; branch: string; pricesFrom: string; items: Item[] }

/** A locked price, or null when the 30 seconds ran out. */
export type Guess = number | null

export const ITEMS = 7
export const SECONDS = 30
/** Extra points for a perfect match. */
export const BONUS = 50
export const MAX_TOTAL = ITEMS * (100 + BONUS)
const FREE = Math.log(1.02) // within 2% gets full marks
const ZERO = Math.log(2) // double or half the price scores nothing

const off = (guess: number, price: number) => Math.abs(Math.log(guess / price))

/** Within 10 agorot or 1% of the price, whichever is larger, so expensive products are not harder to hit. */
export const perfect = (guess: Guess, price: number) => guess !== null && Math.abs(guess - price) <= Math.max(0.1, price * 0.01) + 1e-9

export function points(guess: Guess, price: number): number {
  if (guess === null || !(guess > 0)) return 0
  if (perfect(guess, price)) return 100 + BONUS
  const e = off(guess, price)
  // The epsilon keeps guesses sitting exactly on the 2% edge at full marks.
  if (e <= FREE + 1e-9) return 100
  return Math.max(0, Math.round(100 * (1 - (e - FREE) / (ZERO - FREE))))
}

export const total = (guesses: Guess[], prices: number[]) =>
  prices.reduce((sum, p, i) => sum + points(guesses[i] ?? null, p), 0)

export type ShopperId = 'phone' | 'cashier' | 'coupons' | 'hungry' | 'milk' | 'tourist' | 'nostalgic' | 'screamer'

/** Whether the player mostly guessed too high; ties go to the side with the larger total error. */
export function guessedHigh(guesses: Guess[], prices: number[]): boolean {
  let count = 0
  let error = 0
  prices.forEach((p, i) => {
    const g = guesses[i]
    if (g == null || g === p) return
    count += g > p ? 1 : -1
    error += Math.log(g / p)
  })
  return count !== 0 ? count > 0 : error >= 0
}

export function shopper(guesses: Guess[], prices: number[]): ShopperId {
  if (prices.filter((_, i) => (guesses[i] ?? null) === null).length >= 3) return 'phone'
  const score = total(guesses, prices)
  if (score >= 630) return 'cashier'
  if (score >= 500) return 'coupons'
  if (score < 200) return 'screamer'
  const high = guessedHigh(guesses, prices)
  if (score >= 350) return high ? 'hungry' : 'milk'
  return high ? 'tourist' : 'nostalgic'
}

// The slider is logarithmic so that cheap and expensive items are equally easy to set.
export const MIN = 1
export const MAX = 200
export const STEPS = 1000

export function snap(price: number): number {
  const step = price < 50 ? 0.1 : 0.5
  return Math.min(MAX, Math.max(MIN, Math.round(Math.round(price / step) * step * 100) / 100))
}
/** One press of + or −: always 10 agorot, whatever the price. */
export const nudge = (price: number, dir: 1 | -1) => Math.max(0.1, Math.round((price + dir * 0.1) * 100) / 100)
export const toPrice = (pos: number) => snap(MIN * (MAX / MIN) ** (pos / STEPS))
export const toPos = (price: number) =>
  Math.round((STEPS * Math.log(Math.min(MAX, Math.max(MIN, price)) / MIN)) / Math.log(MAX / MIN))

/** One arrow key on the slider: about 3%, and never less than 10 agorot, which is more than 3% of the cheapest prices. */
export function arrow(price: number, dir: 1 | -1): number {
  const to = toPrice(Math.min(STEPS, Math.max(0, toPos(price) + dir * 5)))
  return Math.min(MAX, Math.max(MIN, (to - price) * dir >= 0.1 - 1e-9 ? to : nudge(price, dir)))
}

/** A typed price: accepts a comma as the decimal mark; null when it is not a usable price. */
export function parsePrice(text: string): number | null {
  const t = text.trim().replace(',', '.')
  if (!/^\d{1,4}(\.\d{0,2})?$/.test(t)) return null
  const n = Number(t)
  return n > 0 ? n : null
}

/** What the player thought the basket costs against its real price, over the products they priced in time. */
export function basket(guesses: Guess[], prices: number[]) {
  let guessed = 0, real = 0, missed = 0
  prices.forEach((p, i) => {
    const g = guesses[i] ?? null
    if (g === null) missed++
    else { guessed += g; real += p }
  })
  return { guessed, real, missed, pct: real ? Math.round(Math.abs(guessed / real - 1) * 100) : null }
}

const square = (p: number) => (p > 100 ? '🎯' : p >= 90 ? '🟩' : p >= 60 ? '🟨' : p >= 30 ? '🟧' : '🟥')

export function shareText(p: Puzzle, guesses: Guess[], title: string, emoji: string, url: string): string {
  const prices = p.items.map(i => i.price)
  const row = prices.map((x, i) => ((guesses[i] ?? null) === null ? '⬛' : square(points(guesses[i], x)))).join('')
  const { pct } = basket(guesses, prices)
  const missed = pct === null ? '' : pct === 0 ? '🧾 ניחשתי את מחיר הסל כמעט בול' : `🧾 פספסתי את מחיר הסל ב־${pct}%`
  return [`המחיר לצרחן #${p.number}`, `${emoji} ${title} · ${total(guesses, prices)} נק׳`, row, missed, url].filter(Boolean).join('\n')
}

export function isPuzzle(x: unknown): x is Puzzle {
  const p = x as Puzzle
  return !!p && typeof p.date === 'string' && Array.isArray(p.items) && p.items.length === ITEMS &&
    p.items.every(i => typeof i.name === 'string' && typeof i.price === 'number' && i.price > 0)
}
