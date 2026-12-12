import { useState } from 'react'
import { useApi } from '../api.js'
import { QueryLegend, QuerySegments } from '../QuerySegments.jsx'
import GameShell, { checkAnswer } from './GameShell.jsx'

const GAME = 'sqli'

function useCheck(onWin) {
  const [result, setResult] = useState(null)
  const [error, setError] = useState(null)
  const [busy, setBusy] = useState(false)

  async function send(body) {
    setBusy(true)
    setError(null)
    try {
      const r = await checkAnswer(GAME, body)
      setResult(r)
      if (r.correct) onWin(r.explanation)
    } catch (err) {
      setError(err.message)
    } finally {
      setBusy(false)
    }
  }
  return { result, error, busy, send, clear: () => setResult(null) }
}

function LoginBoard({ level, onWin }) {
  const [u, setU] = useState('')
  const [p, setP] = useState('')
  const { result, error, busy, send, clear } = useCheck(onWin)
  // Live preview of the query text only. The simulator never runs it.
  const preview = useApi('/sqli', { username: u, password: p, mode: 'vulnerable' }, 150)

  function edit(setter) {
    return e => { setter(e.target.value); clear() }
  }

  function submit(e) {
    e.preventDefault()
    send({ level: level.level, username: u, password: p })
  }

  return (
    <>
      <div className="card">
        <h3><span className="num">1</span>Your mission</h3>
        <p className="explain"><b>{level.goal}</b></p>
        <p className="explain">
          This login form <b>glues your input into the SQL text</b>. Type into the fields and watch the query change
          below, then press <b>Log in</b>.
        </p>
        <form onSubmit={submit}>
          <div className="grid-2">
            <label className="field">Username
              <input type="text" value={u} maxLength={200} autoComplete="off" spellCheck={false} onChange={edit(setU)} />
            </label>
            <label className="field">Password
              <input type="text" value={p} maxLength={200} autoComplete="off" spellCheck={false} onChange={edit(setP)} />
            </label>
          </div>
          <div className="row" style={{ marginTop: 12 }}>
            <button className="btn primary" type="submit" disabled={busy}>Log in</button>
          </div>
        </form>
        {error && <div className="error">{error}</div>}
      </div>

      <div className="card">
        <h3><span className="num">2</span>The query the server builds</h3>
        {preview.data
          ? <QuerySegments segments={preview.data.segments} />
          : <div className="query muted">Building the query…</div>}
        <QueryLegend />
        {preview.error && <div className="error">{preview.error}</div>}
      </div>

      {result && !result.correct && (
        <div className="card" aria-live="polite">
          <h3><span className="num">3</span>Result</h3>
          {result.blocked
            ? <p style={{ marginTop: 0 }}><span className="pill bad">Blocked by the filter</span></p>
            : <p style={{ marginTop: 0 }}>
                {result.users.length
                  ? <>Rows returned: <b className="mono">{result.users.join(', ')}</b></>
                  : <span className="muted">No rows returned.</span>}
              </p>}
          <p className="explain bad" style={{ marginBottom: 0 }}>✗ {result.explanation}</p>
        </div>
      )}
    </>
  )
}

function ChoiceBoard({ level, onWin }) {
  const [picked, setPicked] = useState(null)
  const { result, error, busy, send } = useCheck(onWin)

  function pick(id) {
    setPicked(id)
    send({ level: level.level, choice: id })
  }

  return (
    <div className="card">
      <h3><span className="num">1</span>Your mission</h3>
      <p className="explain">
        Now switch sides: you're the developer. <b>{level.goal}</b>
      </p>
      <div className="chips" role="group" aria-label="Possible fixes">
        {level.choices.map(c => (
          <button key={c.id} className={`btn ${picked === c.id && result && !result.correct ? 'danger' : ''}`}
            aria-pressed={picked === c.id} disabled={busy} onClick={() => pick(c.id)}>
            {c.label}
          </button>
        ))}
      </div>
      {result && !result.correct && (
        <p className="explain bad" aria-live="polite" style={{ marginTop: 12, marginBottom: 0 }}>✗ {result.explanation}</p>
      )}
      {error && <div className="error">{error}</div>}
    </div>
  )
}

export default function SqlEscape({ onLevelComplete }) {
  return (
    <GameShell
      game={GAME}
      hint={<>A single quote <span className="mono">'</span> ends a SQL string, so what you type after it is read as
        SQL code. <span className="mono">--</span> turns the rest of the line into a comment.</>}
      debrief={<>
        <b>Why it worked:</b> the app <b>built SQL by gluing text together</b>, so your data became code. Filters,
        hidden errors and length limits only make the attack harder to spot. A <b>parameterized query</b> keeps input
        as data, whatever it contains.
      </>}
      onLevelComplete={onLevelComplete}
    >
      {(level, win) => level.kind === 'choice'
        ? <ChoiceBoard key={level.level} level={level} onWin={win} />
        : <LoginBoard key={level.level} level={level} onWin={win} />}
    </GameShell>
  )
}
