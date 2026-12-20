/** Links that bring players: a friend's score to beat, or the place where the link was posted. */
import { MAX_TOTAL } from './game'

/** The score to beat. `tag` is the start of that game's random id, so players opening their own link are not challenged by themselves. */
export interface Rival { score: number; tag: string }

/** `?from=` values that are counted. The scores service takes only these, so deploy it before posting a link with a new one. */
export const PLACES = ['whatsapp', 'facebook', 'instagram', 'tiktok', 'x', 'press', 'basket'] as const
export type Source = 'challenge' | (typeof PLACES)[number]

const LINK = /^(\d{1,5})-(\d{1,4})-([0-9a-f]{4})$/

export const challengeUrl = (site: string, number: number, score: number, game: string) =>
  site && `${site}?c=${number}-${score}-${game.slice(0, 4)}`

/** The challenge in an address, or null. Anyone can write such a link, so only a possible score is taken. */
export function readChallenge(search: string): (Rival & { number: number }) | null {
  const m = LINK.exec(new URLSearchParams(search).get('c') ?? '')
  return m && Number(m[2]) <= MAX_TOTAL ? { number: Number(m[1]), score: Number(m[2]), tag: m[3] } : null
}

export function readSource(search: string): Source | null {
  if (readChallenge(search)) return 'challenge'
  const from = new URLSearchParams(search).get('from')
  return PLACES.find(p => p === from) ?? null
}

/** The address without what was read from it, so copying it does not pass on someone else's challenge. */
export function withoutLink(search: string): string {
  const q = new URLSearchParams(search)
  q.delete('c')
  q.delete('from')
  return q.size ? `?${q}` : ''
}

/** The headline and the detail under it, once both scores are known. */
export function duelText(mine: number, theirs: number): [string, string] {
  const gap = Math.abs(mine - theirs)
  if (gap === 0) return ['תיקו באתגר!', `${mine} נקודות לשני הצדדים. מחר שובר שוויון.`]
  const by = `${mine} מול ${theirs}, הפרש של ${gap === 1 ? 'נקודה אחת' : `${gap} נקודות`}.`
  return mine > theirs ? ['ניצחת באתגר!', `${by} מגיע להם לדעת.`] : ['הפסדת באתגר', `${by} אפשר לדרוש ספירה חוזרת בקופה.`]
}
