// Collects anonymous daily scores and says how one compares. POST / {day, game, score} -> {others, below, above, average}
// Also adds up what players do, as daily totals. POST /events {name: count}
import { israelDay, previousDay } from '../src/day'
import { MAX_TOTAL } from '../src/game'

const SITES = ['https://yuvalez.github.io']
const LOCAL = /^http:\/\/(localhost|127\.0\.0\.1):\d+$/
const GAME = /^[0-9a-f-]{36}$/

const EVENT = /^(visit|returning|help|item[1-7]|lock_(slider|buttons|typed)|timeout|perfect|seconds|share_tap|share_done|result_(cashier|coupons|hungry|milk|tourist|nostalgic|screamer|phone))$/
const MOST = { seconds: 210 } // 7 products, 30 seconds each

async function count(body, env) {
  const entries = Object.entries(body ?? {})
  const valid = entries.length > 0 && entries.every(([name, n]) => EVENT.test(name) && Number.isInteger(n) && n > 0 && n <= (MOST[name] ?? 20))
  if (!valid) return 400
  const add = env.DB.prepare('INSERT INTO events VALUES (?, ?, ?) ON CONFLICT (day, name) DO UPDATE SET n = n + excluded.n')
  const today = israelDay(Date.now())
  await env.DB.batch(entries.map(([name, n]) => add.bind(today, name, n)))
  return 204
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
    if (request.method !== 'POST') return reply(405)
    if (!headers['Access-Control-Allow-Origin']) return reply(403)
    const { success } = await env.LIMIT.limit({ key: request.headers.get('CF-Connecting-IP') ?? '' })
    if (!success) return reply(429)

    const text = await request.text()
    let body
    try { body = text.length < 1000 ? JSON.parse(text) : null } catch { body = null }
    if (new URL(request.url).pathname === '/events') return reply(await count(body, env))
    const { day, game, score } = body ?? {}
    const today = israelDay(Date.now())
    const valid = (day === today || day === previousDay(today)) && typeof game === 'string' && GAME.test(game) &&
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
