const israel = new Intl.DateTimeFormat('en-CA', { timeZone: 'Asia/Jerusalem', year: 'numeric', month: '2-digit', day: '2-digit' })

/** YYYY-MM-DD in Israel. */
export const israelDay = (now: number) => israel.format(now)

/** The moment the Israeli date next changes; searched rather than computed, so clock changes are handled. */
export function nextMidnight(now: number): number {
  const today = israelDay(now)
  let lo = now
  let hi = now + 26 * 3600_000
  while (hi - lo > 1) {
    const mid = Math.floor((lo + hi) / 2)
    if (israelDay(mid) === today) lo = mid
    else hi = mid
  }
  return hi
}

export function previousDay(day: string): string {
  const d = new Date(`${day}T12:00:00Z`)
  d.setUTCDate(d.getUTCDate() - 1)
  return d.toISOString().slice(0, 10)
}

export function clock(ms: number): string {
  const s = Math.max(0, Math.ceil(ms / 1000))
  return [s / 3600, (s / 60) % 60, s % 60].map(n => String(Math.floor(n)).padStart(2, '0')).join(':')
}
