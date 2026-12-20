import { perfect, type Guess } from './game'

/** Jokes for the guesses people already react to: a perfect match, at least double, half or less, and no time left. Ordinary guesses get none. */
export const QUIPS = {
  hit: [
    'בול! המדבקה הועתקה ממך.',
    'בול! הסורק מבקש ממך שיעור פרטי.',
    'בול! זה כבר לא ניחוש, זה מידע פנים.',
    'בול! המנהל רוצה לדעת מי הדליף.',
    'בול! מסתבר שמישהו פה ישן בסניף.',
    'בול! גם הקופאית הרימה גבה.',
  ],
  high: [
    'במחיר הזה המוצר אמור לבוא עם מלצר.',
    'במחיר הזה כבר צריך משכנתה.',
    'הספק שמע את הניחוש שלך והזמין חופשה.',
    'במחיר הזה היו שומרים אותו בכספת.',
    'במחיר הזה מגיע לו שטיח אדום עד הקופה.',
    'אולי בשדה התעופה. פה זה עולה פחות.',
  ],
  low: [
    'במחיר הזה גם הספק היה קונה.',
    'המחיר הזה יצא לפנסיה מזמן.',
    'במחיר הזה מקבלים רק את המדבקה.',
    'הלוואי. כולנו היינו באים איתך.',
    'במחיר הזה היה פה תור עד הכביש.',
    'זה בערך המחיר של השקית.',
  ],
  none: [
    'נגמר הזמן. המוצר פג תוקף בזמן שחשבת.',
    'נגמר הזמן. התור מאחוריך מחא כפיים.',
    'נגמר הזמן. המחיר בינתיים עלה.',
    'נגמר הזמן. גם המבצע.',
    'נגמר הזמן. מישהו אחר כבר לקח את האחרון.',
    'נגמר הזמן. האורות בסניף כבו.',
  ],
}
const MOST = 2 // in one game, so a bad round is not seven jokes about it

const moment = (guess: Guess, price: number): keyof typeof QUIPS | null =>
  guess === null ? 'none' : perfect(guess, price) ? 'hit' : guess >= price * 2 ? 'high' : guess <= price / 2 ? 'low' : null

/** The joke for one product of puzzle `number`, or null. Two in a game always differ, and so do those of neighbouring days. */
export function quip(number: number, guesses: Guess[], prices: number[], index: number): string | null {
  const now = moment(guesses[index], prices[index])
  const before = guesses.slice(0, index).filter((g, i) => moment(g, prices[i])).length
  if (!now || before >= MOST) return null
  return QUIPS[now][(number * MOST + before) % QUIPS[now].length]
}
