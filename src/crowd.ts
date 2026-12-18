/** How a score compares with everyone else's for the same day. */
export interface Crowd { others: number; below: number; above: number; average: number }

/** The scores service (server/). Without an address the comparison is simply not shown. */
export const SCORES_URL: string = import.meta.env.VITE_SCORES_URL ?? ''

const count = (x: unknown): x is number => Number.isInteger(x) && (x as number) >= 0

const send = (body: string) => fetch(SCORES_URL, {
  method: 'POST', headers: { 'Content-Type': 'application/json' }, body, signal: AbortSignal.timeout(10_000),
})

export async function compare(day: string, game: string, score: number): Promise<Crowd> {
  const body = JSON.stringify({ day, game, score })
  let r = await send(body).catch(() => null)
  if (!r || r.status >= 500) { // one more try; the service counts a game only once
    await new Promise(done => setTimeout(done, 1500))
    r = await send(body)
  }
  if (!r.ok) throw new Error(`status ${r.status}`)
  const c = await r.json() as Crowd
  if (![c.others, c.below, c.above, c.average].every(count)) throw new Error('unexpected answer')
  return c
}

/** The headline and the detail under it. Percentages only once there are enough players for one to mean something. */
export function crowdText({ others, below, above, average }: Crowd): [string, string] {
  if (others === 0) return ['אין עוד אף אחד בתור', 'עוד אין עם מי להשוות. כדאי לחזור מאוחר יותר.']
  const place = `מקום ${above + 1} מתוך ${others + 1} היום`
  const beat = below === 0 ? 'עוד לא עקפת אף אחד.'
    : below === others ? 'עקפת את כולם בינתיים.'
    : others >= 10 ? `הניקוד שלך גבוה משל ${Math.floor((below / others) * 100)}% מהשחקנים האחרים.`
    : `הניקוד שלך גבוה משל ${below} מתוך ${others} שחקנים אחרים.`
  return [place, `${beat} הממוצע היום: ${average}.`]
}

/** crypto.randomUUID is missing on older phones. */
export function newGameId(): string {
  const h = [...crypto.getRandomValues(new Uint8Array(16))].map(b => b.toString(16).padStart(2, '0')).join('')
  return [h.slice(0, 8), h.slice(8, 12), h.slice(12, 16), h.slice(16, 20), h.slice(20)].join('-')
}
