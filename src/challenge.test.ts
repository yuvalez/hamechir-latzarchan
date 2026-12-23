import { describe, expect, it } from 'vitest'
// @ts-expect-error plain JavaScript, without types
import worker from '../server/worker.js'
import { challengeUrl, duelText, PLACES, readChallenge, readSource, withoutLink } from './challenge'
import { MAX_TOTAL } from './game'

describe('challenge links', () => {
  it('carry the score to the friend', () => {
    const url = challengeUrl('https://x/', 3, 512, 'ab12cd34-0000')
    expect(url).toBe('https://x/?c=3-512-ab12')
    expect(readChallenge(new URL(url).search)).toEqual({ number: 3, score: 512, tag: 'ab12' })
    expect(challengeUrl('', 3, 512, 'ab12')).toBe('')
  })
  it('take only possible scores', () => {
    expect(readChallenge(`?c=3-${MAX_TOTAL}-ab12`)?.score).toBe(MAX_TOTAL)
    for (const c of ['', '3', '3-512', `3-${MAX_TOTAL + 1}-ab12`, '3--5-ab12', '3-5-<b>x', '3-1e2-ab12']) expect(readChallenge(`?c=${c}`)).toBeNull()
  })
  it('tell where a visit came from', () => {
    expect(['?c=3-512-ab12', '?from=tiktok', '?from=basket', '?from=nowhere', '?c=bad', ''].map(readSource))
      .toEqual(['challenge', 'tiktok', 'basket', null, null, null])
  })
  it('are removed from the address, and nothing else is', () => {
    expect(withoutLink('?c=3-512-ab12&from=x')).toBe('')
    expect(withoutLink('?date=2026-12-21&c=3-512-ab12')).toBe('?date=2026-12-21')
  })
  it('end in a win, a loss or a tie', () => {
    expect(duelText(513, 512).join(' ')).toContain('ניצחת באתגר! 513 מול 512, הפרש של נקודה אחת.')
    expect(duelText(400, 512)[0]).toBe('הפסדת באתגר')
    expect(duelText(0, 0)[0]).toBe('תיקו באתגר!')
  })
})

it('every new count is accepted by the scores service', async () => {
  const saved: unknown[] = []
  const env = {
    LIMIT: { limit: async () => ({ success: true }) },
    DB: { prepare: () => ({ bind: (...row: unknown[]) => row }), batch: async (rows: unknown[][]) => { saved.push(...rows.map(r => r[1])) } },
  }
  const post = (body: object) => worker.fetch(new Request('https://scores/events', {
    method: 'POST', headers: { Origin: 'https://hamechir.pages.dev' }, body: JSON.stringify(body) }), env)
  const names = ['challenge', ...PLACES].map(p => `from_${p}`).concat('duel_done', 'duel_win', 'duel_expired', 'more_stopper', 'more_shem', 'more_tikun')
  expect((await post(Object.fromEntries(names.map(n => [n, 1])))).status).toBe(204)
  expect(saved).toEqual(names)
  expect((await post({ from_nowhere: 1 })).status).toBe(400)
})
