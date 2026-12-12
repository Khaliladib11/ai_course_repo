import { useEffect, useRef, useState } from 'react'
import { api, useApi } from '../api.js'

// Shared frame for every game.
//
// How to add a game:
// 1. Add its endpoints in backend/games.py (see the comment at the top there).
// 2. Write a component in this folder that renders:
//      <GameShell game="<id>" hint="…" debrief={…} onLevelComplete={props.onLevelComplete}>
//        {(level, win) => <YourBoard key={level.level} level={level} onWin={win} />}
//      </GameShell>
//    `level` is one item of the GET response's `levels`. Send answers with
//    checkAnswer(game, { level: level.level, ... }) and call win(explanation)
//    when the server says `correct`.
// 3. Register it in CONCEPTS in App.jsx with group 'Games'.
//
// The shell fetches the levels and owns the level buttons, the timer, the hint
// and the "Level complete" panel. Progress lives in React state; it reports each
// win through onLevelComplete(level, seconds) so it can be saved later.

export function checkAnswer(game, body) {
  return api(`/games/${game}/check`, body)
}

function clock(sec) {
  return `${Math.floor(sec / 60)}:${String(sec % 60).padStart(2, '0')}`
}

export default function GameShell({ game, hint, debrief, onLevelComplete = () => {}, children }) {
  const { data, error } = useApi(`/games/${game}`, undefined, 0)
  const [index, setIndex] = useState(0)
  const [done, setDone] = useState({}) // level number -> seconds taken
  const [won, setWon] = useState(null) // { seconds, explanation } for the current level
  const [showHint, setShowHint] = useState(false)
  const [seconds, setSeconds] = useState(0)
  const secondsRef = useRef(0)
  const panelRef = useRef(null)
  secondsRef.current = seconds

  const levels = data?.levels || []
  const level = levels[index]

  useEffect(() => {
    if (won) return
    const t = setInterval(() => setSeconds(s => s + 1), 1000)
    return () => clearInterval(t)
  }, [index, won])

  // Move focus to the panel so keyboard users land on "Next level".
  useEffect(() => { if (won) (panelRef.current?.querySelector('button') || panelRef.current)?.focus() }, [won])

  function go(i) {
    setIndex(i)
    setWon(null)
    setShowHint(false)
    setSeconds(0)
  }

  function win(explanation) {
    if (won) return // a second submit after winning must not count twice
    const taken = secondsRef.current
    setWon({ seconds: taken, explanation })
    setDone(d => ({ ...d, [level.level]: taken }))
    onLevelComplete(level.level, taken)
  }

  if (error) return <div className="error">{error}</div>
  if (!level) return <div className="card muted">Loading levels…</div>

  const allDone = levels.every(l => done[l.level] !== undefined)
  const next = levels.findIndex((l, i) => i > index && done[l.level] === undefined)
  const nextIndex = next >= 0 ? next : levels.findIndex(l => done[l.level] === undefined)

  return (
    <>
      <div className="card">
        <div className="row" style={{ justifyContent: 'space-between' }}>
          <div className="toggle" role="group" aria-label="Levels">
            {levels.map((l, i) => (
              <button key={l.level} className={i === index ? 'on' : ''} aria-pressed={i === index} onClick={() => i !== index && go(i)}>
                Level {l.level}{done[l.level] !== undefined ? ' ✓' : ''}
              </button>
            ))}
          </div>
          <div className="row">
            <span className="mono" aria-label={`Time ${clock(won ? won.seconds : seconds)}`}>⏱ {clock(won ? won.seconds : seconds)}</span>
            <button className="btn" aria-expanded={showHint} onClick={() => setShowHint(h => !h)}>
              {showHint ? 'Hide hint' : 'Hint'}
            </button>
          </div>
        </div>
        {showHint && <p className="explain" style={{ margin: '12px 0 0' }}>💡 {hint}</p>}
      </div>

      {children(level, win)}

      {won && (
        <div className="card" role="status" ref={panelRef} tabIndex={-1}>
          <h3><span className="pill ok">Level complete</span> in {clock(won.seconds)}</h3>
          <p className="explain">{won.explanation}</p>
          {!allDone && <button className="btn primary" onClick={() => go(nextIndex)}>Next level →</button>}
          {allDone && debrief && <div className="explain" style={{ marginBottom: 0 }}>{debrief}</div>}
        </div>
      )}
    </>
  )
}
