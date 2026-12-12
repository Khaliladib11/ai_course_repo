// Shows a simulated SQL query, coloured by segment type, plus its legend.
// Used by the SQL Injection concept page and the SQL Injection Escape Room game.

export function QuerySegments({ segments }) {
  return (
    <div className="query">
      {segments.map((s, i) => <span key={i} className={`seg-${s.type}`}>{s.text}</span>)}
    </div>
  )
}

export function QueryLegend({ mode = 'vulnerable' }) {
  return (
    <div className="legend">
      <span style={{ '--c': 'var(--accent-2)' }}>SQL from the developer</span>
      <span style={{ '--c': 'var(--ok)' }}>data (inside quotes)</span>
      {mode === 'vulnerable' && <span style={{ '--c': 'var(--danger)' }}>YOUR input running as SQL code</span>}
      {mode === 'vulnerable' && <span style={{ '--c': '#4a5675' }}>commented out (ignored)</span>}
      {mode === 'safe' && <span style={{ '--c': 'var(--warn)' }}>placeholder</span>}
    </div>
  )
}
