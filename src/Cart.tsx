import { useEffect, useRef, useState } from 'react'
import { cartShareText, closest, outcome, sumAgorot, TARGET, type Item, type Puzzle } from './game'
import { track } from './metrics'
import { Photo, shekels } from './Round'
import { share, siteUrl } from './share'
import type { Cart } from './store'

const SCAN_MS = 800
const nis = (agorot: number) => `${shekels(agorot / 100)} ₪`

interface Props {
  puzzle: Puzzle
  shelf: Item[]
  cart: Cart
  onPick: (id: string, on: boolean) => void
  onCheckout: () => void
  onBack: () => void
}

/** סל ב־100: fill a basket worth as close to 100 shekels as possible, without going over. */
export function CartGame({ puzzle, shelf, cart, onPick, onCheckout, onBack }: Props) {
  const [scanning, setScanning] = useState(false)
  const picked = cart.picks.flatMap(id => shelf.find(i => i.id === id) ?? [])
  const checkout = () => {
    const end = outcome(sumAgorot(picked.map(i => i.price)))
    track('cart_done')
    if (end === 'exact' || end === 'win') track('cart_win')
    setScanning(!matchMedia('(prefers-reduced-motion: reduce)').matches)
    onCheckout() // saved before the scan, so a refresh in the middle shows the result and not a second chance
  }
  return (
    <main className="cart">
      <header>
        <b>סל ב־100</b>
        <button onClick={onBack}>חזרה לתוצאה</button>
      </header>
      {!cart.done ? <Shelf shelf={shelf} picks={cart.picks} onPick={onPick} onCheckout={checkout} />
        : scanning ? <Checkout items={picked} onEnd={() => setScanning(false)} />
        : <Outcome puzzle={puzzle} shelf={shelf} picked={picked} />}
    </main>
  )
}

function Shelf({ shelf, picks, onPick, onCheckout }: { shelf: Item[]; picks: string[]; onPick: Props['onPick']; onCheckout: () => void }) {
  const heading = useRef<HTMLHeadingElement>(null)
  useEffect(() => { heading.current?.focus({ preventScroll: true }); window.scrollTo(0, 0) }, [])
  return (
    <>
      <div className="sheet">
        <h1 ref={heading} tabIndex={-1}>כמה שיותר קרוב ל־100 ₪, בלי לעבור</h1>
        <p>בוחרים מוצרים מהמדף. את שבעת המחירים של היום כבר ראית, וחמישה מוצרים חדשים. יש ניסיון אחד.</p>
        <ul className="shelf">
          {shelf.map(item => (
            <li key={item.id}>
              <button aria-pressed={picks.includes(item.id)} onClick={() => onPick(item.id, !picks.includes(item.id))}>
                <span className="pic"><Photo item={item} /></span>
                <b>{item.name}</b>
                <small>{item.size}</small>
              </button>
            </li>
          ))}
        </ul>
      </div>
      <div className="till">
        <p role="status">{picks.length === 0 ? 'הסל ריק' : picks.length === 1 ? 'מוצר אחד בסל' : `${picks.length} מוצרים בסל`}</p>
        <button className="go" disabled={picks.length === 0} onClick={onCheckout}>לקופה</button>
      </div>
    </>
  )
}

function Checkout({ items, onEnd }: { items: Item[]; onEnd: () => void }) {
  const [n, setN] = useState(0)
  const end = useRef(onEnd)
  end.current = onEnd
  useEffect(() => { window.scrollTo(0, 0) }, [])
  useEffect(() => {
    const timer = setTimeout(() => (n < items.length ? setN(n + 1) : end.current()), n === items.length ? SCAN_MS * 1.5 : SCAN_MS)
    return () => clearTimeout(timer)
  }, [n, items.length])
  const total = sumAgorot(items.slice(0, n).map(i => i.price))
  const now = items[n - 1]
  return (
    <div className="sheet checkout">
      <img className="px" src="./shoppers/cashier.gif" alt="" width={64} height={64} />
      <div className={`tag${total > TARGET ? ' over' : ''}`}>
        <span>סה״כ עד עכשיו</span>
        <div className="amount"><span aria-hidden="true">₪</span><b dir="ltr">{shekels(total / 100)}</b></div>
      </div>
      <p className="scan">{now ? <><b>{now.name}</b> {shekels(now.price)} ₪</> : 'מתחילים להעביר…'}</p>
      <button className="go" onClick={onEnd}>לדלג לסוף</button>
    </div>
  )
}

function Outcome({ puzzle, shelf, picked }: { puzzle: Puzzle; shelf: Item[]; picked: Item[] }) {
  const [note, setNote] = useState('')
  const heading = useRef<HTMLHeadingElement>(null)
  useEffect(() => { heading.current?.focus({ preventScroll: true }); window.scrollTo(0, 0) }, [])
  const total = sumAgorot(picked.map(i => i.price))
  const gap = nis(Math.abs(TARGET - total))
  const [title, detail] = {
    exact: ['בול 100!', 'הקופאית הפסיקה לעבוד ומחאה כפיים.'],
    win: ['סל מושלם', `נשאר לך עודף של ${gap}. הקופאית מהנהנת בהערכה.`],
    under: ['נשאר עודף', `נשארו לך ${gap}. היה מקום לעוד משהו.`],
    over: ['עברת את ה־100', `עברת ב־${gap}. כל התור מחכה שמשהו יחזור למדף.`],
  }[outcome(total)]
  const left = shelf.filter(i => !picked.includes(i))
  const row = (i: Item) => <li key={i.id}><span>{i.name} <small>{i.size}</small></span><b>{shekels(i.price)} ₪</b></li>
  return (
    <div className="sheet">
      <h1 ref={heading} tabIndex={-1}>{title}</h1>
      <div className={`tag real${total > TARGET ? ' over' : ''}`}>
        <span>הסל שלך</span>
        <div className="amount"><span aria-hidden="true">₪</span><b dir="ltr">{shekels(total / 100)}</b></div>
      </div>
      <p className="roast">{detail}</p>
      <p>הכי קרוב שאפשר היה להגיע היום: <b>{nis(closest(shelf.map(i => i.price)))}</b></p>
      <button className="go" onClick={async () => setNote(await share(cartShareText(puzzle.number, total, siteUrl() && `${siteUrl()}?from=basket`), 'cart_share'))}>לשתף את הסל</button>
      <p className="note" role="status">{note}</p>
      <h2>בסל</h2>
      <ul className="receipt">{picked.map(row)}<li className="sum"><span>סה״כ</span><b>{nis(total)}</b></li></ul>
      {left.length > 0 && <><h2>נשארו על המדף</h2><ul className="receipt">{left.map(row)}</ul></>}
    </div>
  )
}
