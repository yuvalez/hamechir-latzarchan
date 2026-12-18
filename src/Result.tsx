import { useEffect, useRef, useState } from 'react'
import { clock, nextMidnight } from './day'
import { MAX_TOTAL, points, shareText, type Puzzle } from './game'
import { shekels } from './Round'
import { byId, SHOPPERS, type Shopper } from './shoppers'
import { collected, streak, type Play, type Plays } from './store'

function Portrait({ who, alt }: { who: Shopper; alt: string }) {
  if (!who.ready) return <img className="px" src="./shoppers/mystery.png" alt={alt} width={64} height={64} />
  return (
    <picture>
      <source srcSet={`./shoppers/${who.id}.png`} media="(prefers-reduced-motion: reduce)" />
      <img className="px" src={`./shoppers/${who.id}.gif`} alt={alt} width={64} height={64} />
    </picture>
  )
}

interface Props { puzzle: Puzzle; play: Play; plays: Plays; isToday: () => boolean; onNewDay: () => void }

export function Result({ puzzle, play, plays, isToday, onNewDay }: Props) {
  const [now, setNow] = useState(Date.now)
  useEffect(() => {
    const timer = setInterval(() => setNow(Date.now()), 1000)
    return () => clearInterval(timer)
  }, [])
  const open = !isToday()
  const { score, shopper } = play.result!
  const who = byId[shopper]
  const have = collected(plays)
  const days = streak(plays, puzzle.date)
  const heading = useRef<HTMLHeadingElement>(null)
  const [note, setNote] = useState('')
  useEffect(() => { heading.current?.focus({ preventScroll: true }); window.scrollTo(0, 0) }, [])

  const share = async () => {
    const local = ['localhost', '127.0.0.1'].includes(location.hostname)
    const text = shareText(puzzle, play.guesses, who.name, who.emoji, local ? '' : location.origin + location.pathname)
    if (navigator.share && matchMedia('(pointer: coarse)').matches) {
      try { await navigator.share({ text }); return } catch (e) { if ((e as Error).name === 'AbortError') return }
    }
    try { await navigator.clipboard.writeText(text); setNote('הועתק. אפשר להדביק בקבוצה.') }
    catch { setNote('ההעתקה נחסמה בדפדפן.') }
  }

  return (
    <main className="result">
      <section className="hero">
        <p>הקונה שיצא לך היום</p>
        <h1 ref={heading} tabIndex={-1}>{who.name}</h1>
        <div className="stage"><Portrait who={who} alt={who.alt} /></div>
      </section>
      <section className="sheet">
        <p className="roast">{who.roast}</p>
        <dl>
          <div><dt>ניקוד</dt><dd>{score}<small> מתוך {MAX_TOTAL}</small></dd></div>
          <div><dt>רצף</dt><dd>{days}<small> {days === 1 ? 'יום' : 'ימים'}</small></dd></div>
          <div><dt>החידה הבאה</dt><dd>{open ? 'פתוחה' : <b dir="ltr">{clock(nextMidnight(now) - now)}</b>}</dd></div>
        </dl>
        {open && <button className="go" onClick={onNewDay}>לחידה של היום</button>}
        <button className="go" onClick={share}>לשתף את התוצאה</button>
        <p className="note" role="status">{note}</p>

        <h2>הקבלה שלך</h2>
        <ul className="receipt">
          {puzzle.items.map((it, i) => (
            <li key={it.id}>
              <span>{it.name} <small>{it.size}</small></span>
              <b>{shekels(it.price)} ₪</b>
              <small>{play.guesses[i] === null ? 'נגמר הזמן' : `ניחשת ${shekels(play.guesses[i]!)} ₪`}</small>
              <small>{points(play.guesses[i], it.price)} נק׳</small>
            </li>
          ))}
          <li className="from">{puzzle.chain}, {puzzle.branch}. מחירי מדף מ־{puzzle.pricesFrom.split('-').reverse().join('.')}</li>
        </ul>

        <h2>אספת {have.size} מתוך {SHOPPERS.length} קונים</h2>
        <ul className="album">
          {SHOPPERS.map(s => have.has(s.id)
            ? <li key={s.id}><Portrait who={s} alt="" /><span>{s.name}</span></li>
            : <li key={s.id} className="locked"><img className="px" src="./shoppers/mystery.png" alt="" width={64} height={64} /><span>עוד לא פגשת</span></li>)}
        </ul>
      </section>
    </main>
  )
}
