import { useEffect, useRef, useState } from 'react'
import GameShell, { checkAnswer } from './GameShell.jsx'

const GAME = 'rsa'
const MAX_FACTOR = 100000000
// Divisions tried per animation frame, so the count visibly climbs and the page stays responsive.
const PER_FRAME = 40

function Board({ level, onWin }) {
  const [guess, setGuess] = useState('')
  const [result, setResult] = useState(null)
  const [error, setError] = useState(null)
  const [busy, setBusy] = useState(false)
  const [attempts, setAttempts] = useState(0)
  const [running, setRunning] = useState(false)
  const alive = useRef(true)
  useEffect(() => () => { alive.current = false }, [])

  const manual = level.level <= 2
  const won = result?.correct
  const g = Number(guess)
  const validGuess = guess !== '' && Number.isInteger(g) && g >= 2 && g <= MAX_FACTOR

  async function send(factor) {
    setBusy(true)
    setError(null)
    try {
      const r = await checkAnswer(GAME, { level: level.level, factor })
      if (!alive.current) return
      setResult(r)
      if (r.correct) onWin(r.explanation)
    } catch (err) {
      if (alive.current) setError(err.message)
    } finally {
      if (alive.current) setBusy(false)
    }
  }

  function submit(e) {
    e.preventDefault()
    if (validGuess) send(g)
  }

  // Trial division in the browser: try 2, 3, 4, … a few at a time per frame.
  function letComputerTry() {
    setRunning(true)
    setResult(null)
    let d = 2
    let tried = 0
    const step = () => {
      if (!alive.current) return
      const limit = Math.floor(Math.sqrt(level.n))
      for (let i = 0; i < PER_FRAME && d <= limit; i++, d++) {
        tried++
        if (level.n % d === 0) {
          setAttempts(tried)
          setGuess(String(d))
          setRunning(false)
          send(d)
          return
        }
      }
      setAttempts(tried)
      if (d > limit) { setRunning(false); return }
      requestAnimationFrame(step)
    }
    requestAnimationFrame(step)
  }

  return (
    <>
      <div className="card">
        <h3><span className="num">1</span>You intercepted a message</h3>
        <p className="explain">
          You are <b>Eve</b>. Alice encrypted her PIN with Bob's <b className="public">public key</b>. The key's
          modulus <b>n</b> is two secret primes multiplied together. Find <b>either prime</b> and you can rebuild Bob's
          <b className="secret"> private key</b>.
        </p>
        <div className="actor eve" style={{ textAlign: 'left' }}>
          <div className="kv"><span className="k">modulus n</span><span className="v public">{level.n}</span></div>
          <div className="kv"><span className="k">public exponent e</span><span className="v public">{level.e}</span></div>
          <div className="kv"><span className="k">encrypted PIN</span><span className="v warn">{level.cipher}</span></div>
        </div>
      </div>

      <div className="card">
        <h3><span className="num">2</span>Factor n</h3>
        {manual ? (
          <p className="explain">
            Type a number that divides <b>n</b> exactly. The remainder <b>n mod guess</b> tells you how close you are:
            you want <b>0</b>.
          </p>
        ) : (
          <p className="explain">
            This <b>n</b> has eight digits. Guessing by hand would take ages, so <b>let the computer try</b>: it divides
            n by 2, 3, 4, … until one fits.
          </p>
        )}
        <form onSubmit={submit} className="row">
          <label className="field" style={{ maxWidth: 260 }}>
            Your factor
            <input type="number" min="2" max={MAX_FACTOR} step="1" inputMode="numeric" value={guess}
              disabled={won || running} onChange={e => { setGuess(e.target.value); setResult(null) }} />
          </label>
          <button className="btn primary" type="submit" disabled={!validGuess || busy || won || running}
            style={{ alignSelf: 'flex-end' }}>Check factor</button>
          {!manual && (
            <button className="btn" type="button" onClick={letComputerTry} disabled={running || busy || won}
              style={{ alignSelf: 'flex-end' }}>🤖 Let the computer try</button>
          )}
        </form>

        {manual && validGuess && !won && (
          <p className="mono" aria-live="polite" style={{ marginTop: 10 }}>
            {level.n} mod {g} = <b className={level.n % g === 0 && g < level.n ? 'ok' : 'bad'}>{level.n % g}</b>
          </p>
        )}
        {guess !== '' && !validGuess && !won && (
          <p className="bad" style={{ marginTop: 10 }}>Enter a whole number from 2 to 100,000,000.</p>
        )}
        {!manual && (attempts > 0 || running) && (
          <p className="mono" aria-live="polite" style={{ marginTop: 10 }}>
            Attempts: <b>{attempts.toLocaleString()}</b>{running ? ' …' : ''}
          </p>
        )}
        {result && !result.correct && <p className="bad" style={{ marginTop: 10 }}>✗ {result.explanation}</p>}
        {error && <div className="error">{error}</div>}
      </div>

      {won && (
        <div className="card">
          <h3><span className="num">3</span>From one factor to the PIN</h3>
          <div className="steps">
            <div className="step shown"><div className="n">1</div><div>
              <div>Split n into its two primes</div>
              <div className="mono muted">n = p × q = {result.p} × {result.q} = {level.n}</div>
            </div></div>
            <div className="step shown"><div className="n">2</div><div>
              <div>Compute φ(n), which needs both primes</div>
              <div className="mono muted">φ = (p − 1)(q − 1) = {result.p - 1} × {result.q - 1} = {result.phi}</div>
            </div></div>
            <div className="step shown"><div className="n">3</div><div>
              <div>Find the private key d, the inverse of e mod φ</div>
              <div className="mono muted">d = {level.e}⁻¹ mod {result.phi} = {result.d} (because e × d mod φ = 1)</div>
            </div></div>
            <div className="step shown"><div className="n">4</div><div>
              <div>Decrypt the PIN</div>
              <div className="mono muted">PIN = c^d mod n = {level.cipher}^{result.d} mod {level.n} = <b className="ok">{result.message}</b></div>
            </div></div>
          </div>
        </div>
      )}
    </>
  )
}

export default function BreakTheKey({ onLevelComplete }) {
  return (
    <GameShell
      game={GAME}
      hint="Start small: try 2, 3, 5, 7… A factor never needs to be bigger than √n."
      debrief={<>
        <h3 style={{ marginTop: 0 }}>Level 4: a real key</h3>
        <p>
          Your computer cracked an eight-digit <b>n</b> in a blink. A real RSA key has a <b>2048-bit n</b>: a number
          with about <b>617 digits</b>, whose prime factors are each around <b>2<sup>1024</sup></b> (about 10<sup>308</sup>).
          Trial division would need roughly that many attempts. Even at a trillion a second, it would take far longer
          than the age of the universe, and smarter factoring methods still fall hopelessly short.
        </p>
        <p style={{ marginBottom: 0 }}>
          <b>RSA is safe only because real keys are far too big to factor.</b> A large <b>quantum computer</b> running
          Shor's algorithm could factor them quickly, which is why <b>post-quantum</b> algorithms are being rolled out
          now.
        </p>
      </>}
      onLevelComplete={onLevelComplete}
    >
      {(level, win) => <Board key={level.level} level={level} onWin={win} />}
    </GameShell>
  )
}
