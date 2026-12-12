import { useEffect, useRef, useState } from 'react'
import { api, useApi } from '../api.js'

const FULL = 10

// Score a finished quiz: a plain object, easy to store later.
function summarize(results) {
  const byConcept = {}
  for (const r of results) {
    const c = byConcept[r.concept] || (byConcept[r.concept] = { concept: r.concept, correct: 0, total: 0 })
    c.total += 1
    if (r.correct) c.correct += 1
  }
  return {
    correct: results.filter(r => r.correct).length,
    total: results.length,
    byConcept: Object.values(byConcept),
    missed: results.filter(r => !r.correct),
  }
}

export default function Quiz({ onNavigate, concepts = [] }) {
  const titles = Object.fromEntries(concepts.map(c => [c.id, c.title]))
  const title = id => titles[id] || id

  const topics = useApi('/quiz/topics', undefined, 0)
  const [picked, setPicked] = useState([])
  const [phase, setPhase] = useState('start') // start | question | result
  const [lastTopics, setLastTopics] = useState([])
  const [questions, setQuestions] = useState([])
  const [index, setIndex] = useState(0)
  const [results, setResults] = useState([])
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState(null)
  // Ranked attempt (only for the full quiz with a player): { id, previousBest, score }
  const [attempt, setAttempt] = useState(null)
  const [hasPlayer, setHasPlayer] = useState(null)

  useEffect(() => { api('/me').then(d => setHasPlayer(!!d.player)).catch(() => setHasPlayer(false)) }, [])

  const headingRef = useRef(null)
  const nextRef = useRef(null)
  const q = questions[index]
  const checked = results[index]

  // Move keyboard focus: to the question when it appears, to "Next" after answering.
  useEffect(() => { if (phase !== 'start') headingRef.current?.focus() }, [phase, index])
  useEffect(() => { if (checked) nextRef.current?.focus() }, [checked])

  const start = async chosen => {
    setBusy(true)
    setError(null)
    try {
      const query = chosen.length ? `&concepts=${chosen.map(encodeURIComponent).join(',')}` : ''
      // The full quiz is ranked when there's a player; topic practice never is.
      const me = chosen.length ? false : !!(await api('/me')).player
      setHasPlayer(h => (chosen.length ? h : me))
      const d = me ? await api('/quiz/attempts', {}) : await api(`/quiz?count=${FULL}${query}`)
      setAttempt(me ? { id: d.attemptId, previousBest: d.previousBest, score: null } : null)
      setQuestions(d.questions)
      setResults([])
      setIndex(0)
      setLastTopics(chosen)
      setPhase('question')
    } catch (e) {
      setError(e.message)
    } finally {
      setBusy(false)
    }
  }

  const answer = async choice => {
    if (checked || busy) return
    setBusy(true)
    setError(null)
    try {
      const body = { questionId: q.id, choice }
      const r = attempt ? await api(`/quiz/attempts/${attempt.id}/answers`, body) : await api('/quiz/check', body)
      if (r.finished) setAttempt(a => ({ ...a, score: r.score }))
      setResults(rs => { const next = [...rs]; next[index] = { ...r, question: q.question, options: q.options }; return next })
    } catch (e) {
      setError(e.message)
    } finally {
      setBusy(false)
    }
  }

  const next = () => {
    if (index + 1 < questions.length) setIndex(index + 1)
    else setPhase('result')
  }

  const toggle = id => setPicked(p => (p.includes(id) ? p.filter(x => x !== id) : [...p, id]))

  if (phase === 'start') {
    const list = topics.data?.topics || []
    return (
      <>
        <div className="card">
          <h3><span className="num">1</span>Ready to test yourself?</h3>
          <p className="explain">
            Answer <b>{FULL} questions</b>, one at a time. After each one you see <b>why</b> it's right or wrong, and at
            the end you get a score per topic and a list of <b>what to revisit</b>.
          </p>
          <button className="btn primary" onClick={() => start([])} disabled={busy}>Start the full quiz</button>
          {hasPlayer === false && (
            <p className="muted" style={{ fontSize: 13, margin: '10px 0 0' }}>
              <b>Save your progress</b> to join the leaderboard.
            </p>
          )}
        </div>
        <div className="card">
          <h3><span className="num">2</span>Or pick your topics</h3>
          <p className="explain">Choose one or more topics to practice only those.</p>
          <div className="chips" role="group" aria-label="Quiz topics">
            {list.map(t => (
              <button key={t.id} className={`btn quiz-chip ${picked.includes(t.id) ? 'on' : ''}`}
                aria-pressed={picked.includes(t.id)} onClick={() => toggle(t.id)}>
                {picked.includes(t.id) ? '✓ ' : ''}{title(t.id)}
              </button>
            ))}
          </div>
          <div className="row" style={{ marginTop: 14 }}>
            <button className="btn primary" onClick={() => start(picked)} disabled={busy || !picked.length}>
              Start with {picked.length} topic{picked.length === 1 ? '' : 's'}
            </button>
          </div>
          {topics.error && <div className="error">{topics.error}</div>}
        </div>
        {error && <div className="error" role="alert">{error}</div>}
      </>
    )
  }

  if (phase === 'result') {
    const s = summarize(results)
    const weak = [...new Set(s.missed.map(r => r.concept))]
    return (
      <>
        <div className="card">
          <h3 ref={headingRef} tabIndex={-1}><span className="num">✓</span>Your result</h3>
          <div style={{ fontSize: 28, fontWeight: 700 }}>{s.correct} / {s.total}</div>
          <p className="explain">
            {s.correct === s.total ? 'A perfect score. Nice work!' : <>Look at the topics below with the <b>lowest</b> bars first.</>}
          </p>
          {attempt && (
            <p className="explain">
              {attempt.previousBest
                ? <>Your previous best: <b>{attempt.previousBest.score} / {FULL}</b> in {attempt.previousBest.seconds}s.</>
                : <>This is your <b>first ranked</b> score.</>}
              {onNavigate && <> <button className="btn" onClick={() => onNavigate('leaderboard')}>See the leaderboard →</button></>}
            </p>
          )}
          {s.byConcept.map(c => (
            <div key={c.concept} className="quiz-topic">
              <div className="kv"><span>{title(c.concept)}</span><span className="v">{c.correct} / {c.total}</span></div>
              <div className="meter" aria-hidden="true">
                <div style={{ width: `${(100 * c.correct) / c.total}%`, background: c.correct === c.total ? 'var(--ok)' : c.correct ? 'var(--warn)' : 'var(--danger)' }} />
              </div>
            </div>
          ))}
          <div className="row" style={{ marginTop: 16 }}>
            {weak.length > 0 && (
              <button className="btn primary" onClick={() => start(weak)} disabled={busy}>Practice weak topics</button>
            )}
            <button className="btn" onClick={() => start(lastTopics)} disabled={busy}>Try again</button>
            <button className="btn" onClick={() => setPhase('start')}>Choose topics</button>
          </div>
          {error && <div className="error" role="alert">{error}</div>}
        </div>
        {s.missed.length > 0 && (
          <div className="card">
            <h3><span className="num">!</span>Questions you missed</h3>
            {s.missed.map(r => (
              <div key={r.questionId} className="quiz-missed">
                <div><b>{r.question}</b></div>
                <div className="bad">✗ You answered: {r.options[r.choice]}</div>
                <div className="ok">✓ Correct: {r.options[r.answer]}</div>
                <p className="explain" style={{ margin: '4px 0' }}>{r.explanation}</p>
                {onNavigate && (
                  <button className="btn" onClick={() => onNavigate(r.concept)}>Revisit {title(r.concept)} →</button>
                )}
              </div>
            ))}
          </div>
        )}
      </>
    )
  }

  return (
    <div className="card">
      <div className="kv">
        <span className="k">Question {index + 1} of {questions.length}</span>
        <span className="v">{title(q.concept)}</span>
      </div>
      <div className="meter" style={{ margin: '6px 0 16px' }} role="progressbar" aria-label="Quiz progress"
        aria-valuemin={0} aria-valuemax={questions.length} aria-valuenow={index + (checked ? 1 : 0)}>
        <div style={{ width: `${(100 * (index + (checked ? 1 : 0))) / questions.length}%`, background: 'var(--accent)' }} />
      </div>
      <h3 ref={headingRef} tabIndex={-1} className="quiz-question">{q.question}</h3>
      {q.code && <pre className="json quiz-code">{q.code}</pre>}
      <div className="quiz-options" role="group" aria-label="Answer options">
        {q.options.map((opt, i) => {
          const isAnswer = checked && i === checked.answer
          const isWrongPick = checked && i === checked.choice && !checked.correct
          return (
            <button key={i} className={`quiz-option ${isAnswer ? 'right' : ''} ${isWrongPick ? 'wrong' : ''}`}
              onClick={() => answer(i)} disabled={!!checked || busy}>
              <span className="quiz-letter" aria-hidden="true">{'ABCD'[i]}</span>
              <span style={{ flex: 1 }}>{opt}</span>
              {isAnswer && <span className="quiz-mark">✓ {checked.choice === i ? 'Your answer, correct' : 'Correct answer'}</span>}
              {isWrongPick && <span className="quiz-mark">✗ Your answer</span>}
            </button>
          )
        })}
      </div>
      {checked && (
        <div role="status" style={{ marginTop: 14 }}>
          <p className="explain">
            <b className={checked.correct ? 'ok' : 'bad'}>{checked.correct ? '✓ Correct.' : '✗ Not quite.'}</b> {checked.explanation}
          </p>
          <button ref={nextRef} className="btn primary" onClick={next}>
            {index + 1 < questions.length ? 'Next question →' : 'See your result'}
          </button>
        </div>
      )}
      {error && <div className="error" role="alert">{error}</div>}
    </div>
  )
}
