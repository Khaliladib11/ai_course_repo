import { useEffect, useState } from 'react'
import { useApi } from '../api.js'

const STEP = 30
const ALPHABET = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ234567'

// 20 random bytes (160 bits, the size RFC 4226 recommends) as Base32.
function randomSecret() {
  const bytes = crypto.getRandomValues(new Uint8Array(20))
  let bits = 0, value = 0, out = ''
  for (const b of bytes) {
    value = (value << 8) | b
    bits += 8
    while (bits >= 5) {
      out += ALPHABET[(value >>> (bits - 5)) & 31]
      bits -= 5
    }
  }
  return out // 160 bits is a multiple of 5, so nothing is left over
}

const group = s => s.replace(/\s+/g, '').replace(/(.{4})/g, '$1 ').trim()
// .mono breaks anywhere; keep short numbers and bytes whole.
const whole = { wordBreak: 'normal' }
const hhmmss = t => new Date(t * 1000).toISOString().slice(11, 19)

// The current Unix time in whole seconds, updated every second.
function useNow() {
  const [now, setNow] = useState(() => Math.floor(Date.now() / 1000))
  useEffect(() => {
    const id = setInterval(() => setNow(Math.floor(Date.now() / 1000)), 1000)
    return () => clearInterval(id)
  }, [])
  return now
}

function Device({ face, name, secret, code, left, clock }) {
  return (
    <div className="actor">
      <div className="face" aria-hidden="true">{face}</div>
      <div className="name">{name}</div>
      <div className="kv"><span className="k">secret</span><span className="v secret">{group(secret).slice(0, 19)}…</span></div>
      <div className="kv"><span className="k">clock</span><span className="v">{hhmmss(clock)} UTC</span></div>
      <div className="mono" style={{ fontSize: 32, fontWeight: 700, letterSpacing: 4, margin: '8px 0' }}>
        {code ? `${code.slice(0, 3)} ${code.slice(3)}` : '··· ···'}
      </div>
      <div className="meter" aria-hidden="true">
        <div style={{ width: `${(left / STEP) * 100}%`, background: left <= 5 ? 'var(--warn)' : 'var(--accent)' }} />
      </div>
      <div className="muted" style={{ fontSize: 12, marginTop: 4 }}>new code in {left}s</div>
    </div>
  )
}

