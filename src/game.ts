export interface Item { id: string; name: string; size: string; cat: string; img: string | null; price: number }
export interface Puzzle { number: number; date: string; chain: string; branch: string; pricesFrom: string; items: Item[]
  /** Five more products for the basket game; days published before it have none. */
  extras?: Item[] }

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

/** Exactly the price, to the agora. */
export const perfect = (guess: Guess, price: number) => guess !== null && Math.round(guess * 100) === Math.round(price * 100)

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

export type Mark = '🎯' | '🟩' | '🟨' | '🟧' | '🟥' | '⬛'
const square = (p: number): Mark => (p > 100 ? '🎯' : p >= 90 ? '🟩' : p >= 60 ? '🟨' : p >= 30 ? '🟧' : '🟥')

/** One square for each product: how close the guess was, or black when the time ran out. */
export const marks = (guesses: Guess[], prices: number[]): Mark[] =>
  prices.map((x, i) => ((guesses[i] ?? null) === null ? '⬛' : square(points(guesses[i], x))))

export function shareText(p: Puzzle, guesses: Guess[], title: string, emoji: string, url: string): string {
  const prices = p.items.map(i => i.price)
  const row = marks(guesses, prices).join('')
  const { pct } = basket(guesses, prices)
  const missed = pct === null ? '' : pct === 0 ? '🧾 ניחשתי את מחיר הסל כמעט בול' : `🧾 פספסתי את מחיר הסל ב־${pct}%`
  return [`המחיר לצרחן #${p.number}`, `${emoji} ${title} · ${total(guesses, prices)} נק׳`, row, missed, 'מי עוקף אותי?', url].filter(Boolean).join('\n')
}

// The basket game, סל ב־100. Sums are in whole agorot, so 0.1 + 0.2 cannot push a basket over. Same numbers in pipeline/build.py.
export const EXTRAS = 5
export const TARGET = 10000
export const WIN = 9500

export const sumAgorot = (prices: number[]) => prices.reduce((sum, p) => sum + Math.round(p * 100), 0)

export type Outcome = 'exact' | 'win' | 'under' | 'over'
export const outcome = (agorot: number): Outcome =>
  agorot > TARGET ? 'over' : agorot === TARGET ? 'exact' : agorot >= WIN ? 'win' : 'under'

/** The largest basket these prices allow without going over, in agorot. */
export function closest(prices: number[]): number {
  let sums = new Set([0])
  for (const p of prices) sums = new Set([...sums, ...[...sums].map(s => s + Math.round(p * 100)).filter(s => s <= TARGET)])
  return Math.max(...sums)
}

/** The twelve products to choose from, in an order that does not tell which are new; null when the day has no basket game. */
export function shelfOf(p: Puzzle): Item[] | null {
  const extras: unknown = p.extras
  if (!Array.isArray(extras) || extras.length !== EXTRAS || !extras.every(isItem)) return null
  return [...p.items, ...extras].sort((a, b) => (a.id < b.id ? -1 : 1))
}

export function cartShareText(number: number, agorot: number, url: string): string {
  const sum = `₪${(agorot / 100).toFixed(2)}`
  const end = outcome(agorot)
  const line = end === 'over' ? `עברתי את ה־100: ${sum} 😱` : end === 'exact' ? `בול ${sum} 🎯` : `הגעתי ל־${sum}${end === 'win' ? ' 🏆' : ''}`
  return [`🛒 סל ב־100 #${number}`, line, url].filter(Boolean).join('\n')
}

const isItem = (x: unknown): x is Item => {
  const i = x as Item
  return !!i && typeof i.id === 'string' && typeof i.name === 'string' && typeof i.price === 'number' && i.price > 0
}

export function isPuzzle(x: unknown): x is Puzzle {
  const p = x as Puzzle
  return !!p && typeof p.date === 'string' && Array.isArray(p.items) && p.items.length === ITEMS &&
    p.items.every(i => typeof i.name === 'string' && typeof i.price === 'number' && i.price > 0)
}
