import { useEffect, useState } from 'react'
import { useApi } from '../api.js'

export default function Rsa() {
  const [p, setP] = useState(61)
  const [q, setQ] = useState(53)
  const [m, setM] = useState(42)
  const [shown, setShown] = useState(0)
  const { data, error } = useApi('/rsa', { p: Number(p), q: Number(q), message: Number(m) })

  useEffect(() => { setShown(0) }, [p, q, m])
  const total = data?.steps.length ?? 0

  return (
    <>
      <div className="card">
        <h3><span className="num">1</span>The padlock analogy</h3>
        <p className="explain">
          You hand out <b className="public">open padlocks</b> (your <b>public key</b>) to everyone. Anyone can snap one
          shut on a box, but only you hold the <b className="secret">key</b> (your <b>private key</b>) that opens it.
          RSA's security rests on one fact: multiplying two big primes is easy, but <b>factoring the result back is
          practically impossible</b> when the primes are hundreds of digits long.
        </p>
      </div>

      <div className="card">
        <h3><span className="num">2</span>Build a tiny RSA key pair</h3>
        <p className="explain">Real keys use 2048-bit numbers. We use small primes so you can follow the math.</p>
        <div className="row">
          <label className="field">Prime p<input type="number" value={p} onChange={e => setP(e.target.value)} /></label>
          <label className="field">Prime q<input type="number" value={q} onChange={e => setQ(e.target.value)} /></label>
          <label className="field">Message m (a number &lt; n)<input type="number" value={m} onChange={e => setM(e.target.value)} /></label>
        </div>
        <div className="chips" style={{ marginTop: 10 }}>
          {[[61, 53], [17, 23], [101, 113], [7919, 7907]].map(([a, b]) => (
            <button key={a} className="btn" onClick={() => { setP(a); setQ(b) }}>p={a}, q={b}</button>
          ))}
        </div>
        {error && <div className="error">{error}</div>}
        {data && !error && (
          <>
            <div className="steps" style={{ marginTop: 16 }}>
              {data.steps.map((s, i) => (
                <div key={i} className={`step ${i < shown ? 'shown' : ''}`}>
                  <div className="n">{i + 1}</div>
                  <div>
                    <div>{s.title}</div>
                    <div className="mono muted">{s.math}</div>
                  </div>
                </div>
              ))}
            </div>
            <div className="row" style={{ marginTop: 12 }}>
              <button className="btn primary" disabled={shown >= total} onClick={() => setShown(s => s + 1)}>Next step →</button>
              <button className="btn" onClick={() => setShown(total)}>Show all</button>
              <button className="btn" onClick={() => setShown(0)}>Reset</button>
            </div>
          </>
        )}
      </div>

      {data && !error && (
        <div className="card">
          <h3><span className="num">3</span>The result</h3>
          <div className="actors">
            <div className="actor">
              <div className="face">🧑</div>
              <div className="name">Alice (sender)</div>
              <div className="kv"><span className="k">message m</span><span className="v">{m}</span></div>
              <div className="kv"><span className="k">uses public (e, n)</span><span className="v public">({data.e}, {data.n})</span></div>
            </div>
            <div className="actor eve">
              <div className="face">🕵️</div>
              <div className="name">Eve sees on the wire</div>
              <div className="kv"><span className="k">ciphertext</span><span className="v warn">{data.cipher}</span></div>
              <div className="kv"><span className="k">public key</span><span className="v public">({data.e}, {data.n})</span></div>
              <p className="muted" style={{ fontSize: 12 }}>To get d, Eve must factor n = {data.n}. Easy here, impossible at 2048 bits.</p>
            </div>
            <div className="actor">
              <div className="face">👩‍💻</div>
              <div className="name">Bob (owner)</div>
              <div className="kv"><span className="k">private d</span><span className="v secret">{data.d}</span></div>
              <div className="kv"><span className="k">decrypts to</span><span className="v ok">{data.decrypted}</span></div>
            </div>
          </div>
          <p className="explain" style={{ marginTop: 14, marginBottom: 0 }}>
            <b>Digital signatures</b> run it backwards: Bob signs with his private key (s = mᵈ mod n = <span className="mono">{data.signature}</span>)
            and anyone can check with the public key (sᵉ mod n = <span className="mono ok">{data.signatureCheck}</span> = m ✓).
          </p>
        </div>
      )}
    </>
  )
}
