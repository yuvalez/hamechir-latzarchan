import { useEffect, useRef, useState } from 'react'
import { challengeUrl, duelText } from './challenge'
import { clock, nextMidnight } from './day'
import { compare, crowdText, SCORES_URL, type Crowd } from './crowd'
import { basket, BONUS, marks, perfect, points, shareText, shelfOf, sumAgorot, type Puzzle } from './game'
import { track } from './metrics'
import { More } from './More'
import { shekels } from './Round'
import { canSend, share, siteUrl } from './share'
import { byId, lines, SHOPPERS, type Shopper } from './shoppers'
import { collected, streak, timesMet, type Play, type Plays } from './store'

function Portrait({ who, alt }: { who: Shopper; alt: string }) {
  return (
    <picture>
      <source srcSet={`./shoppers/${who.id}.png`} media="(prefers-reduced-motion: reduce)" />
      <img className="px" src={`./shoppers/${who.id}.gif`} alt={alt} width={64} height={64} />
    </picture>
  )
}

function Comparison({ day, game, score }: { day: string; game: string; score: number }) {
  const [crowd, setCrowd] = useState<Crowd | 'failed' | null>(null)
  useEffect(() => {
    let live = true
    compare(day, game, score).then(c => live && setCrowd(c), () => live && setCrowd('failed'))
    return () => { live = false }
  }, [day, game, score])
  const [title, detail] = crowd === null ? ['משווים מול שאר הקונים…', ''] : crowd === 'failed'
    ? ['אין השוואה כרגע', 'לא הצלחנו להשוות לשחקנים אחרים. הניקוד שלך שמור.'] : crowdText(crowd, score)
  return <section className="crowd" role="status"><b>{title}</b><p>{detail}</p></section>
}

/** The whole basket against its price; while the receipt is locked, only how far off it was. */
function Basket({ guesses, prices, locked }: { guesses: Play['guesses']; prices: number[]; locked: boolean }) {
  const { guessed, real, missed, pct } = basket(guesses, prices)
  if (pct === null) return null
  return (
    <section className="basket">
      {locked ? <p>ומה לגבי כל המוצרים ביחד?</p> : <>
        <p>חשבת שהסל עולה <b>{shekels(guessed)} ₪</b></p>
        <p>הוא עולה <b>{shekels(real)} ₪</b></p>
      </>}
      <p>{pct === 0 ? 'כמעט בול!' : `ניחשת ${pct}% ${guessed > real ? 'יותר מדי' : 'פחות מדי'}.`}
        {missed > 0 && (missed === 1 ? ' לא כולל מוצר אחד שנגמר בו הזמן.' : ` לא כולל ${missed} מוצרים שנגמר בהם הזמן.`)}</p>
    </section>
  )
}

interface Props { puzzle: Puzzle; play: Play; plays: Plays; isToday: () => boolean; onNewDay: () => void; onCart: () => void; onSkipCart: () => void }

