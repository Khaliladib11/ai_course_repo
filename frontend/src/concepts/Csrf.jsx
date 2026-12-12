import { useEffect, useState } from 'react'
import { api, useApi } from '../api.js'

const START = 1000
const STOLEN = 500

// Simulated: evil.example and bank.example are only drawn here. The page calls
// nothing but its own /api/csrf, which works out what the browser would do.
export default function Csrf() {
  const [method, setMethod] = useState('POST')
  const [sameSite, setSameSite] = useState('none')
  const [csrfToken, setCsrfToken] = useState(false)
  const [balance, setBalance] = useState(START)
  const [outcome, setOutcome] = useState(null)
  // Changing a defense starts a new attempt, so the old result can't contradict it.
  useEffect(() => { setOutcome(null) }, [method, sameSite, csrfToken])
  const [busy, setBusy] = useState(false)
  const body = { method, sameSite, csrfToken }
  const { data, error } = useApi('/csrf', body, 100)
  const [clickError, setClickError] = useState(null)

  async function claim() {
    setBusy(true)
    try {
      const d = await api('/csrf', body)
      if (d.attackWorked) setBalance(b => Math.max(0, b - STOLEN))
      setOutcome(d)
      setClickError(null)
    } catch (e) {
      setClickError(e.message)
    } finally {
      setBusy(false)
    }
  }

  function reset() {
    setBalance(START)
    setOutcome(null)
    setClickError(null)
  }

  return (
    <>
      <div className="card">
        <h3><span className="num">1</span>The trap</h3>
        <p className="explain">
          You're logged in to your bank in one tab. In another tab you open a page that promises a prize. Your
          browser <b>attaches cookies automatically</b>, so that page can make your browser send a request to the
          bank <b>as you</b>. This is <b>cross-site request forgery</b>. (Simulated: nothing is sent to another site.)
        </p>
        <div className="grid-2">
          <div className="actor">
            <div className="face">🏦</div>
            <div className="name">bank.example</div>
            <div className="muted" style={{ fontSize: 13 }}>Logged in as you</div>
            <div style={{ fontSize: 28, fontWeight: 700, color: balance < START ? 'var(--danger)' : 'var(--ok)' }}>
              {balance.toLocaleString()}
            </div>
            <div className="muted" style={{ fontSize: 12 }}>balance</div>
          </div>
          <div className="actor eve">
            <div className="face">🎁</div>
            <div className="name">evil.example</div>
            <p className="muted" style={{ fontSize: 13 }}>Congratulations! You've won a prize.</p>
            <div className="row" style={{ justifyContent: 'center' }}>
              <button className="btn primary" onClick={claim} disabled={busy}>Claim your prize</button>
              <button className="btn" onClick={reset}>Reset</button>
            </div>
          </div>
        </div>
        <div aria-live="polite">
          {outcome && (
            <p className="explain" style={{ marginTop: 12, marginBottom: 0 }}>
              <span className={`pill ${outcome.attackWorked ? 'bad' : 'ok'}`}>
                {outcome.attackWorked ? `⚠ ${STOLEN} stolen` : '✓ Blocked'} · HTTP {outcome.status}
              </span>{' '}
              {outcome.explanation}
            </p>
          )}
        </div>
        {clickError && <div className="error">{clickError}</div>}
      </div>

      {data && (
        <div className="card">
          <h3><span className="num">2</span>The forged request</h3>
          <p className="explain">
            This is what your browser sends to the bank when you click. evil.example never sees your cookie: it
            just makes your browser do the sending.
          </p>
          <div className="query">
            {data.request.split('\n').map((line, i, all) => (
              <span key={i}>
                {line.startsWith('Cookie:') ? <span className="seg-injected">{line}</span> : line}
                {i < all.length - 1 ? '\n' : ''}
              </span>
            ))}
          </div>
          <div className="legend">
            {data.cookieSent
              ? <span style={{ '--c': 'var(--danger)' }}>your session cookie, attached by the browser</span>
              : <span style={{ '--c': 'var(--ok)' }}>no Cookie header: the browser kept it back</span>}
          </div>
        </div>
      )}

      <div className="card">
        <h3><span className="num">3</span>Defenses</h3>
        <p className="explain">
          Change how the bank built its transfer and its cookie, then press <b>Claim your prize</b> again.
        </p>
        <div className="row" style={{ marginBottom: 12 }}>
          <div>
            <div className="muted" style={{ fontSize: 13, marginBottom: 4 }}>Transfer uses</div>
            <div className="toggle">
              <button className={method === 'GET' ? 'on bad' : ''} aria-pressed={method === 'GET'} onClick={() => setMethod('GET')}>GET</button>
              <button className={method === 'POST' ? 'on' : ''} aria-pressed={method === 'POST'} onClick={() => setMethod('POST')}>POST</button>
            </div>
          </div>
          <div>
            <div className="muted" style={{ fontSize: 13, marginBottom: 4 }}>Cookie SameSite</div>
            <div className="toggle">
              {['none', 'lax', 'strict'].map(v => (
                <button key={v} className={sameSite === v ? `on ${v === 'none' ? 'bad' : 'ok'}` : ''} aria-pressed={sameSite === v} onClick={() => setSameSite(v)}>
                  {v[0].toUpperCase() + v.slice(1)}
                </button>
              ))}
            </div>
          </div>
          <div>
            <div className="muted" style={{ fontSize: 13, marginBottom: 4 }}>CSRF token</div>
            <div className="toggle">
              <button className={!csrfToken ? 'on bad' : ''} aria-pressed={!csrfToken} onClick={() => setCsrfToken(false)}>Off</button>
              <button className={csrfToken ? 'on ok' : ''} aria-pressed={csrfToken} onClick={() => setCsrfToken(true)}>On</button>
            </div>
          </div>
        </div>
        {data && (
          <>
            <div className="steps">
              {data.steps.map((s, i) => (
                <div key={i} className="step shown">
                  <span className="n">{i + 1}</span>
                  <div><b>{s.title}</b><div className="muted" style={{ fontSize: 13 }}>{s.detail}</div></div>
                </div>
              ))}
            </div>
            <p className="explain" style={{ marginTop: 12, marginBottom: 0 }}>
              {data.attackWorked ? <b className="bad">Attack works. </b> : <b className="ok">Blocked. </b>}
              {data.explanation}
            </p>
          </>
        )}
      </div>

      <div className="card">
        <h3><span className="num">4</span>Lesson</h3>
        <p className="explain" style={{ marginBottom: 0 }}>
          <b>1. Never change data on GET.</b> Links, images and redirects all make GET requests, and Lax cookies
          still go with them. <b>2. Set SameSite</b> to Lax or Strict on session cookies. <b>3. Use CSRF tokens</b>:
          a secret value in each real form that other sites can't read. But <b>XSS on the same site defeats both</b>:
          a script running on bank.example sends same-site requests and can read the token.
        </p>
      </div>
      {error && <div className="error">{error}</div>}
    </>
  )
}
