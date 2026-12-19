import { expect, it } from 'vitest'
import { handover } from './handover'
import type { Play } from './store'

const link = (x: unknown) => '#history=' + encodeURIComponent(JSON.stringify(x))
const done = (score: number): Play => ({ guesses: [1, 2, 3, 4, 5, null, 7], shownAt: null, result: { score, shopper: 'milk' }, game: 'a'.repeat(36), cart: { picks: ['x'], done: true } })
const open: Play = { guesses: [1], shownAt: 5 }

it('brings old games over', () => {
  expect(handover(link({ '2026-12-18': done(1), '2026-12-19': open }), {})).toEqual({ '2026-12-18': done(1), '2026-12-19': open })
})
it('keeps a game played here, unless only the old one was finished', () => {
  const d = '2026-12-19'
  expect(handover(link({ [d]: done(1) }), { [d]: done(2) })).toEqual({ [d]: done(2) })
  expect(handover(link({ [d]: open }), { [d]: { ...open, guesses: [9] } })).toEqual({ [d]: { ...open, guesses: [9] } })
  expect(handover(link({ [d]: done(1) }), { [d]: open })).toEqual({ [d]: done(1) })
})
it('takes nothing from other, damaged or invented links', () => {
  for (const h of ['', '#x', '#history=', '#history=%', '#history=null']) expect(handover(h, {})).toBeNull()
  const d = '2026-12-19'
  for (const bad of [null, 1, {}, { ...open, guesses: ['1'] }, { ...open, guesses: Array(8).fill(1) }, { ...open, shownAt: 'x' },
    { ...done(1), result: { score: 1, shopper: 'nobody' } }, { ...open, result: done(1).result }]) expect(handover(link({ [d]: bad }), {})).toEqual({})
  expect(handover(link({ '2027-01-05': done(1) }), {})).toEqual({})
})
