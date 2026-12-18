import { useCallback, useEffect, useState } from 'react'
import { newGameId } from './crowd'
import { israelDay, nextMidnight } from './day'
import { Home } from './Home'
import { isPuzzle, ITEMS, shopper, total, type Guess, type Puzzle } from './game'
import { trackVisit } from './metrics'
import { Result } from './Result'
import { Round } from './Round'
import { load, save, type Play, type Plays } from './store'

type Loaded = { state: 'loading' | 'missing' | 'offline' } | { state: 'ready'; puzzle: Puzzle }
const NEW: Play = { guesses: [], shownAt: null }

/** Today's date; in development `?date=2026-12-20` plays another day. */
function currentDay() {
  const forced = import.meta.env.DEV ? new URLSearchParams(location.search).get('date') : null
  return forced ?? israelDay(Date.now())
}

export function App() {
  const [day, setDay] = useState(currentDay)
  const [loaded, setLoaded] = useState<Loaded>({ state: 'loading' })
  const [attempt, setAttempt] = useState(0)
  const [plays, setPlays] = useState<Plays>(load)
  const [playing, setPlaying] = useState(false)
  const play = plays[day] ?? NEW

  useEffect(() => trackVisit(day, Object.keys(load()).some(d => d < day)), [day])

  useEffect(() => {
    let live = true
    setLoaded({ state: 'loading' })
    fetch(`${import.meta.env.BASE_URL}puzzles/${day}.json`, { cache: 'no-cache' })
      .then(async r => {
        if (r.status >= 500) throw new Error(`status ${r.status}`)
        const body: unknown = await r.json().catch(() => null) // a missing file may come back as an HTML page
        if (live) setLoaded(r.ok && isPuzzle(body) ? { state: 'ready', puzzle: body } : { state: 'missing' })
      })
      .catch(() => live && setLoaded({ state: 'offline' }))
    return () => { live = false }
  }, [day, attempt])

  // A day change never interrupts a game or takes away its result; the result screen offers the new puzzle instead.
  useEffect(() => {
    if (playing || play.result) return
    const check = () => {
      const now = currentDay()
      if (now !== day) setDay(now)
    }
    check()
    const timer = setTimeout(check, Math.min(nextMidnight(Date.now()) - Date.now() + 50, 2 ** 31 - 1))
    document.addEventListener('visibilitychange', check)
    return () => { clearTimeout(timer); document.removeEventListener('visibilitychange', check) }
  }, [playing, play.result, day])

  const update = useCallback((change: (p: Play) => Play) => {
    setPlays(all => {
      // Re-read so that a second open tab cannot be overwritten with older data.
      const latest = { ...all, ...load() }
      const next = { ...latest, [day]: change(latest[day] ?? NEW) }
      save(next)
      return next
    })
  }, [day])

  const puzzle = loaded.state === 'ready' && loaded.puzzle.date === day ? loaded.puzzle : null

  const lock = useCallback((index: number, guess: Guess) =>
    update(p => (p.guesses.length === index ? { ...p, guesses: [...p.guesses, guess], shownAt: null } : p)), [update])
  const show = useCallback(() => update(p => (p.shownAt === null ? { ...p, shownAt: Date.now() } : p)), [update])
  const finish = useCallback(() => {
    if (!puzzle) return
    const prices = puzzle.items.map(i => i.price)
    update(p => ({ ...p, game: p.game ?? newGameId(), result: { score: total(p.guesses, prices), shopper: shopper(p.guesses, prices) } }))
  }, [puzzle, update])

  useEffect(() => {
    if (play.result && !play.game) finish() // finished before scores were compared and perfect matches earned a bonus
  }, [play, finish])

  if (puzzle && play.result && play.guesses.length === ITEMS) return <Result puzzle={puzzle} play={play} plays={plays}
    isToday={() => currentDay() === day} onNewDay={() => { setPlaying(false); setDay(currentDay()) }} />
  if (puzzle && playing) return <Round puzzle={puzzle} play={play} onShow={show} onLock={lock} onFinish={finish} />
  return <Home loaded={loaded.state} puzzle={puzzle} plays={plays} day={day} started={play.guesses.length > 0 || play.shownAt !== null}
    onPlay={() => setPlaying(true)} onRetry={() => setAttempt(a => a + 1)} />
}
