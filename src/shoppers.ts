import type { ShopperId } from './game'

export interface Shopper { id: ShopperId; name: string; roast: string; alt: string; emoji: string; ready: boolean }

/** `ready` marks shoppers whose pixel art exists in public/shoppers. */
export const SHOPPERS: Shopper[] = [
  { id: 'cashier', name: 'הקופאית המיתולוגית', emoji: '👑', ready: true,
    roast: 'את הברקוד של הקוטג׳ שרת לילדים כשיר ערש.', alt: 'קופאית מעבירה מוצרים בקופה בלי להסתכל' },
  { id: 'coupons', name: 'צייד המבצעים', emoji: '✂️', ready: true,
    roast: 'חסכת 4 שקלים. זה לקח לך רק שלוש שעות.', alt: 'איש עם כובע צהוב ומספריים, קבור בערימת קופונים' },
  { id: 'hungry', name: 'באתי רעב', emoji: '🛒', ready: true,
    roast: 'הכול נראה לך יקר, ובכל זאת הכול בעגלה.', alt: 'קונה רעב דוחף עגלה עמוסה מדי' },
  { id: 'milk', name: 'רק באתי לקנות חלב', emoji: '🥛', ready: true,
    roast: 'היה נדמה לך שייצא זול. הקופה חשבה אחרת.', alt: 'קונה עמוס במוצרים, ובידו קרטון חלב אחד' },
  { id: 'tourist', name: 'התייר', emoji: '📸', ready: true,
    roast: 'שילמת כפול, אבל לפחות יש לך תמונה עם החומוס.', alt: 'תייר מצלם קופסת חומוס' },
  { id: 'nostalgic', name: 'בזמני זה עלה שקל', emoji: '📻', ready: true,
    roast: '1985 התקשרה. היא רוצה את המחירים שלה בחזרה.', alt: 'קונה עם ארנק ישן בוהה בתג מחיר' },
  { id: 'screamer', name: 'הצרחן', emoji: '😱', ready: true,
    roast: 'כמה?! כל הסניף שמע אותך, כולל המחסן.', alt: 'איש אדום מכעס צורח ליד הקופה על קבלה ארוכה' },
  { id: 'phone', name: 'רק שנייה, אני בטלפון', emoji: '📱', ready: true,
    roast: 'המעבר חסום, התור מאחוריך, והמחיר ברח.', alt: 'קונה מדבר בטלפון וחוסם את המעבר' },
]

export const byId = Object.fromEntries(SHOPPERS.map(s => [s.id, s])) as Record<ShopperId, Shopper>