export default function Totp() {
  const [secret, setSecret] = useState(randomSecret)
  const [drift, setDrift] = useState(0) // seconds the phone's clock is off by
  const now = useNow()

  // Only the 30-second step goes into the request, so the page refetches once
  // per step (or when an input changes), not every second.
  const step = Math.floor(now / STEP)
  const phoneTime = Math.max(0, now + drift)
  const phoneStep = Math.floor(phoneTime / STEP)
  const server = useApi('/totp', { secret, at: step * STEP })
  const phone = useApi('/totp', { secret, at: phoneStep * STEP })
  const d = server.data
  const left = STEP - (now % STEP)
  const phoneLeft = STEP - (phoneTime % STEP)

  const accepted = d && phone.data && d.window.some(w => w.counter === phone.data.counter)
  const masked = d ? parseInt(d.slice, 16) & 0x7fffffff : 0
  const hmacBytes = d ? d.hmac.match(/../g) : []

  return (
    <>
      <div className="card">
        <h3><span className="num">1</span>Phone and server</h3>
        <p className="explain">
          When you turn on two-factor login, the site shows a QR code. It holds one thing: a <b>shared secret</b>.
          Your phone and the server both keep a copy. After that, <b>nothing is sent to your phone</b>: both sides
          take the secret and the <b>current time</b>, and work out the same six digits on their own.
          (Don't paste a real authenticator secret here.)
        </p>
        <div className="row">
          <label className="field">Shared secret (Base32)
            <input type="text" className="mono" value={secret} maxLength={80} spellCheck={false}
              onChange={e => setSecret(e.target.value)} />
          </label>
          <button className="btn" onClick={() => setSecret(randomSecret())} style={{ alignSelf: 'flex-end' }}>New secret</button>
        </div>
        <div className="grid-2" style={{ marginTop: 14 }}>
          <Device face="📱" name="Your phone" secret={secret} code={d?.code} left={left} clock={now} />
          <Device face="🖥️" name="The server" secret={secret} code={d?.code} left={left} clock={now} />
        </div>
      </div>

      {d && (
        <div className="card">
          <h3><span className="num">2</span>How the code is made</h3>
          <p className="explain">
            This is <b>TOTP</b> (RFC 6238). It's an <b>HMAC</b> of the time, cut down to six digits.
          </p>
          <div className="steps">
            <div className="step shown">
              <span className="n">1</span>
              <div style={{ minWidth: 0 }}>
                <b>Count the 30-second steps</b> since 1 January 1970:{' '}
                <span className="mono" style={whole}>{d.counter * STEP} ÷ 30 = <b>{d.counter}</b></span>.
                As 8 bytes: <span className="mono" style={whole}>{d.counter.toString(16).padStart(16, '0').match(/../g).join(' ')}</span>
              </div>
            </div>
            <div className="step shown">
              <span className="n">2</span>
              <div style={{ minWidth: 0 }}>
                <b>HMAC-SHA1</b> of the counter, keyed with the secret (20 bytes):
                <div className="query" style={{ marginTop: 6, lineHeight: 1.6, wordBreak: 'normal' }}>
                  {hmacBytes.map((b, i) => {
                    const chosen = i >= d.offset && i < d.offset + 4
                    const last = i === hmacBytes.length - 1
                    return (
                      <span key={i}>
                        <span className={chosen ? 'seg-param' : last ? 'seg-data' : ''}>{b}</span>{i < hmacBytes.length - 1 ? ' ' : ''}
                      </span>
                    )
                  })}
                </div>
                <div className="legend">
                  <span style={{ '--c': 'var(--ok)' }}>last byte: picks the offset</span>
                  <span style={{ '--c': 'var(--warn)' }}>the 4 chosen bytes</span>
                </div>
              </div>
            </div>
            <div className="step shown">
              <span className="n">3</span>
              <div style={{ minWidth: 0 }}>
                <b>Pick 4 bytes.</b> The low 4 bits of the last byte (<span className="mono" style={whole}>{hmacBytes[19]}</span>) give the
                offset <span className="mono" style={whole}><b>{d.offset}</b></span>, so take bytes {d.offset} to {d.offset + 3}:{' '}
                <span className="mono seg-param" style={whole}>{d.slice.match(/../g).join(' ')}</span>
              </div>
            </div>
            <div className="step shown">
              <span className="n">4</span>
              <div style={{ minWidth: 0 }}>
                <b>Make six digits.</b> Clear the top bit: <span className="mono" style={whole}>{masked.toLocaleString()}</span>.
                Keep the remainder after dividing by 1,000,000 and pad to six digits:{' '}
                <span className="mono" style={{ fontSize: 16, wordBreak: 'normal' }}><b>{d.code}</b></span>
              </div>
            </div>
          </div>
        </div>
      )}

      <div className="card">
        <h3><span className="num">3</span>The clock drifts</h3>
        <p className="explain">
          Phone clocks are never exactly right. So the server doesn't only accept the code for <b>this</b> step: it
          also accepts the <b>previous and next</b> one, about 30 seconds either way. Move your phone's clock and see
          when the server starts saying no.
        </p>
        <label style={{ display: 'block' }}>
          Phone clock is off by: <b className="mono">{drift > 0 ? '+' : ''}{drift} s</b>
          <input type="range" min="-90" max="90" step="1" value={drift}
            onChange={e => setDrift(Number(e.target.value))}
            aria-valuetext={`${drift} seconds`} />
        </label>
        {d && phone.data && (
          <div className="grid-2" style={{ marginTop: 12 }}>
            <Device face="📱" name="Your phone" secret={secret} code={phone.data.code} left={phoneLeft} clock={phoneTime} />
            <div className="actor">
              <div className="face" aria-hidden="true">🖥️</div>
              <div className="name">The server accepts</div>
              {d.window.map(w => (
                <div key={w.counter} className="kv">
                  <span className="k">
                    {w.counter < d.counter ? 'previous' : w.counter > d.counter ? 'next' : 'current'} step
                  </span>
                  <span className={`v ${w.counter === phone.data.counter ? 'ok' : ''}`}>{w.code}</span>
                </div>
              ))}
              <div style={{ marginTop: 10 }}>
                {accepted
                  ? <span className="pill ok">✓ Code accepted</span>
                  : <span className="pill bad">✗ Code rejected: the clocks are too far apart</span>}
              </div>
            </div>
          </div>
        )}
      </div>

      <div className="card">
        <h3><span className="num">4</span>What it doesn't stop</h3>
        <p className="explain">
          A code from your phone proves you have the secret <b>right now</b>. It doesn't prove <b>which site</b> you
          typed it into. A <b>phishing</b> site can copy the real login page, ask for your password and your code,
          and pass both to the real site within seconds, while the code still works.
        </p>
        <p className="explain" style={{ marginBottom: 0 }}>
          <b>Passkeys</b> (WebAuthn) stop this. Your device signs a challenge that includes the site's real address,
          so a signature made on a fake site is useless on the real one. There's nothing for you to type, so there's
          nothing to steal.
        </p>
      </div>
      {(server.error || phone.error) && <div className="error">{server.error || phone.error}</div>}
    </>
  )
}
