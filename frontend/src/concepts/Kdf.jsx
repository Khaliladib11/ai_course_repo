import { useState } from 'react'
import { useApi } from '../api.js'
import { human, bigNumber } from '../format.js'

const CANDIDATES = 1e10 // a 10-billion-word guess list

function randomSalt() {
  const bytes = crypto.getRandomValues(new Uint8Array(16))
  return [...bytes].map(b => b.toString(16).padStart(2, '0')).join('')
}

function ms(v) {
  if (v < 0.001) return `${(v * 1000).toFixed(2)} µs`
  if (v < 1000) return `${v.toFixed(v < 10 ? 2 : 0)} ms`
  return `${(v / 1000).toFixed(2)} s`
}

export default function Kdf() {
  const [password, setPassword] = useState('hunter2')
  const [power, setPower] = useState(5) // iterations = 10^power, a log-scale slider
  const [salt, setSalt] = useState(randomSalt)
  const iterations = Math.max(1, Math.round(10 ** power))
  const { data, error } = useApi('/kdf', { password, iterations, salt }, 400)

  return (
    <>
      <div className="card">
        <h3><span className="num">1</span>Hash it once, or a million times</h3>
        <p className="explain">
          A normal hash like SHA-256 is built to be <b>fast</b>. That's bad for passwords: if attackers steal the
          hashes, they can test billions of guesses per second. <b>Key stretching</b> runs the hash over and over,
          so every guess costs more. Drag the slider and watch both sides. (Don't type a real password.)
        </p>
        <div className="row">
          <label style={{ flex: 1 }}>Password
            <input value={password} maxLength={64} onChange={e => setPassword(e.target.value)} style={{ width: '100%' }} />
          </label>
          <button className="btn" onClick={() => setSalt(randomSalt())}>New salt</button>
        </div>
        <label style={{ display: 'block', marginTop: 12 }}>
          PBKDF2 iterations: <b className="mono">{iterations.toLocaleString()}</b>
          <input type="range" min="0" max="6" step="0.05" value={power}
            onChange={e => setPower(Number(e.target.value))} style={{ width: '100%' }}
            aria-valuetext={`${iterations.toLocaleString()} iterations`} />
        </label>
        <div className="muted mono" style={{ fontSize: 12 }}>salt {salt}</div>
        {data && (
          <div className="grid-2" style={{ marginTop: 12 }}>
            <div className="query">
              <div className="muted">SHA-256 (once) · {ms(data.sha256.ms)}</div>
              <div style={{ wordBreak: 'break-all' }}>{data.sha256.hash}</div>
            </div>
            <div className="query">
              <div className="muted">PBKDF2 × {iterations.toLocaleString()} · {ms(data.pbkdf2.ms)}</div>
              <div style={{ wordBreak: 'break-all' }}>{data.pbkdf2.hash}</div>
            </div>
          </div>
        )}
      </div>

      {data && (
        <div className="card">
          <h3><span className="num">2</span>You compared with the attacker</h3>
          <div className="grid-2">
            <div>
              <div className="muted" style={{ fontSize: 13 }}>Your login takes</div>
              <div style={{ fontSize: 28, fontWeight: 700 }}>{ms(data.pbkdf2.ms)}</div>
              <p className="explain">You hash <b>one</b> password per login, so this is barely noticeable.</p>
            </div>
            <div>
              <div className="muted" style={{ fontSize: 13 }}>Each guess is now slower by</div>
              <div style={{ fontSize: 28, fontWeight: 700, color: 'var(--ok)' }}>{bigNumber(data.slowdown)}×</div>
              <p className="explain">The attacker hashes <b>billions</b> of guesses, so they feel every iteration.</p>
            </div>
          </div>
          {data.attacker.map(a => (
            <div key={a.name} className="kv">
              <span>{a.name}</span>
              <span className="v mono">
                <span className="muted">{bigNumber(a.guessesPerSecFast)}/s</span> → <b>{bigNumber(a.guessesPerSecSlow)}/s</b>
              </span>
            </div>
          ))}
        </div>
      )}

      {data && (
        <div className="card">
          <h3><span className="num">3</span>Time to crack</h3>
          <p className="explain">
            Time to try a list of <b>{bigNumber(CANDIDATES)}</b> candidate passwords against one stolen hash:
          </p>
          {data.attacker.map(a => (
            <div key={a.name} className="kv">
              <span>{a.name}</span>
              <span className="v">
                <span style={{ color: 'var(--danger)' }}>SHA-256: {human(CANDIDATES / a.guessesPerSecFast)}</span>
                {'  ·  '}
                <b style={{ color: 'var(--ok)' }}>PBKDF2: {human(CANDIDATES / a.guessesPerSecSlow)}</b>
              </span>
            </div>
          ))}
        </div>
      )}

      <div className="card">
        <h3><span className="num">4</span>What to use</h3>
        <p className="explain" style={{ marginBottom: 0 }}>
          Don't build this yourself. Use a maintained library with a <b>password hashing</b> algorithm:
          <b> Argon2id</b> first, then <b>scrypt</b> or <b>bcrypt</b>, or <b>PBKDF2</b> with a high iteration count if
          you need a standard one. Look up today's recommended settings in the OWASP Password Storage Cheat Sheet:
          they go up as hardware gets faster.
        </p>
      </div>
      {error && <div className="error">{error}</div>}
    </>
  )
}
