import { useEffect, useState } from 'react'
import { useApi } from '../api.js'

const PHASE = {
  hello: { c: '#7c9cff', name: 'Key exchange' },
  auth: { c: '#ffc857', name: 'Authentication (encrypted)' },
  data: { c: '#5ee08a', name: 'Encrypted data' },
}

export default function Tls() {
  const { data, error } = useApi('/tls', undefined, 0)
  const [shown, setShown] = useState(0)
  const [focus, setFocus] = useState(0)
  const [playing, setPlaying] = useState(false)
  const steps = data?.steps ?? []

  useEffect(() => {
    if (!playing) return
    if (shown >= steps.length) { setPlaying(false); return }
    const t = setTimeout(() => { setShown(s => s + 1); setFocus(shown) }, 1100)
    return () => clearTimeout(t)
  }, [playing, shown, steps.length])

  const current = steps[focus]

  return (
    <>
      <div className="card">
        <h3><span className="num">1</span>Putting it all together</h3>
        <p className="explain">
          The 🔒 in your browser is TLS, and it uses everything else in this app: <b>Diffie-Hellman</b> to agree on a key,
          <b> public-key signatures</b> and certificates to prove the server is who it claims, <b>hashes</b> to detect
          tampering, and <b>symmetric encryption</b> for the actual data. Press play to watch a TLS 1.3 handshake.
        </p>
        <div className="row">
          <button className="btn primary" onClick={() => { if (shown >= steps.length) setShown(0); setPlaying(true) }}>▶ Play</button>
          <button className="btn" disabled={shown >= steps.length} onClick={() => { setFocus(shown); setShown(s => s + 1) }}>Step →</button>
          <button className="btn" onClick={() => { setPlaying(false); setShown(0); setFocus(0) }}>Reset</button>
          <div className="legend" style={{ marginTop: 0 }}>
            {Object.values(PHASE).map(p => <span key={p.name} style={{ '--c': p.c }}>{p.name}</span>)}
          </div>
        </div>
      </div>

      <div className="card">
        <div className="seq">
          <div className="lifeline"><div className="box">💻 Browser</div></div>
          <div className="msgs">
            {steps.map((s, i) => (
              <div
                key={i}
                className={`msg ${s.from === 'client' ? 'right' : 'left'} ${i < shown ? 'shown' : ''} ${i === focus && i < shown ? 'focus' : ''}`}
                style={{ '--c': PHASE[s.phase].c }}
                onClick={() => setFocus(i)}
              >
                <div className="lbl">{s.label}</div>
                <div className="line" />
              </div>
            ))}
          </div>
          <div className="lifeline"><div className="box">🖥 Server</div></div>
          <div className="seq-poles" />
        </div>
        {current && shown > 0 && (
          <div className="query" style={{ marginTop: 16, borderColor: PHASE[current.phase].c }}>
            <b style={{ color: PHASE[current.phase].c }}>{current.label}</b>
            <span className="muted"> · {current.from === 'client' ? 'Browser → Server' : 'Server → Browser'}</span>
            <div style={{ fontFamily: 'inherit', marginTop: 6 }}>{current.detail}</div>
          </div>
        )}
        {error && <div className="error">{error}</div>}
      </div>
    </>
  )
}
