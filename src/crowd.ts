import { perfect, type Guess } from './game'

/** How a score compares with everyone else's for the same day. */
export interface Crowd { others: number; below: number; above: number; average: number }

/** The scores service (server/). Without an address the comparison is simply not shown. */
export const SCORES_URL: string = import.meta.env.VITE_SCORES_URL ?? ''

const count = (x: unknown): x is number => Number.isInteger(x) && (x as number) >= 0

const send = (body: string, path = '') => fetch(SCORES_URL + path, {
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

/** How everyone guessed one product today, this player included. */
export interface Tally { low: number; high: number; hit: number }
export type Kind = keyof Tally | 'none'

export const kind = (guess: Guess, price: number): Kind =>
  guess === null ? 'none' : perfect(guess, price) ? 'hit' : guess > price ? 'high' : 'low'

/** Counts one guess and returns the others'. Null when unavailable; never retried, so a guess is not counted twice. */
export async function tell(day: string, item: number, mine: Kind): Promise<Tally | null> {
  if (!SCORES_URL) return null
  try {
    const r = await send(JSON.stringify({ day, item, kind: mine }), 'guess')
    const t = await r.json() as Tally
    if (!r.ok || ![t.low, t.high, t.hit].every(count)) return null
    return mine === 'none' ? t : { ...t, [mine]: Math.max(0, t[mine] - 1) }
  } catch {
    return null
  }
}

/** One line about the others' guesses; empty until there are three, and in percentages from ten. */
export function tallyText({ low, high, hit }: Tally, mine: Kind): string {
  const all = low + high + hit
  if (all < 3) return ''
  if (hit === all) return 'כל האחרים פגעו בול'
  const some = (n: number, one: string, many: string) =>
    all < 10 ? (n === 1 ? `אחד מתוך ${all} ${one}` : `${n} מתוך ${all} ${many}`)
    : n / all < 0.01 ? `פחות מ־1% ${many}` : `${Math.floor((n / all) * 100)}% ${many}`
  const way = low >= high ? 'נמוך' : 'גבוה'
  const most = some(Math.max(low, high), `ניחש ${way} מדי`, `ניחשו ${way} מדי`)
  const hits = hit > 0 ? some(hit, 'פגע בול', 'פגעו בול') : mine === 'hit' ? 'רק לך יצא בול' : 'אף אחד לא פגע בול'
  return `שאר השחקנים: ${most}, ${hits}`
}

/** crypto.randomUUID is missing on older phones. */
export function newGameId(): string {
  const h = [...crypto.getRandomValues(new Uint8Array(16))].map(b => b.toString(16).padStart(2, '0')).join('')
  return [h.slice(0, 8), h.slice(8, 12), h.slice(12, 16), h.slice(16, 20), h.slice(20)].join('-')
}
