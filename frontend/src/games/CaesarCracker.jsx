import { useState } from 'react'
import GameShell, { checkAnswer } from './GameShell.jsx'

const GAME = 'caesar'
const ALPHABET = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ'.split('')
// Typical letter frequencies in English text, in percent.
const ENGLISH = [8.2, 1.5, 2.8, 4.3, 12.7, 2.2, 2.0, 6.1, 7.0, 0.15, 0.77, 4.0, 2.4, 6.7, 7.5, 1.9, 0.1, 6.0, 6.3, 9.1, 2.8, 1.0, 2.4, 0.15, 2.0, 0.07]

function decrypt(text, shift) {
  return text.replace(/[A-Z]/g, c => String.fromCharCode((c.charCodeAt(0) - 65 - shift + 26) % 26 + 65))
}

function Bars({ values, label, color }) {
  const max = Math.max(1, ...values)
  return (
    <div>
      <div className="muted" style={{ fontSize: 13, marginBottom: 4 }}>{label}</div>
      <div className="bars" role="img" aria-label={`${label}: ${values.map((v, i) => `${ALPHABET[i]} ${v}`).join(', ')}`}>
        {values.map((v, i) => (
          <div key={i} className="b" style={{ height: `${(v / max) * 100}%`, background: color }} title={`${ALPHABET[i]}: ${v}`} />
        ))}
      </div>
      <div className="bars-labels">{ALPHABET.map(k => <span key={k}>{k}</span>)}</div>
    </div>
  )
}

function Board({ level, onWin }) {
  const [shift, setShift] = useState(0)
  const [committed, setCommitted] = useState(null) // last shift sent to the server
  const [result, setResult] = useState(null)
  const [error, setError] = useState(null)
  const [busy, setBusy] = useState(false)

  const counts = ALPHABET.map(ch => level.ciphertext.split(ch).length - 1)
  const showPreview = level.preview || committed === shift

  async function submit(e) {
    e.preventDefault()
    setBusy(true)
    setError(null)
    try {
      const r = await checkAnswer(GAME, { level: level.level, shift })
      setCommitted(shift)
      setResult(r)
      if (r.correct) onWin(r.explanation)
    } catch (err) {
      setError(err.message)
    } finally {
      setBusy(false)
    }
  }

  return (
    <>
      <div className="card">
        <h3><span className="num">1</span>Crack the message</h3>
        <p className="explain">
          Every letter was shifted forward by the same secret amount. Move the slider to shift them back until the
          text reads as English, then submit your <b>shift</b>.
          {!level.preview && <> On this level the live preview is <b>hidden</b>: use the chart to pick a shift first.</>}
        </p>
        <div className="query">{level.ciphertext}</div>
        <form onSubmit={submit} style={{ marginTop: 12 }}>
          <label style={{ display: 'block' }}>
            Shift back by: <b className="mono">{shift}</b>
            <input type="range" min="0" max="25" value={shift}
              onChange={e => setShift(Number(e.target.value))} aria-valuetext={`shift ${shift}`} />
          </label>
          <div className="query" style={{ marginTop: 8 }}>
            {showPreview ? decrypt(level.ciphertext, shift) : <span className="muted">Preview hidden. Submit a guess to see it.</span>}
          </div>
          <div className="row" style={{ marginTop: 12 }}>
            <button className="btn primary" type="submit" disabled={busy || result?.correct}>Submit shift {shift}</button>
            {result && !result.correct && committed === shift && <span className="bad">✗ {result.explanation}</span>}
          </div>
        </form>
        {error && <div className="error">{error}</div>}
      </div>

      <div className="card">
        <h3><span className="num">2</span>Letter frequencies</h3>
        <p className="explain">
          A Caesar shift moves letters but keeps their <b>pattern</b>. Compare the tallest bar here with the tallest bar
          in typical English.
        </p>
        <div className="grid-2">
          <Bars values={counts} label="This ciphertext (count)" />
          <Bars values={ENGLISH} label="Typical English (%)" color="var(--ok)" />
        </div>
      </div>
    </>
  )
}

export default function CaesarCracker({ onLevelComplete }) {
  return (
    <GameShell
      game={GAME}
      hint="E is the most common letter in English. Which letter is most common here?"
      debrief={<>
        <b>Why it fell:</b> there are only <b>25 keys</b> to try, and <b>letter patterns survive</b> the shift.
        Modern ciphers like AES hide both: the key space is astronomically large, and the output looks random.
      </>}
      onLevelComplete={onLevelComplete}
    >
      {(level, win) => <Board key={level.level} level={level} onWin={win} />}
    </GameShell>
  )
}
