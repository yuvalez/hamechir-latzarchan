import { track } from './metrics'

const GAMES = [
  { id: 'stopper', name: 'סטופר סטאר', line: 'כמה זמן נמשך השיר? שבעה שירים, שבעה ניחושים.', url: 'https://stopper-star.pages.dev/', img: './games/stopper-star.png' },
  { id: 'shem', name: 'שם המשחק', line: 'איזה שם של תינוקות יותר פופולרי? טעות אחת, והמשחק נגמר.', url: 'https://shem-hamischak.pages.dev/', img: './games/shem-hamischak.png' },
  { id: 'tikun', name: 'תיקון לחוק', line: 'איזה פרט בחוק מזויף? חמישה חוקים אמיתיים, כל יום.', url: 'https://tikun-lahok.pages.dev/', img: './games/tikun-lahok.png' },
] as const

/** The sister games, shown the same way in all of them. */
export function More() {
  return (
    <section className="next">
      <h2>עוד משחקים</h2>
      <ul>
        {GAMES.map(g => (
          <li key={g.url}><a className="game" href={g.url} target="_blank" rel="noopener" onClick={() => track(`more_${g.id}`)}>
            <img className="px" src={g.img} alt="" width={64} height={64} />
            <span><b>{g.name}</b>{g.line}</span>
          </a></li>
        ))}
      </ul>
    </section>
  )
}
