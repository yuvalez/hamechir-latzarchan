import { useEffect, useRef, useState, type FormEvent } from 'react'
import { kind, SCORES_URL, tallyText, tell } from './crowd'
import { arrow, BONUS, ITEMS, MAX, MIN, nudge, parsePrice, perfect, points, SECONDS, shopper, STEPS, toPos, toPrice, total, type Guess, type Item, type Puzzle } from './game'
import { track, type Method } from './metrics'
import { quip } from './quips'
import { secondsLeft, type Play } from './store'

export const shekels = (n: number) => n.toFixed(2)

interface Props {
  puzzle: Puzzle
  play: Play
  onShow: () => void
  onLock: (index: number, guess: Guess) => void
  onFinish: () => void
}

export function Round({ puzzle, play, onShow, onLock, onFinish }: Props) {
  // A product that was already locked before a refresh is not replayed; the game resumes at the next one.
  const [index, setIndex] = useState(play.guesses.length)
  const locked = play.guesses.length > index
  const item = puzzle.items[index]
  const [others, setOthers] = useState({ index: -1, text: '' })
  const lock = (guess: Guess) => {
    onLock(index, guess)
    const mine = kind(guess, item.price)
    void tell(puzzle.date, index, mine).then(t => t && setOthers({ index, text: tallyText(t, mine) }))
  }

  const counted = useRef(false)
  useEffect(() => {
    if (index < ITEMS) return
    if (!counted.current) {
      const prices = puzzle.items.map(i => i.price)
      track(`result_${shopper(play.guesses, prices)}`)
      if (play.rival) {
        track('duel_done')
        if (total(play.guesses, prices) > play.rival.score) track('duel_win')
      }
    }
    counted.current = true
    onFinish()
  }, [index, onFinish, play.guesses, play.rival, puzzle])
  useEffect(() => { // fetch the next photo early, so a slow connection does not eat into its 30 seconds
    const next = puzzle.items[index + 1]
    if (next?.img) new Image().src = `./${next.img}`
  }, [index, puzzle])
  if (!item) return null

  return (
    <main className="round">
      <header>
        <span>{puzzle.chain}, {puzzle.branch}</span>
        <ol className="pips" aria-label={`מוצר ${index + 1} מתוך ${ITEMS}`}>
          {puzzle.items.map((it, i) => {
            const done = i < play.guesses.length
            const p = done ? points(play.guesses[i], it.price) : 0
            return <li key={it.id} className={done ? (p >= 60 ? 'good' : p > 0 ? 'fair' : 'bad') : i === index ? 'now' : ''} />
          })}
        </ol>
      </header>
      {locked
        ? <Reveal key={`r${index}`} item={item} guess={play.guesses[index]} last={index === ITEMS - 1}
            joke={quip(puzzle.number, play.guesses, puzzle.items.map(i => i.price), index)}
            others={others.index === index ? others.text : ''} onNext={() => setIndex(i => i + 1)} />
        : <Ask key={`a${index}`} item={item} number={index + 1} shownAt={play.shownAt} onShow={onShow} onLock={lock} />}
    </main>
  )
}

/** The product's photo, or its category's drawing when the photo does not load. */
export function Photo({ item }: { item: Item }) {
  const [broken, setBroken] = useState(false)
  return item.img && !broken
    ? <img className="photo" src={`./${item.img}`} alt="" onError={() => setBroken(true)} />
    : <img className="px icon" src={`./icons/${item.cat}.png`} alt="" width={32} height={32} />
}

function Product({ item, heading }: { item: Item; heading?: React.Ref<HTMLHeadingElement> }) {
  return (
    <div className="product">
      <div className="bay"><Photo item={item} /></div>
      <div className="name">
        <h2 ref={heading} tabIndex={-1}>{item.name}</h2>
        <p>{item.size}</p>
      </div>
    </div>
  )
}

interface AskProps { item: Item; number: number; shownAt: number | null; onShow: () => void; onLock: (g: Guess) => void }

