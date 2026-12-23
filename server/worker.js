// Collects anonymous daily scores and says how one compares. POST / {day, game, score} -> {others, below, above, average}
// GET /total -> {games}, all games finished since launch
// Also counts how each product was guessed. POST /guess {day, item, kind} -> {low, high, hit}, this guess included
// Also adds up what players do, as daily totals. POST /events {name: count}
import { PLACES } from '../src/challenge'
import { israelDay, previousDay } from '../src/day'
import { ITEMS, MAX_TOTAL } from '../src/game'

const SITES = ['https://hamechir.pages.dev', 'https://yuvalez.github.io']
const LOCAL = /^http:\/\/(localhost|127\.0\.0\.1):\d+$/
const GAME = /^[0-9a-f-]{36}$/

const EVENT = new RegExp(`^(from_(challenge|${PLACES.join('|')})|duel_(done|win|expired)|more_(stopper|shem|tikun)|visit|returning|help|item[1-7]|lock_(slider|buttons|typed)|timeout|perfect|seconds|share_tap|share_done|cart_(open|done|win|share)|result_(cashier|coupons|hungry|milk|tourist|nostalgic|screamer|phone))$`)
const MOST = { seconds: 210 } // 7 products, 30 seconds each

let total = { games: 0, until: 0 } // kept for ten minutes, so home screens do not each add up every day

async function games(env) {
  if (Date.now() > total.until) {
    const n = await env.DB.prepare('SELECT SUM(n) AS n FROM tally').first('n')
    total = { games: n ?? 0, until: Date.now() + 600_000 }
  }
  return { games: total.games }
}

/** Today, or yesterday for a game that ran past midnight. */
function playable(day) {
  const today = israelDay(Date.now())
  return day === today || day === previousDay(today)
}

async function count(body, env) {
  const entries = Object.entries(body ?? {})
  const valid = entries.length > 0 && entries.every(([name, n]) => EVENT.test(name) && Number.isInteger(n) && n > 0 && n <= (MOST[name] ?? 20))
  if (!valid) return 400
  const add = env.DB.prepare('INSERT INTO events VALUES (?, ?, ?) ON CONFLICT (day, name) DO UPDATE SET n = n + excluded.n')
  const today = israelDay(Date.now())
  await env.DB.batch(entries.map(([name, n]) => add.bind(today, name, n)))
  return 204
}

// The seven products of a day, each with at most four counters. `none` is a timeout.
async function guess(body, env) {
  const { day, item, kind } = body ?? {}
  if (!playable(day) || !Number.isInteger(item) || item < 0 || item >= ITEMS || !['low', 'high', 'hit', 'none'].includes(kind)) return null
  const [, { results }] = await env.DB.batch([
    env.DB.prepare('INSERT INTO guesses VALUES (?, ?, ?, 1) ON CONFLICT (day, item, kind) DO UPDATE SET n = n + 1').bind(day, item, kind),
    env.DB.prepare('SELECT kind, n FROM guesses WHERE day = ? AND item = ?').bind(day, item),
  ])
  const n = Object.fromEntries(results.map(r => [r.kind, r.n]))
  return { low: n.low ?? 0, high: n.high ?? 0, hit: n.hit ?? 0 }
}

export default {
  async fetch(request, env) {
    const origin = request.headers.get('Origin') ?? ''
    const local = new URL(request.url).hostname === 'localhost' // the live service takes nothing from test copies
    const headers = { 'Cache-Control': 'no-store', Vary: 'Origin' }
    if (SITES.includes(origin) || (local && LOCAL.test(origin))) headers['Access-Control-Allow-Origin'] = origin
    const reply = status => new Response(null, { status, headers })

    if (request.method === 'OPTIONS') {
      return new Response(null, { status: 204, headers: { ...headers, 'Access-Control-Allow-Headers': 'Content-Type', 'Access-Control-Max-Age': '86400' } })
    }
    const { pathname } = new URL(request.url)
    const read = request.method === 'GET' && pathname === '/total'
    if (request.method !== 'POST' && !read) return reply(405)
    if (!headers['Access-Control-Allow-Origin']) return reply(403)
    // Guesses have their own allowance, so they never use up the one for final scores.
    const { success } = await (pathname === '/guess' || read ? env.GUESS_LIMIT : env.LIMIT).limit({ key: request.headers.get('CF-Connecting-IP') ?? '' })
    if (!success) return reply(429)

    if (read) return Response.json(await games(env), { headers })

    const text = await request.text()
    let body
    try { body = text.length < 1000 ? JSON.parse(text) : null } catch { body = null }
    if (pathname === '/events') return reply(await count(body, env))
    if (pathname === '/guess') {
      const tally = await guess(body, env)
      return tally ? Response.json(tally, { headers }) : reply(400)
    }
    const { day, game, score } = body ?? {}
    const valid = playable(day) && typeof game === 'string' && GAME.test(game) &&
      Number.isInteger(score) && score >= 0 && score <= MAX_TOTAL
    if (!valid) return reply(400)

    // A game counts once: sending it again only refreshes the comparison, always against its first score.
    const [, { results: [mine] }, { results: tally }] = await env.DB.batch([
      env.DB.prepare('INSERT OR IGNORE INTO scores VALUES (?, ?, ?)').bind(day, game, score),
      env.DB.prepare('SELECT score FROM scores WHERE day = ? AND game = ?').bind(day, game),
      env.DB.prepare('SELECT score, n FROM tally WHERE day = ?').bind(day),
    ])
    let all = 0, below = 0, above = 0, sum = 0
    for (const t of tally) {
      all += t.n
      sum += t.n * t.score
      if (t.score < mine.score) below += t.n
      if (t.score > mine.score) above += t.n
    }
    return Response.json({ others: all - 1, below, above, average: Math.round(sum / all) }, { headers })
  },
}
