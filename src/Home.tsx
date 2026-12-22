import { useEffect, useState } from 'react'
import { allGames, gamesText, SCORES_URL } from './crowd'
import { track } from './metrics'
import type { Rival } from './challenge'
import { BONUS, type Puzzle } from './game'
import { More } from './More'
import { streak, type Plays } from './store'

const longDate = (day: string) =>
  new Intl.DateTimeFormat('he-IL', { weekday: 'long', day: 'numeric', month: 'long', timeZone: 'UTC' }).format(new Date(`${day}T12:00:00Z`))

interface Props {
  loaded: 'loading' | 'missing' | 'offline' | 'ready'
  puzzle: Puzzle | null
  plays: Plays
  day: string
  rival?: Rival
  expired: boolean
  started: boolean
  onPlay: () => void
  onRetry: () => void
}

export function Home({ loaded, puzzle, plays, day, rival, expired, started, onPlay, onRetry }: Props) {
  const days = streak(plays, day)
  const [games, setGames] = useState<string | null>(null) // null while loading
  useEffect(() => { void allGames().then(n => setGames(gamesText(n))) }, [])
  return (
    <main className="home">
      <p className="banner">{games === '' ? 'פה צורחים על המחירים. עכשיו תורך!' : games && <><b>{games}</b> קניות כבר נגמרו פה בצרחות. עכשיו תורך!</>}</p>
      <div className="store">
        <img className="px" src="./store.png" alt="" width={180} height={150} />
        <h1>המחיר לצרחן</h1>
        <picture>
          <source srcSet="./shoppers/screamer.png" media="(prefers-reduced-motion: reduce)" />
          <img className="px mascot" src="./shoppers/screamer.gif" alt="" width={64} height={64} />
        </picture>
      </div>
      <section className="sheet">
        {rival ? (
          <section className="crowd duel">
            <b>יש לך אתגר!</b>
            <p>הניקוד שצריך לעקוף היום: <strong>{rival.score}</strong>. אותם מוצרים, אותם מחירים.</p>
          </section>
        ) : expired && (
          <section className="crowd duel">
            <b>האתגר הזה כבר נסגר</b>
            <p>הוא היה על מוצרים של יום אחר. אפשר לשחק היום ולשלוח אתגר חדש.</p>
          </section>
        )}
        <p className="lead">שבעה מוצרים, שבעה ניחושים. בסוף מגלים איזה קונה יצא לך היום.</p>
        {puzzle && (
          <p className="today">
            <b>{longDate(day)} · #{puzzle.number}</b>
            <span>היום קונים ב{puzzle.chain}, סניף {puzzle.branch}</span>
          </p>
        )}
        {loaded === 'loading' && <p className="today" role="status">פותחים את הסניף…</p>}
        {loaded === 'missing' && <p className="today" role="status">הסניף סגור היום: אין חידה לתאריך הזה. אפשר לנסות שוב מחר.</p>}
        {loaded === 'offline' && <p className="today" role="alert">לא הצלחנו לטעון את החידה. כדאי לבדוק את החיבור ולנסות שוב.</p>}
        {loaded === 'offline'
          ? <button className="go" onClick={onRetry}>לנסות שוב</button>
          : <button className="go" onClick={onPlay} disabled={!puzzle}>{started ? 'להמשיך במשחק' : 'נכנסים לסופר'}</button>}
        {days > 0 && <p className="streak">{days === 1 ? 'יום אחד ברצף' : `${days} ימים ברצף`}. משחקים היום כדי לא לשבור אותו.</p>}
        <details onToggle={e => e.currentTarget.open && track('help')}>
          <summary>איך משחקים</summary>
          <ul>
            <li>לכל מוצר יש 30 שניות וניחוש אחד. נגמר הזמן? אפס נקודות.</li>
            <li>עד 2% מהמחיר מקבלים 100 נקודות. ככל שמתרחקים יש פחות, ובכפול או בחצי כבר אין כלום.</li>
            <li>בול! ניחוש של המחיר המדויק, עד האגורה, מקבל בונוס של {BONUS} נקודות.</li>
            <li>המחירים הם מחירי מדף רגילים, בלי מבצעים, מקובצי המחירים שהרשתות מחויבות לפרסם.</li>
            <li>הניקוד, והאם ניחשת גבוה או נמוך, קובעים איזה משמונת הקונים יצא לך.</li>
            {SCORES_URL && <li>בסיום הניקוד נשלח בלי שם ובלי פרטים מזהים, כדי להשוות אותו לשאר השחקנים. אנחנו גם סופרים פעולות במשחק וכמה ניחשו כל מוצר גבוה מדי, נמוך מדי או בול, רק כסיכום יומי של כולם יחד.</li>}
          </ul>
          <p>פיתוח: <a href="https://github.com/yuvalez"><bdi>yuvalez</bdi></a></p>
        </details>
        <More />
        <p className="credit">תמונות מוצרים: <a href="https://world.openfoodfacts.org">Open Food Facts</a>, ברישיון <a href="https://creativecommons.org/licenses/by-sa/3.0/deed.he">CC BY-SA</a>, ו־<a href="./credits.html">צלמים ב־Wikimedia Commons</a>. המשחק אינו קשור לרשתות השיווק. <a href="./privacy.html">פרטיות</a></p>
      </section>
    </main>
  )
}