function Ask({ item, number, shownAt, onShow, onLock }: AskProps) {
  const [text, setText] = useState('')
  const [left, setLeft] = useState(() => shownAt === null ? SECONDS : Math.max(0, secondsLeft(shownAt, Date.now())))
  const heading = useRef<HTMLHeadingElement>(null)
  const price = parsePrice(text)
  const timeout = useRef(onLock)
  timeout.current = onLock

  useEffect(() => { heading.current?.focus({ preventScroll: true }); window.scrollTo(0, 0) }, [])
  useEffect(() => {
    if (shownAt === null) { track(`item${number}`); onShow(); return }
    const tick = () => {
      const s = secondsLeft(shownAt, Date.now())
      setLeft(Math.max(0, s))
      if (s <= 0) { clearInterval(timer); track('timeout'); timeout.current(null) }
    }
    const timer = setInterval(tick, 200)
    tick()
    return () => clearInterval(timer)
  }, [shownAt, onShow, number])

  const method = useRef<Method>('typed')
  const change = (to: string, by: Method) => { method.current = by; setText(to) }
  const step = (dir: 1 | -1) => change(shekels(nudge(price ?? 10, dir)), 'buttons')
  const submit = (e: FormEvent) => {
    e.preventDefault()
    if (price === null) return
    track(`lock_${method.current}`)
    if (shownAt !== null) track('seconds', Math.round(SECONDS - secondsLeft(shownAt, Date.now())))
    if (perfect(price, item.price)) track('perfect')
    onLock(price)
  }
  const secs = Math.ceil(left)

  return (
    <form onSubmit={submit} className="play">
      <div className={`timer${secs <= 10 ? ' late' : ''}`}>
        <div className="bar"><i style={{ transform: `scaleX(${left / SECONDS})` }} /></div>
        <b>{secs}</b>
        <span className="sr" role="status">{secs <= 10 && secs > 0 ? 'נשארו עשר שניות' : ''}</span>
      </div>
      <p className="sr">מוצר {number} מתוך {ITEMS}</p>
      <Product item={item} heading={heading} />
      <div className="tag">
        <label htmlFor="price">כמה זה עולה?</label>
        <label className="amount field">
          <span aria-hidden="true">₪</span>
          <input id="price" aria-describedby="typing" inputMode="decimal" autoComplete="off" placeholder="?" maxLength={7} value={text} dir="ltr" style={{ width: `${text.length * 0.45 + 0.2}em` }}
            aria-invalid={text !== '' && price === null} onFocus={e => e.target.select()} onChange={e => change(e.target.value, 'typed')} />
        </label>
        <p id="typing" className="hint">אפשר להקליד כאן מחיר מדויק</p>
      </div>
      <div className="dial">
        <button type="button" onClick={() => step(-1)} aria-label="פחות">−</button>
        <input type="range" id="slider" min={0} max={STEPS} value={price === null ? toPos(14) : toPos(price)} aria-label="מחיר בשקלים"
          aria-valuetext={price === null ? 'עוד לא נבחר מחיר' : `${shekels(price)} שקלים`} className={price === null ? 'unset' : ''}
          onChange={e => change(shekels(toPrice(Number(e.target.value))), 'slider')} onKeyDown={e => {
            // The page runs right to left, so left is up. One slider step is too small to change a low price.
            const dir = ['ArrowLeft', 'ArrowUp'].includes(e.key) ? 1 : ['ArrowRight', 'ArrowDown'].includes(e.key) ? -1 : 0
            if (dir === 0) return
            e.preventDefault()
            change(shekels(arrow(price ?? 14, dir)), 'slider')
          }} />
        <button type="button" onClick={() => step(1)} aria-label="יותר">+</button>
        <span className="ends" aria-hidden="true"><i>{MIN} ₪</i><i>{MAX} ₪</i></span>
      </div>
      <button className="go" disabled={price === null}>{price === null ? 'מקלידים או גוררים מחיר' : 'זה המחיר'}</button>
    </form>
  )
}

interface RevealProps { item: Item; guess: Guess; last: boolean; joke: string | null; others: string; onNext: () => void }

function Reveal({ item, guess, last, joke, others, onNext }: RevealProps) {
  const next = useRef<HTMLButtonElement>(null)
  useEffect(() => next.current?.focus({ preventScroll: true }), [])
  const p = points(guess, item.price)
  const pct = guess === null ? 0 : Math.round(Math.abs(guess / item.price - 1) * 100)
  const gap = guess === null ? 'נגמר הזמן, אין נקודות'
    : perfect(guess, item.price) ? `בול! בונוס ${BONUS} נקודות`
    : pct === 0 ? 'כמעט בול'
    : pct > 300 ? 'ניחשת הרבה מעל המחיר'
    : `ניחשת ${pct}% ${guess > item.price ? 'יותר מדי' : 'פחות מדי'}`
  return (
    <div className="play">
      <Product item={item} />
      <div className="tag real">
        <span>המחיר במדף</span>
        <div className="amount"><span aria-hidden="true">₪</span><b dir="ltr">{shekels(item.price)}</b></div>
      </div>
      <div className="verdict" role="status">
        <p className="sr">המחיר במדף {shekels(item.price)} שקלים.</p>
        <p><b>{joke ?? gap}</b>{guess !== null && <span>הניחוש שלך: {shekels(guess)} ₪</span>}</p>
        <p className={perfect(guess, item.price) ? 'pts perfect' : 'pts'}><b>{p}</b> נק׳</p>
      </div>
      {SCORES_URL && <p className="others" role="status">{others}</p>}
      <button ref={next} className="go" onClick={onNext}>{last ? 'איזה קונה יצא לי?' : 'למוצר הבא'}</button>
    </div>
  )
}
