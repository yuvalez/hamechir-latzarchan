import { describe, expect, it } from 'vitest'
import { crowdText, gamesText, kind, newGameId, tallyText } from './crowd'
import { clock, israelDay, nextMidnight, previousDay } from './day'
import { arrow, basket, cartShareText, closest, guessedHigh, isPuzzle, marks, nudge, outcome, parsePrice, points, shareText, shelfOf, shopper, snap, STEPS, sumAgorot, toPos, toPrice, total, type Guess, type Puzzle } from './game'
import { quip, QUIPS } from './quips'
import { lines, SHOPPERS } from './shoppers'
import { load, secondsLeft, playedBefore, setPick, skipCart, streak, timesMet, type Plays } from './store'

const TEN = Array<number>(7).fill(10)

describe('points', () => {
  it('gives 100 within 2% either way', () => {
    for (const g of [10.2, 10.1, 9.9, 10 / 1.02]) expect(points(g, 10)).toBe(100)
  })
  it('reaches 0 at double and half, and treats both sides alike', () => {
    for (const g of [20, 5, 50, 1]) expect(points(g, 10)).toBe(0)
    expect(points(15, 10)).toBe(points(10 / 1.5, 10))
    expect(points(12, 10)).toBeGreaterThan(points(13, 10))
  })
  it('adds a bonus only for the exact price', () => {
    for (const p of [10, 29.9, 4.2, 63.9, 114.9]) expect(points(p, p)).toBe(150)
    for (const [g, p] of [[10.01, 10], [30, 29.9], [63.8, 63.9], [115, 114.9]]) expect(points(g, p)).toBe(100)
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
    expect(shopper([null, null, 10.2, 10.2, 10.2, 10.2, 10.2], TEN)).toBe('coupons')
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
  it('moves by exactly 10 agorot at any price', () => {
    for (const p of [1, 12.94, 19.9, 20, 49.9, 63, 199.9, 250]) {
      expect(nudge(p, 1)).toBeCloseTo(p + 0.1, 10)
      expect(nudge(p, -1)).toBeCloseTo(p - 0.1, 10)
    }
    expect(nudge(0.1, -1)).toBe(0.1)
  })
  it('can reach the exact price with the slider and a few presses of + or −, at any shelf price', () => {
    const stops = Array.from({ length: STEPS + 1 }, (_, i) => toPrice(i))
    for (let a = 10; a <= 1990; a++) {
      const price = a / 10
      let at = stops.reduce((best, s) => (Math.abs(s - price) < Math.abs(best - price) ? s : best))
      for (let press = 0; press < 9 && points(at, price) !== 150; press++) at = nudge(at, at < price ? 1 : -1)
      expect(points(at, price), `${price}`).toBe(150)
    }
  })
  it('always moves with the arrow keys, inside the slider', () => {
    for (let a = 10; a <= 2000; a++) {
      const p = a / 10
      if (p < 200) expect(arrow(p, 1)).toBeGreaterThan(p)
      if (p > 1) expect(arrow(p, -1)).toBeLessThan(p)
    }
    expect([arrow(200, 1), arrow(1, -1)]).toEqual([200, 1])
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
  expect(shareText(p, g, 'צייד', '✂️', '')).toBe(`המחיר לצרחן #3\n✂️ צייד · ${total(g, TEN)} נק׳\n🎯🟨🟧🟥⬛🎯🎯\n🧾 פספסתי את מחיר הסל ב־45%\nמי עוקף אותי?`)
  expect(marks(g, TEN).join('')).toBe('🎯🟨🟧🟥⬛🎯🎯')
  expect(shareText(p, TEN, 'צייד', '✂️', '')).toContain('כמעט בול')
  expect(shareText(p, Array(7).fill(null), 'צייד', '✂️', '')).not.toContain('🧾')
})

it('adds up the basket without the products that timed out', () => {
  expect(basket([8, null, 12], [10, 50, 20])).toEqual({ guessed: 20, real: 30, missed: 1, pct: 33 })
  expect(basket([null], [10]).pct).toBeNull()
})

describe('סל ב־100', () => {
  const items = Array.from({ length: 12 }, (_, i) => ({ id: `${(i * 5) % 12}`.padStart(2, '0'), name: 'במבה', size: '', cat: 'snacks', img: null, price: 10 }))
  const day: Puzzle = { number: 3, date: '2026-12-20', chain: 'x', branch: 'y', pricesFrom: '', items: items.slice(0, 7), extras: items.slice(7) }
  it('adds prices without rounding errors', () => {
    expect(sumAgorot([0.1, 0.2, 99.7])).toBe(10000)
    expect(sumAgorot(Array(10).fill(8.9))).toBe(8900)
  })
  it('wins from 95 to 100', () => {
    expect([0, 9499, 9500, 9999, 10000, 10001].map(outcome)).toEqual(['under', 'under', 'win', 'win', 'exact', 'over'])
  })
  it('finds the closest basket, checked against every possible one', () => {
    const prices = [29.9, 7.9, 14.9, 6.7, 49.9, 19.9, 4.2, 10.9, 23, 5.5, 63.9, 114.9]
    let best = 0
    for (let set = 0; set < 4096; set++) {
      const sum = sumAgorot(prices.filter((_, i) => set & (1 << i)))
      if (sum <= 10000) best = Math.max(best, sum)
    }
    expect(closest(prices)).toBe(best)
    expect(closest([120, 130])).toBe(0)
  })
  it('mixes the new products in, and is off for a day without proper extras', () => {
    const ids = shelfOf(day)!.map(i => i.id)
    expect([new Set(ids).size, ids]).toEqual([12, [...ids].sort()])
    for (const extras of [undefined, [], items.slice(8), [...items.slice(8), null], 'x']) {
      const p = { ...day, extras } as Puzzle
      expect([isPuzzle(p), shelfOf(p)]).toEqual([true, null])
    }
  })
  it('changes the basket only until the till', () => {
    const one = setPick({ picks: [], done: false }, 'a', true)
    expect([one.picks, setPick(one, 'a', false).picks]).toEqual([['a'], []])
    expect(setPick({ picks: ['a'], done: true }, 'b', true).picks).toEqual(['a'])
  })
  it('ends when skipped, but never undoes a finished basket', () => {
    const skipped = skipCart({ picks: ['a'], done: false })
    expect(skipped).toEqual({ picks: [], done: true, skipped: true })
    expect(skipCart()).toEqual(skipped)
    expect(setPick(skipped, 'b', true)).toBe(skipped)
    const paid = { picks: ['a'], done: true }
    expect(skipCart(paid)).toBe(paid)
  })
  it('gives the same basket when a change is applied twice', () => {
    const twice = (picks: string[], on: boolean) => setPick(setPick({ picks, done: false }, 'a', on), 'a', on).picks
    expect([twice([], true), twice(['a'], false)]).toEqual([['a'], []])
  })
  it('shares the total only', () => {
    expect(cartShareText(3, 9640, 'https://x/')).toBe('🛒 סל ב־100 #3\nהגעתי ל־₪96.40 🏆\nhttps://x/')
    expect(cartShareText(3, 8000, '')).toBe('🛒 סל ב־100 #3\nהגעתי ל־₪80.00')
    expect(cartShareText(3, 10420, '')).toContain('עברתי את ה־100: ₪104.20')
    expect(cartShareText(3, 10000, '')).toContain('בול')
  })
})

it('does not count a challenge that was only opened as an earlier game', () => {
  const rival = { score: 5, tag: 'ab12' }
  expect(playedBefore({ '2026-12-19': { guesses: [], shownAt: null, rival } }, '2026-12-20')).toBe(false)
  expect(playedBefore({ '2026-12-19': { guesses: [], shownAt: 5 } }, '2026-12-20')).toBe(true)
  expect(playedBefore({ '2026-12-20': { guesses: [5], shownAt: null } }, '2026-12-20')).toBe(false)
})

describe('how others guessed a product', () => {
  it('sorts a guess', () => {
    expect([kind(5, 10), kind(15, 10), kind(10.1, 10), kind(10, 10), kind(null, 10)]).toEqual(['low', 'high', 'high', 'hit', 'none'])
  })
  it('says nothing before three others, then counts, then percentages', () => {
    expect(tallyText({ low: 1, high: 1, hit: 0 }, 'low')).toBe('')
    expect(tallyText({ low: 3, high: 1, hit: 1 }, 'low')).toBe('שאר השחקנים: 3 מתוך 5 ניחשו נמוך מדי, אחד מתוך 5 פגע בול')
    expect(tallyText({ low: 25, high: 71, hit: 4 }, 'low')).toBe('שאר השחקנים: 71% ניחשו גבוה מדי, 4% פגעו בול')
    expect(tallyText({ low: 500, high: 1, hit: 1 }, 'low')).toContain('99% ניחשו נמוך מדי, פחות מ־1% פגעו בול')
  })
  it('handles nobody and everybody hitting', () => {
    expect(tallyText({ low: 3, high: 0, hit: 0 }, 'hit')).toContain('רק לך יצא בול')
    expect(tallyText({ low: 3, high: 0, hit: 0 }, 'none')).toContain('אף אחד לא פגע בול')
    expect(tallyText({ low: 0, high: 0, hit: 3 }, 'low')).toBe('כל האחרים פגעו בול')
  })
})

describe('jokes after a guess', () => {
  it('comes only for a perfect match, double, half or no time', () => {
    const at = (g: Guess) => quip(3, [g], TEN, 0)
    expect(QUIPS.hit).toContain(at(10))
    expect(QUIPS.high).toContain(at(20))
    expect(QUIPS.low).toContain(at(5))
    expect(QUIPS.none).toContain(at(null))
    for (const g of [10.2, 19.9, 5.1]) expect(at(g)).toBeNull()
  })
  it('comes at most twice a game, never the same one', () => {
    for (let day = 1; day <= 6; day++) {
      const all = TEN.map((_, i) => quip(day, Array<Guess>(7).fill(50), TEN, i))
      expect(all.map(Boolean)).toEqual([true, true, false, false, false, false, false])
      expect(all[0]).not.toBe(all[1])
    }
  })
})

describe('result texts', () => {
  it('has different ones for every shopper', () => {
    const all = SHOPPERS.flatMap(s => [...s.roasts, ...s.abouts])
    expect(new Set(all).size).toBe(all.length)
  })
  it('changes the joke and the description each time a shopper comes back, and starts over at the end', () => {
    for (const s of SHOPPERS) {
      expect(new Set(s.roasts.map((_, n) => lines(s, n).roast)).size).toBe(s.roasts.length)
      expect(lines(s, 1).about).not.toBe(lines(s, 0).about)
      expect(lines(s, s.roasts.length).roast).toBe(s.roasts[0])
    }
  })
  it('counts only earlier days with the same shopper', () => {
    const got = (shopper: 'milk' | 'phone') => ({ guesses: [], shownAt: null, result: { score: 1, shopper } })
    const plays: Plays = { '2026-12-18': got('milk'), '2026-12-19': got('phone'), '2026-12-20': got('milk'), '2026-12-21': got('milk') }
    expect(timesMet(plays, '2026-12-20', 'milk')).toBe(1)
  })
})

describe('comparison with other players', () => {
  const text = (others: number, below: number, above: number, score = 400) => crowdText({ others, below, above, average: 400 }, score).join(' ')
  it('welcomes the first player of the day', () => expect(text(0, 0, 0)).toContain('פתחת את הקופה היום!'))
  it('compares with the average until twenty have finished', () => {
    expect(text(18, 2, 1, 450)).toBe('מעל הממוצע היום הפרש של 50 נקודות. הממוצע היום: 400.')
    expect(text(18, 2, 1, 399)).toBe('מתחת לממוצע היום הפרש של נקודה אחת. הממוצע היום: 400.')
    expect(text(1, 0, 0)).toContain('בדיוק בממוצע')
  })
  it('tells only the percentage and the average from twenty', () => {
    expect(text(19, 2, 1)).toBe('עקפת 10% מהשחקנים היום הממוצע היום: 400.')
    expect(text(19, 0, 19)).toBe('עוד לא עקפת אף אחד היום הממוצע היום: 400.')
    expect(text(19, 19, 0)).toBe('עקפת את כולם בינתיים! הממוצע היום: 400.')
    expect(text(200, 1, 199)).toContain('פחות מ־1%')
  })
  it('never rounds up to 100%', () => expect(text(200, 199, 1)).toContain('99%'))
  it('tells the number of games from a hundred', () => {
    expect([gamesText(null), gamesText(99)]).toEqual(['', ''])
    expect(gamesText(1234)).toBe('1,234')
  })
  it('makes a new id for every game', () => {
    expect(newGameId()).toMatch(/^[0-9a-f]{8}(-[0-9a-f]{4}){3}-[0-9a-f]{12}$/)
    expect(newGameId()).not.toBe(newGameId())
  })
})
