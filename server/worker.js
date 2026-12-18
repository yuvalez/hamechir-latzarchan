// Collects anonymous daily scores and says how one compares. POST {day, game, score} -> {others, below, above, average}
import { israelDay, previousDay } from '../src/day'
import { MAX_TOTAL } from '../src/game'

const SITES = ['https://yuvalez.github.io']
const LOCAL = /^http:\/\/(localhost|127\.0\.0\.1):\d+$/
const GAME = /^[0-9a-f-]{36}$/

export default {
  async fetch(request, env) {
    const origin = request.headers.get('Origin') ?? ''
    const headers = { 'Cache-Control': 'no-store', Vary: 'Origin' }
    if (SITES.includes(origin) || LOCAL.test(origin)) headers['Access-Control-Allow-Origin'] = origin
    const fail = status => new Response(null, { status, headers })

    if (request.method === 'OPTIONS') {
      return new Response(null, { status: 204, headers: { ...headers, 'Access-Control-Allow-Headers': 'Content-Type', 'Access-Control-Max-Age': '86400' } })
    }
    if (request.method !== 'POST') return fail(405)
    if (!headers['Access-Control-Allow-Origin']) return fail(403)
    const { success } = await env.LIMIT.limit({ key: request.headers.get('CF-Connecting-IP') ?? '' })
    if (!success) return fail(429)

    const text = await request.text()
    let body
    try { body = text.length < 300 ? JSON.parse(text) : null } catch { body = null }
    const { day, game, score } = body ?? {}
    const today = israelDay(Date.now())
    const valid = (day === today || day === previousDay(today)) && typeof game === 'string' && GAME.test(game) &&
      Number.isInteger(score) && score >= 0 && score <= MAX_TOTAL
    if (!valid) return fail(400)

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
