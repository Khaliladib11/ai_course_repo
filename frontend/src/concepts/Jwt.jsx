import { useEffect, useState } from 'react'
import { api, useApi } from '../api.js'

const DEFAULT_PAYLOAD = JSON.stringify({ sub: '42', name: 'Alice', role: 'user', exp: 1893456000 }, null, 2)

export default function Jwt() {
  const [payloadText, setPayloadText] = useState(DEFAULT_PAYLOAD)
  const [secret, setSecret] = useState('server-secret-key')
  const [token, setToken] = useState('')
  const [jsonError, setJsonError] = useState(null)
  const [signError, setSignError] = useState(null)

  // Sign whenever payload/secret change.
  useEffect(() => {
    let payload
    try { payload = JSON.parse(payloadText); setJsonError(null) } catch { setJsonError('Payload is not valid JSON'); return }
    const t = setTimeout(() => {
      api('/jwt/sign', { payload, secret: secret || 'x' })
        .then(d => { setToken(d.token); setSignError(null) })
        .catch(e => setSignError(e.message))
    }, 150)
    return () => clearTimeout(t)
  }, [payloadText, secret])

  const [tampered, setTampered] = useState('')
  useEffect(() => { setTampered(token) }, [token])
  const verify = useApi('/jwt/verify', { token: tampered || 'a.b.c', secret: secret || 'x' }, 150)

  const parts = token.split('.')

  const escalate = () => {
    // Attacker edits the payload part (it's just base64!) but can't re-sign without the secret.
    const [h, p, s] = tampered.split('.')
    try {
      const pad = p + '='.repeat((4 - (p.length % 4)) % 4)
      const obj = JSON.parse(atob(pad.replace(/-/g, '+').replace(/_/g, '/')))
      obj.role = 'admin'
      const np = btoa(JSON.stringify(obj)).replace(/=+$/, '').replace(/\+/g, '-').replace(/\//g, '_')
      setTampered(`${h}.${np}.${s}`)
    } catch { /* ignore malformed */ }
  }

  const v = verify.data
  const tParts = tampered.split('.')

  return (
    <>
      <div className="card">
        <h3><span className="num">1</span>Anatomy of a token</h3>
        <p className="explain">
          After you log in, many APIs give you a JWT: a small signed note saying who you are. It has three base64url parts:
          <b style={{ color: '#ff6b81' }}> header</b>.<b style={{ color: '#c792ea' }}>payload</b>.<b style={{ color: '#4fd1c5' }}>signature</b>.
          The payload is <b>only encoded, not encrypted</b>: anyone can read it. The signature is an HMAC over the first two parts
          using a secret only the server knows.
        </p>
        <div className="grid-2">
          <label className="field">Payload (claims)
            <textarea rows={7} value={payloadText} onChange={e => setPayloadText(e.target.value)} />
          </label>
          <div>
            <label className="field">Server secret<input type="text" value={secret} onChange={e => setSecret(e.target.value)} /></label>
            <div className="muted" style={{ fontSize: 13, marginTop: 10 }}>Signature =</div>
            <div className="mono" style={{ fontSize: 12 }}>
              HMAC-SHA256(<span style={{ color: '#ff6b81' }}>header</span> + "." + <span style={{ color: '#c792ea' }}>payload</span>, <span className="secret">secret</span>)
            </div>
          </div>
        </div>
        {(jsonError || signError) && <div className="error">{jsonError || signError}</div>}
        {token && (
          <div className="jwt" style={{ marginTop: 14 }}>
            <span className="h">{parts[0]}</span><span className="dot">.</span>
            <span className="p">{parts[1]}</span><span className="dot">.</span>
            <span className="s">{parts[2]}</span>
          </div>
        )}
      </div>

      <div className="card">
        <h3><span className="num">2</span>Try to tamper with it</h3>
        <p className="explain">
          You're an attacker holding Alice's token. Change her role to <b>admin</b> by editing the payload. The server
          recomputes the signature with its secret and compares.
        </p>
        <div className="row" style={{ marginBottom: 10 }}>
          <button className="btn danger" onClick={escalate}>✎ Change role → admin</button>
          <button className="btn" onClick={() => setTampered(token)}>Reset to original</button>
        </div>
        <textarea rows={3} value={tampered} onChange={e => setTampered(e.target.value)} />
        {verify.error && <div className="error">{verify.error}</div>}
        {v && !verify.error && (
          <div className="grid-2" style={{ marginTop: 14 }}>
            <div>
              <div className="muted" style={{ fontSize: 13, marginBottom: 4 }}>Decoded payload (anyone can read this)</div>
              <pre className="json">{JSON.stringify(v.payload, null, 2)}</pre>
            </div>
            <div>
              <div style={{ marginBottom: 8 }}>
                {v.valid ? <span className="pill ok ok">✓ Signature valid</span> : <span className="pill bad bad">✗ Signature invalid: rejected</span>}
              </div>
              <div className="kv"><span className="k">signature in token</span></div>
              <div className="mono" style={{ fontSize: 12, color: v.valid ? 'var(--ok)' : 'var(--danger)' }}>{tParts[2]}</div>
              <div className="kv" style={{ marginTop: 6 }}><span className="k">server expected</span></div>
              <div className="mono ok" style={{ fontSize: 12 }}>{v.expectedSig}</div>
              <p className="muted" style={{ fontSize: 13 }}>
                {v.valid
                  ? 'Nothing was changed, so the signatures match.'
                  : 'The payload changed, so the expected signature changed. Without the secret, the attacker can’t produce a matching one.'}
              </p>
            </div>
          </div>
        )}
        <p className="explain" style={{ marginTop: 12, marginBottom: 0 }}>
          <b>Takeaways:</b> never put secrets in a JWT payload, always verify the signature (and reject <span className="mono">alg: none</span>),
          use a long random secret, and keep expiry times short.
        </p>
      </div>
    </>
  )
}
