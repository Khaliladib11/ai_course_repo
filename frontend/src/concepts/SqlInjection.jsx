import { useState } from 'react'
import { useApi } from '../api.js'

const PAYLOADS = [
  { label: 'Normal login', u: 'alice', p: 'wonderland' },
  { label: 'Wrong password', u: 'alice', p: 'guess' },
  { label: "Always true: ' OR '1'='1", u: 'anyone', p: "' OR '1'='1" },
  { label: "Comment out: admin'--", u: "admin'--", p: 'whatever' },
  { label: 'Stray quote', u: "O'Brien", p: 'x' },
]

export default function SqlInjection() {
  const [u, setU] = useState('alice')
  const [p, setP] = useState('wonderland')
  const [mode, setMode] = useState('vulnerable')
  const { data, error } = useApi('/sqli', { username: u, password: p, mode }, 100)

  return (
    <>
      <div className="card">
        <h3><span className="num">1</span>A login form</h3>
        <p className="explain">
          The server builds a SQL query to check your login. If it <b>glues your input into the query text</b>, a
          single quote <span className="mono">'</span> lets you close the string and start writing <b>your own SQL</b>.
          Try the attacks below, then flip to the safe version.
        </p>
        <div className="row" style={{ marginBottom: 12 }}>
          <div className="toggle">
            <button className={mode === 'vulnerable' ? 'on bad' : ''} onClick={() => setMode('vulnerable')}>⚠ String concatenation</button>
            <button className={mode === 'safe' ? 'on ok' : ''} onClick={() => setMode('safe')}>✓ Parameterized query</button>
          </div>
        </div>
        <div className="grid-2">
          <label className="field">Username<input type="text" value={u} onChange={e => setU(e.target.value)} /></label>
          <label className="field">Password<input type="text" value={p} onChange={e => setP(e.target.value)} /></label>
        </div>
        <div className="chips" style={{ marginTop: 10 }}>
          {PAYLOADS.map(x => (
            <button key={x.label} className={`btn ${x.label.includes("'") ? 'danger' : ''}`} onClick={() => { setU(x.u); setP(x.p) }}>{x.label}</button>
          ))}
        </div>
      </div>

      {data && (
        <div className="card">
          <h3><span className="num">2</span>The query the database receives</h3>
          <div className="query">
            {data.segments.map((s, i) => <span key={i} className={`seg-${s.type}`}>{s.text}</span>)}
          </div>
          <div className="legend">
            <span style={{ '--c': 'var(--accent-2)' }}>SQL from the developer</span>
            <span style={{ '--c': 'var(--ok)' }}>data (inside quotes)</span>
            {mode === 'vulnerable' && <span style={{ '--c': 'var(--danger)' }}>YOUR input running as SQL code</span>}
            {mode === 'vulnerable' && <span style={{ '--c': '#4a5675' }}>commented out (ignored)</span>}
            {mode === 'safe' && <span style={{ '--c': 'var(--warn)' }}>placeholder</span>}
          </div>
          {data.params && (
            <div className="query" style={{ marginTop: 10 }}>
              <span className="muted">params sent separately → </span>
              {data.params.map((x, i) => <span key={i}><span className="seg-data">{JSON.stringify(x)}</span>{i === 0 ? ', ' : ''}</span>)}
            </div>
          )}
          <p className="explain" style={{ marginTop: 12 }}>
            {data.injected ? <b className="bad">Injection! </b> : <b className="ok">Safe. </b>}
            {data.explanation}
          </p>
        </div>
      )}

      {data && (
        <div className="card">
          <h3><span className="num">3</span>Result</h3>
          {data.rows.length ? (
            <>
              <p className={data.injected ? 'bad' : 'ok'} style={{ marginTop: 0 }}>
                <b>Logged in as {data.rows[0].username}</b> ({data.rows.length} row{data.rows.length > 1 ? 's' : ''} returned)
              </p>
              <table className="users">
                <thead><tr><th>id</th><th>username</th><th>password</th><th>role</th></tr></thead>
                <tbody>{data.rows.map(r => <tr key={r.id}><td>{r.id}</td><td>{r.username}</td><td className="mono">{r.password}</td><td>{r.role}</td></tr>)}</tbody>
              </table>
            </>
          ) : <p className="muted" style={{ margin: 0 }}>Login failed: no rows matched.</p>}
          <p className="explain" style={{ marginTop: 14, marginBottom: 0 }}>
            <b>Fix:</b> always use parameterized queries / prepared statements (or an ORM that uses them).
            Never build SQL with string concatenation or f-strings. (And never store plain-text passwords like this demo table does.)
          </p>
        </div>
      )}
      {error && <div className="error">{error}</div>}
    </>
  )
}
