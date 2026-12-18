import { describe, expect, it } from 'vitest'
import { clock, israelDay, nextMidnight, previousDay } from './day'
import { guessedHigh, isPuzzle, parsePrice, points, shareText, shopper, snap, toPos, toPrice, total, type Guess, type Puzzle } from './game'
import { SHOPPERS } from './shoppers'
import { load, secondsLeft, streak, type Plays } from './store'

const TEN = Array<number>(7).fill(10)

describe('points', () => {
  it('gives 100 within 2% either way', () => {
    for (const g of [10, 10.2, 10 / 1.02]) expect(points(g, 10)).toBe(100)
  })
  it('reaches 0 at double and half, and treats both sides alike', () => {
    for (const g of [20, 5, 50, 1]) expect(points(g, 10)).toBe(0)
    expect(points(15, 10)).toBe(points(10 / 1.5, 10))
    expect(points(12, 10)).toBeGreaterThan(points(13, 10))
  })
  it('gives nothing for a timeout', () => expect(points(null, 10)).toBe(0))
})

describe('shopper', () => {
  const all = (g: Guess) => Array<Guess>(7).fill(g)
  it('follows the score bands and the direction', () => {
    expect(shopper(all(10), TEN)).toBe('cashier')
    expect(shopper(all(12), TEN)).toBe('coupons')
    expect(shopper(all(14), TEN)).toBe('hungry')
    expect(shopper(all(10 / 1.4), TEN)).toBe('milk')
    expect(shopper(all(16), TEN)).toBe('tourist')
    expect(shopper(all(10 / 1.6), TEN)).toBe('nostalgic')
    expect(shopper(all(30), TEN)).toBe('screamer')
  })
  it('puts three timeouts first, but not two', () => {
    expect(shopper([null, null, null, 10, 10, 10, 10], TEN)).toBe('phone')
    expect(shopper([null, null, 10, 10, 10, 10, 10], TEN)).toBe('coupons')
  })
  it('breaks ties by the larger error', () => {
    const prices = [10, 10]
    expect(guessedHigh([18, 9], prices)).toBe(true)
    expect(guessedHigh([11, 6], prices)).toBe(false)
  })
  it('gives every result exactly one known shopper, and all eight can happen', () => {
    const seen = new Set<string>()
    const known = new Set(SHOPPERS.map(s => s.id))
    let x = 7
    const rnd = () => (x = (x * 48271) % 2147483647) / 2147483647
    for (let n = 0; n < 20000; n++) {
      const spread = rnd() * 1.2
      const lean = rnd() - 0.5
      const g = TEN.map(p => (rnd() < 0.08 ? null : p * Math.exp((rnd() - 0.5 + lean) * spread)))
      const s = shopper(g, TEN)
      expect(known.has(s)).toBe(true)
      seen.add(s)
    }
    expect(seen.size).toBe(8)
  })
})

describe('price input', () => {
  it('survives the trip through the slider', () => {
    for (const p of [1, 3.9, 12.9, 24.5, 60, 200]) expect(Math.abs(toPrice(toPos(p)) / p - 1)).toBeLessThan(0.02)
    expect([toPrice(0), toPrice(1000)]).toEqual([1, 200])
    expect(snap(12.94)).toBe(12.9)
  })
  it('reads typed prices', () => {
    expect([parsePrice('12.90'), parsePrice('12,9'), parsePrice('5.')]).toEqual([12.9, 12.9, 5])
    for (const t of ['', '0', 'abc', '-4', '1.234', '1e3']) expect(parsePrice(t)).toBeNull()
  })
})

describe('Israeli day', () => {
  it('changes at midnight in Israel, not UTC', () => {
    expect(israelDay(Date.parse('2026-12-18T21:59:59Z'))).toBe('2026-12-18')
    expect(israelDay(Date.parse('2026-12-18T22:00:00Z'))).toBe('2026-12-19')
  })
  it('finds midnight, including on clock-change days', () => {
    expect(nextMidnight(Date.parse('2026-12-18T10:00:00Z'))).toBe(Date.parse('2026-12-18T22:00:00Z'))
    expect(nextMidnight(Date.parse('2027-03-25T22:30:00Z'))).toBe(Date.parse('2027-03-26T21:00:00Z'))
    expect(nextMidnight(Date.parse('2026-10-24T21:30:00Z'))).toBe(Date.parse('2026-10-25T22:00:00Z'))
  })
  it('formats and steps', () => {
    expect(clock(3_661_000)).toBe('01:01:01')
    expect(previousDay('2027-01-01')).toBe('2026-12-31')
  })
})

describe('saved games', () => {
  const done = { guesses: [], shownAt: null, result: { score: 1, shopper: 'screamer' as const } }
  it('counts the streak through yesterday until today is finished', () => {
    const p: Plays = { '2026-12-16': done, '2026-12-17': done }
    expect(streak(p, '2026-12-18')).toBe(2)
    expect(streak({ ...p, '2026-12-18': done }, '2026-12-18')).toBe(3)
    expect(streak(p, '2026-12-19')).toBe(0)
  })
  it('ignores damaged storage', () => {
    for (const raw of ['{', '[]', 'null', '{"a":1}']) expect(load({ getItem: () => raw })).toEqual({})
  })
  it('keeps the clock running across a refresh', () => {
    expect(secondsLeft(1000, 11_000)).toBe(20)
    expect(secondsLeft(1000, 99_000)).toBeLessThan(0)
  })
})

it('shares without giving prices away', () => {
  const items = TEN.map((price, i) => ({ id: `${i}`, name: 'במבה', size: '', cat: 'snacks', img: null, price }))
  const p: Puzzle = { number: 3, date: '2026-12-20', chain: 'x', branch: 'y', pricesFrom: '', items }
  expect(isPuzzle(p)).toBe(true)
  expect(isPuzzle({ ...p, items: items.slice(1) })).toBe(false)
  const g: Guess[] = [10, 12, 15, 30, null, 10, 10]
  expect(shareText(p, g, 'צייד', '✂️', '')).toBe(`המחיר לצרחן #3\n✂️ צייד · ${total(g, TEN)}/700\n🟩🟨🟧🟥⬛🟩🟩`)
})
