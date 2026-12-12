import { useState } from 'react'
import { useApi } from '../api.js'

// Map a number to a paint color, so the "mix colors" analogy is literal.
const paint = (n, p) => `hsl(${Math.round((n / p) * 360)} 70% 55%)`

function Swatch({ color, label }) {
  return (
    <div style={{ textAlign: 'center' }}>
      <div className="swatch" style={{ background: color }} />
      <div className="muted" style={{ fontSize: 12 }}>{label}</div>
    </div>
  )
}

export default function DiffieHellman() {
  const [p, setP] = useState(23)
  const [g, setG] = useState(5)
  const [a, setA] = useState(6)
  const [b, setB] = useState(15)
  const { data, error } = useApi('/dh', { p: Number(p), g: Number(g), a: Number(a), b: Number(b) })
  const P = Number(p)

  return (
    <>
      <div className="card">
        <h3><span className="num">1</span>The paint-mixing analogy</h3>
        <p className="explain">
          Alice and Bob agree on a <b className="public">public base color</b>. Each mixes in a <b className="secret">secret color</b> and
          sends the result over the open wire. Each then adds their own secret to what they received. Both end up with the
          <b> same final color</b>. Eve saw both mixtures but can't “un-mix” paint, so she can't get there.
          In math, “mixing” is modular exponentiation, and un-mixing is the hard <b>discrete logarithm</b> problem.
        </p>
        <div className="row">
          <label className="field">Public prime p<input type="number" value={p} onChange={e => setP(e.target.value)} /></label>
          <label className="field">Public base g<input type="number" value={g} onChange={e => setG(e.target.value)} /></label>
          <label className="field"><span>Alice's secret <span className="secret">a</span></span><input type="number" value={a} onChange={e => setA(e.target.value)} /></label>
          <label className="field"><span>Bob's secret <span className="secret">b</span></span><input type="number" value={b} onChange={e => setB(e.target.value)} /></label>
        </div>
        {error && <div className="error">{error}</div>}
      </div>

      {data && !error && (
        <div className="card">
          <h3><span className="num">2</span>Watch the exchange</h3>
          <div className="actors">
            <div className="actor">
              <div className="face">👩</div>
              <div className="name">Alice</div>
              <div className="row" style={{ justifyContent: 'center' }}>
                <Swatch color={paint(Number(g), P)} label={`g = ${g}`} />
                <span>+</span>
                <Swatch color={paint(Number(a), P)} label={<span className="secret">a = {a}</span>} />
                <span>=</span>
                <Swatch color={paint(data.A, P)} label={`A = ${data.A}`} />
              </div>
              <div className="mono muted">A = gᵃ mod p = {g}^{a} mod {p}</div>
              <hr style={{ borderColor: 'var(--border)' }} />
              <div className="muted" style={{ fontSize: 13 }}>Receives B = {data.B}, computes</div>
              <div className="mono">Bᵃ mod p = {data.B}^{a} mod {p}</div>
              <Swatch color={paint(data.aliceSecret, P)} label={<b className="ok">shared = {data.aliceSecret}</b>} />
            </div>

            <div className="actor eve">
              <div className="face">🕵️</div>
              <div className="name">Eve on the wire</div>
              <p className="muted" style={{ fontSize: 13 }}>Everything Eve can see:</p>
              <div className="kv"><span className="k">p, g</span><span className="v public">{p}, {g}</span></div>
              <div className="kv"><span className="k">Alice → Bob</span><span className="v">A = {data.A}</span></div>
              <div className="kv"><span className="k">Bob → Alice</span><span className="v">B = {data.B}</span></div>
              <div className="row" style={{ justifyContent: 'center' }}>
                <Swatch color={paint(data.A, P)} label="A" />
                <Swatch color={paint(data.B, P)} label="B" />
              </div>
              <p className="muted" style={{ fontSize: 12 }}>
                To get the secret she must find a from A = gᵃ mod p. With a 2048-bit p, that would take longer than
                the age of the universe.
              </p>
            </div>

            <div className="actor">
              <div className="face">👨</div>
              <div className="name">Bob</div>
              <div className="row" style={{ justifyContent: 'center' }}>
                <Swatch color={paint(Number(g), P)} label={`g = ${g}`} />
                <span>+</span>
                <Swatch color={paint(Number(b), P)} label={<span className="secret">b = {b}</span>} />
                <span>=</span>
                <Swatch color={paint(data.B, P)} label={`B = ${data.B}`} />
              </div>
              <div className="mono muted">B = gᵇ mod p = {g}^{b} mod {p}</div>
              <hr style={{ borderColor: 'var(--border)' }} />
              <div className="muted" style={{ fontSize: 13 }}>Receives A = {data.A}, computes</div>
              <div className="mono">Aᵇ mod p = {data.A}^{b} mod {p}</div>
              <Swatch color={paint(data.bobSecret, P)} label={<b className="ok">shared = {data.bobSecret}</b>} />
            </div>
          </div>
          <p className="explain" style={{ marginTop: 14, marginBottom: 0 }}>
            {data.aliceSecret === data.bobSecret
              ? <><b className="ok">✓ Same secret on both sides</b>, and it never crossed the wire. It now becomes the key for fast symmetric encryption.</>
              : <b className="bad">Secrets differ?! That shouldn't happen.</b>}
          </p>
        </div>
      )}
    </>
  )
}
