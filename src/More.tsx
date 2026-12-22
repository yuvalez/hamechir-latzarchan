const GAMES = [
  { name: 'סטופר סטאר', about: 'כמה זמן נמשכים שבעה שירים?', url: 'https://stopper-star.pages.dev/' },
  { name: 'שם המשחק', about: 'איזה שם של תינוקות יותר פופולרי?', url: 'https://shem-hamischak.pages.dev/' },
]

/** The sister games. */
export function More() {
  return (
    <nav className="more" aria-labelledby="more">
      <h2 id="more">עוד משחקים יומיים</h2>
      {GAMES.map(g => <a key={g.url} href={g.url} target="_blank" rel="noopener"><b>{g.name}</b><span>{g.about}</span></a>)}
    </nav>
  )
}