export function Result({ puzzle, play, plays, isToday, onNewDay, onCart, onSkipCart }: Props) {
  const [now, setNow] = useState(Date.now)
  useEffect(() => {
    const timer = setInterval(() => setNow(Date.now()), 1000)
    return () => clearInterval(timer)
  }, [])
  const open = !isToday()
  const { score, shopper } = play.result!
  const who = byId[shopper]
  const { roast, about } = lines(who, timesMet(plays, puzzle.date, shopper))
  const have = collected(plays)
  const hits = puzzle.items.filter((it, i) => perfect(play.guesses[i], it.price)).length
  const days = streak(plays, puzzle.date)
  const heading = useRef<HTMLHeadingElement>(null)
  const [note, setNote] = useState('')
  useEffect(() => { heading.current?.focus({ preventScroll: true }); window.scrollTo(0, 0) }, [])

  // Made ahead of the tap: browsers open the share sheet only right after one.
  const making = useRef<Promise<File | null>>(Promise.resolve(null))
  const [download, setDownload] = useState<{ url: string; name: string } | null>(null)
  useEffect(() => {
    let live = true
    let url = ''
    making.current = import('./card').then(m => m.resultGif(byId[shopper], score, marks(play.guesses, puzzle.items.map(i => i.price)))).catch(() => null)
    void making.current.then(file => {
      if (!live || !file || canSend(file)) return
      url = URL.createObjectURL(file)
      setDownload({ url, name: file.name })
    })
    return () => { live = false; if (url) URL.revokeObjectURL(url) }
  }, [play.guesses, puzzle, score, shopper])

  const shareResult = async () => {
    track('share_tap')
    const file = await Promise.race([making.current, new Promise<null>(done => setTimeout(done, 1500, null))])
    setNote(await share(shareText(puzzle, play.guesses, who.name, who.emoji, challengeUrl(siteUrl(), puzzle.number, score, play.game ?? '')), 'share_done', file))
  }
  const duel = play.rival && duelText(score, play.rival.score)
  const shelf = shelfOf(puzzle)
  const skipped = play.cart?.skipped === true
  const locked = shelf !== null && !play.cart?.done // the prices would give the basket game away
  const spent = play.cart?.done && !skipped && shelf ? sumAgorot(shelf.filter(i => play.cart!.picks.includes(i.id)).map(i => i.price)) : null

  return (
    <main className="result">
      <section className="hero">
        <p>הקונה שיצא לך היום</p>
        <h1 ref={heading} tabIndex={-1}>{who.name}</h1>
        <div className="stage"><Portrait who={who} alt={who.alt} /></div>
      </section>
      <section className="sheet">
        <p className="score"><b>{score}</b> נקודות</p>
        {duel && <section className="crowd duel"><b>{duel[0]}</b><p>{duel[1]}</p></section>}
        <p className="roast">{roast}</p>
        <p>{about} <b>איך מקבלים: </b>{who.how}</p>
        <dl>
          <div><dt>רצף</dt><dd>{days}<small> {days === 1 ? 'יום' : 'ימים'}</small></dd></div>
          <div><dt>החידה הבאה</dt><dd>{open ? 'פתוחה' : <b dir="ltr">{clock(nextMidnight(now) - now)}</b>}</dd></div>
        </dl>
        <Basket guesses={play.guesses} prices={puzzle.items.map(i => i.price)} locked={locked} />
        {hits > 0 && <p className="bonus">🎯 {hits === 1 ? 'פגיעת בול אחת' : `${hits} פגיעות בול`}: {hits * BONUS} נקודות בונוס</p>}
        {SCORES_URL && play.game && <Comparison day={puzzle.date} game={play.game} score={score} />}
        {open && <button className="go" onClick={onNewDay}>לחידה של היום</button>}
        <button className="go" onClick={shareResult}>{duel ? 'להחזיר אתגר' : 'לשתף את התוצאה'}</button>
        {download && <a className="save" href={download.url} download={download.name}>להורדת התמונה המונפשת</a>}
        <p className="note" role="status">{note}</p>

        {shelf && (
          <section className="next">
            <h2>סל ב־100</h2>
            <p>{skipped ? 'ויתרת על הסל היום. מחר מחכה סל חדש.' : spent === null ? 'עוד משחק להיום: ממלאים סל שעולה הכי קרוב ל־100 ₪, בלי לעבור. המחירים שראית עכשיו יעזרו.'
              : `הסל שלך היום עלה ${shekels(spent / 100)} ₪.`}</p>
            {!skipped && <button className="go" onClick={onCart}>{spent !== null ? 'לקבלה של הסל' : play.cart ? 'להמשיך למלא את הסל' : 'לוקחים סל'}</button>}
          </section>
        )}

        <More />

        <h2>הקבלה שלך</h2>
        {locked ? (
          <div className="sealed">
            <p><b>הקבלה נפתחת אחרי סל ב־100.</b> בלי להציץ!</p>
            <button onClick={onSkipCart}>לוותר על הסל ולראות את הקבלה</button>
          </div>
        ) : <ul className="receipt">
          {puzzle.items.map((it, i) => (
            <li key={it.id}>
              <span>{it.name} <small>{it.size}</small></span>
              <b>{shekels(it.price)} ₪</b>
              <small>{play.guesses[i] === null ? 'נגמר הזמן' : `ניחשת ${shekels(play.guesses[i]!)} ₪`}</small>
              <small>{perfect(play.guesses[i], it.price) && '🎯 '}{points(play.guesses[i], it.price)} נק׳</small>
            </li>
          ))}
          <li className="sum"><span>סה״כ</span><b>{shekels(puzzle.items.reduce((sum, i) => sum + i.price, 0))} ₪</b></li>
          <li className="from">{puzzle.chain}, {puzzle.branch}. מחירי מדף מ־{puzzle.pricesFrom.split('-').reverse().join('.')}</li>
        </ul>}

        <h2>אספת {have.size} מתוך {SHOPPERS.length} קונים</h2>
        <ul className="album">
          {SHOPPERS.map(s => {
            const met = have.has(s.id)
            return (
              <li key={s.id} className={met ? '' : 'locked'}>
                {met ? <Portrait who={s} alt="" /> : <img className="px" src="./shoppers/mystery.png" alt="" width={64} height={64} />}
                <div>
                  <h3>{met ? s.name : 'עוד לא פגשת'}</h3>
                  {met && <p>{s.abouts[0]}</p>}
                  <p><b>איך מקבלים: </b>{s.how}</p>
                </div>
              </li>
            )
          })}
        </ul>
      </section>
    </main>
  )
}
