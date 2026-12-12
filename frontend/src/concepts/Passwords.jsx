import { useState } from 'react'
import { useApi } from '../api.js'

function human(sec) {
  if (sec < 1) return 'instantly'
  const units = [['years', 31557600], ['days', 86400], ['hours', 3600], ['minutes', 60], ['seconds', 1]]
  if (sec > 31557600 * 1e9) return 'billions of years+'
  for (const [name, s] of units) {
    if (sec >= s) {
      const v = sec / s
      return `${v >= 1e6 ? v.toExponential(1) : v >= 100 ? Math.round(v).toLocaleString() : v.toFixed(1)} ${name}`
    }
  }
}

const LEVELS = [
  { label: 'Very weak', color: '#ff6b81' },
  { label: 'Weak', color: '#ff9f6b' },
  { label: 'Fair', color: '#ffc857' },
  { label: 'Strong', color: '#9be36b' },
  { label: 'Very strong', color: '#5ee08a' },
]

export default function Passwords() {
  const [pw, setPw] = useState('Summer2024')
  const [show, setShow] = useState(true)
  const { data, error } = useApi('/password', { password: pw }, 120)
  const level = data ? LEVELS[data.score] : LEVELS[0]
  const maxLog = 30 // log10 seconds scale for the bars

  return (
    <>
      <div className="card">
        <h3><span className="num">1</span>Type a password</h3>
        <p className="explain">
          Attackers who steal a password database don't “hack” each password. They <b>guess</b> billions per second
          and hash each guess until one matches. Strength is about how many guesses that takes, measured in
          <b> bits of entropy</b>: every extra bit doubles the work. (Don't type a real password; this is sent to the local backend.)
        </p>
        <div className="row">
          <input type={show ? 'text' : 'password'} value={pw} onChange={e => setPw(e.target.value)} style={{ flex: 1 }} />
          <button className="btn" onClick={() => setShow(s => !s)}>{show ? 'Hide' : 'Show'}</button>
        </div>
        <div className="chips" style={{ marginTop: 10 }}>
          {['password', 'Summer2024', 'Tr0ub4dor&3', 'correct horse battery staple', 'x7$Kq!9vLp#2Wm'].map(s => (
            <button key={s} className="btn" onClick={() => setPw(s)}>{s}</button>
          ))}
        </div>
      </div>

      {data && (
        <div className="card">
          <h3><span className="num">2</span>Entropy</h3>
          <div className="row" style={{ justifyContent: 'space-between' }}>
            <b style={{ color: level.color, fontSize: 20 }}>{level.label}</b>
            <span className="mono">{data.entropy} bits</span>
          </div>
          <div className="meter" style={{ margin: '8px 0 16px' }}>
            <div style={{ width: `${Math.min(100, data.entropy)}%`, background: level.color }} />
          </div>
          {data.isCommon && <div className="error">This is one of the most common passwords. It's in every attacker's list and gets cracked in the first few guesses.</div>}
          <div className="grid-2" style={{ marginTop: 10 }}>
            <div>
              <div className="muted" style={{ fontSize: 13, marginBottom: 6 }}>Character pools used</div>
              {data.pools.map(p => (
                <div key={p.name} className="kv">
                  <span className={p.used ? 'ok' : 'muted'}>{p.used ? '✓' : '○'} {p.name}</span>
                  <span className="v">+{p.size}</span>
                </div>
              ))}
            </div>
            <div className="query" style={{ alignSelf: 'start' }}>
              <div className="muted">entropy = length × log₂(pool)</div>
              <div>= {data.length} × log₂({data.charset || 0})</div>
              <div>≈ <b>{data.entropy} bits</b></div>
              <div className="muted">≈ {data.charset ? `2^${Math.round(data.entropy)}` : 0} possible passwords</div>
            </div>
          </div>
          <p className="explain" style={{ marginTop: 14, marginBottom: 0 }}>
            Notice that <b>length beats complexity</b>: “correct horse battery staple” is easy to remember and far stronger
            than “Tr0ub4dor&3”. (This simple estimate ignores dictionary attacks, so real strength of word-based
            passwords is lower but still good.)
          </p>
        </div>
      )}

      {data && (
        <div className="card">
          <h3><span className="num">3</span>Time to crack (average)</h3>
          {data.attackers.map(a => {
            const lg = Math.max(0, Math.log10(a.seconds + 1))
            return (
              <div key={a.name} style={{ marginBottom: 12 }}>
                <div className="row" style={{ justifyContent: 'space-between', fontSize: 14 }}>
                  <span>{a.name} <span className="muted mono">({a.rate.toExponential(0)} guesses/s)</span></span>
                  <b>{human(a.seconds)}</b>
                </div>
                <div className="meter" style={{ marginTop: 4 }}>
                  <div style={{ width: `${Math.min(100, (lg / maxLog) * 100)}%`, background: lg < 5 ? 'var(--danger)' : lg < 9 ? 'var(--warn)' : 'var(--ok)' }} />
                </div>
              </div>
            )
          })}
          <p className="explain" style={{ marginBottom: 0 }}>
            Compare the two GPU cluster rows: a <b>slow hash like bcrypt</b> cuts the attacker's speed ten-million-fold. Bars are on a log scale.
          </p>
        </div>
      )}
      {error && <div className="error">{error}</div>}
    </>
  )
}
