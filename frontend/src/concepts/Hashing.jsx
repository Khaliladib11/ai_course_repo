import { useState } from 'react'
import { useApi } from '../api.js'

function BitGrid({ bits, diff }) {
  return (
    <div className="bitgrid">
      {bits.split('').map((b, i) => (
        <div key={i} className={`bit ${diff?.[i] ? 'diff' : b === '1' ? 'on' : ''}`} title={`bit ${i}: ${b}`} />
      ))}
    </div>
  )
}

export default function Hashing() {
  const [a, setA] = useState('hello world')
  const [b, setB] = useState('hello world!')
  const { data, error } = useApi('/hash', { text: a, compare: b })
  const pct = data ? (data.changedBits / 256) * 100 : 0

  return (
    <>
      <div className="card">
        <h3><span className="num">1</span>What is a hash?</h3>
        <p className="explain">
          A hash function turns <b>any input</b> into a <b>fixed-size fingerprint</b>. It is one-way: you can't
          get the input back from the hash. Same input, same hash, every time. Websites store password hashes
          instead of passwords, and downloads publish hashes so you can check a file wasn't tampered with.
        </p>
        <label className="field">Type anything
          <input type="text" value={a} onChange={e => setA(e.target.value)} />
        </label>
        {data && (
          <div style={{ marginTop: 12 }}>
            {Object.entries(data.a).map(([k, v]) => (
              <div className="hash-line" key={k}>
                <div className="algo">{k}{k !== 'sha256' && <div className="bad" style={{ fontSize: 10 }}>broken</div>}</div>
                <div className="mono">{v}</div>
              </div>
            ))}
          </div>
        )}
      </div>

      <div className="card">
        <h3><span className="num">2</span>The avalanche effect</h3>
        <p className="explain">
          Change <b>one character</b> and about <b>half of the 256 output bits</b> flip. Similar inputs give
          completely unrelated hashes, so an attacker can't tell they were close. Red squares are bits that differ.
        </p>
        <div className="grid-2">
          <label className="field">Input A<input type="text" value={a} onChange={e => setA(e.target.value)} /></label>
          <label className="field">Input B<input type="text" value={b} onChange={e => setB(e.target.value)} /></label>
        </div>
        {data && (
          <>
            <BitGrid bits={data.bitsB} diff={data.diff} />
            <div className="row" style={{ justifyContent: 'space-between' }}>
              <span className="muted">SHA-256 bits changed</span>
              <b>{data.changedBits} / 256 ({pct.toFixed(1)}%)</b>
            </div>
            <div className="meter" style={{ marginTop: 6 }}>
              <div style={{ width: `${pct}%`, background: 'var(--danger)' }} />
            </div>
          </>
        )}
      </div>

      <div className="card">
        <h3><span className="num">3</span>Why we salt password hashes</h3>
        <p className="explain">
          If two users pick the same password, their plain hashes match, and attackers can look them up in
          huge pre-computed tables. A <b>salt</b> is random data added before hashing, so the same password
          produces a <b>different hash per user</b>. The salt is stored next to the hash; it doesn't need to be secret.
        </p>
        {data && (
          <div className="grid-2">
            {data.salted.map((s, i) => (
              <div key={i} className="actor" style={{ textAlign: 'left' }}>
                <div className="name">User {i + 1}: password “{a}”</div>
                <div className="kv"><span className="k">salt</span><span className="v warn">{s.salt}</span></div>
                <div className="mono muted" style={{ marginTop: 6 }}>sha256(<span className="warn">{s.salt}</span> + password) =</div>
                <div className="mono">{s.hash}</div>
              </div>
            ))}
          </div>
        )}
        <p className="explain" style={{ marginTop: 12, marginBottom: 0 }}>
          In real systems, use a deliberately <b>slow</b> password hash like bcrypt, scrypt or Argon2, not plain SHA-256.
        </p>
      </div>
      {error && <div className="error">{error}</div>}
    </>
  )
}
