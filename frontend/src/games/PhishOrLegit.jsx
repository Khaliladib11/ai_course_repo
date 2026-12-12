import { useState } from 'react'
import GameShell, { checkAnswer } from './GameShell.jsx'

const GAME = 'phish'

// Links are never real <a href> elements: nothing on this page navigates.
// The address shows on hover and focus, and a click or tap pins it open.
function FakeLink({ link, clue }) {
  const [pinned, setPinned] = useState(false)
  const [hover, setHover] = useState(false)
  const open = pinned || hover
  return (
    <span className="fake-link-wrap">
      <button type="button" className={`fake-link${clue ? ' clue-mark' : ''}`} aria-expanded={open}
        onClick={() => setPinned(p => !p)} onMouseEnter={() => setHover(true)} onMouseLeave={() => setHover(false)}
        onFocus={() => setHover(true)} onBlur={() => setHover(false)}>
        {link.text}
      </button>
      {clue && <ClueNum n={clue} />}
      {open && <span className="url-tip mono" role="status">Goes to: {link.url}</span>}
    </span>
  )
}

function ClueNum({ n }) {
  return <span className="clue-num" aria-label={`clue ${n}`}>{n}</span>
}

// Wraps every clue quote in the body with <mark>. Plain text only, never HTML.
function Body({ text, quotes }) {
  const parts = [{ text }]
  quotes.forEach(({ quote, n }) => {
    for (let i = 0; i < parts.length; i++) {
      const p = parts[i]
      const at = p.n ? -1 : p.text.indexOf(quote)
      if (at < 0) continue
      parts.splice(i, 1, { text: p.text.slice(0, at) }, { text: quote, n }, { text: p.text.slice(at + quote.length) })
      break
    }
  })
  return (
    <div className="mail-body">
      {parts.map((p, i) => p.n
        ? <mark key={i} className="clue-mark">{p.text}<ClueNum n={p.n} /></mark>
        : <span key={i}>{p.text}</span>)}
    </div>
  )
}

function Message({ item, clues }) {
  // field -> first clue number, for markers next to each part of the message
  const num = {}
  const quotes = []
  ;(clues || []).forEach((c, i) => {
    if (c.quote) quotes.push({ quote: c.quote, n: i + 1 })
    else if (!num[c.field]) num[c.field] = i + 1
  })
  const mark = f => (num[f] ? ' clue-mark' : '')
  const link = item.link && <FakeLink link={item.link} clue={num.link} />

  if (item.kind === 'login') {
    return (
      <div className="mock">
        <div className={`mock-bar mono${mark('link')}`}>
          <span aria-hidden="true">🔒</span> <span className="sr-only">Address bar:</span>{item.link.url}
          {num.link && <ClueNum n={num.link} />}
        </div>
        <div className="mock-page">
          <h3>{item.subject}</h3>
          <Body text={item.body} quotes={quotes} />
          <div className="fake-field">Email or customer number</div>
          <div className="fake-field">Password</div>
          <div className="fake-btn" aria-hidden="true">Sign in</div>
          <p className="muted" style={{ fontSize: 12, margin: '8px 0 0' }}>A picture of a page: there is nothing to type into.</p>
        </div>
      </div>
    )
  }

  if (item.kind === 'sms') {
    return (
      <div className="mock">
        <div className={`mock-head${mark('from')}`}>
          <span className="muted">Text from </span><b className="mono">{item.from}</b>
          {num.from && <ClueNum n={num.from} />}
        </div>
        <div className="mock-page">
          <div className="sms-bubble">
            <Body text={item.body} quotes={quotes} />
            {link && <div style={{ marginTop: 6 }}>{link}</div>}
          </div>
        </div>
      </div>
    )
  }

  return (
    <div className="mock">
      <div className="mock-head">
        <div className={mark('from')}>
          <span className="muted">From: </span>{item.from}{num.from && <ClueNum n={num.from} />}
        </div>
        <div className={mark('subject')}>
          <span className="muted">Subject: </span><b>{item.subject}</b>{num.subject && <ClueNum n={num.subject} />}
        </div>
      </div>
      <div className="mock-page">
        <Body text={item.body} quotes={quotes} />
        {link && <div style={{ marginTop: 12 }}>{link}</div>}
      </div>
    </div>
  )
}

function Board({ item, saved, onAnswer, onWin }) {
  const [error, setError] = useState(null)
  const [busy, setBusy] = useState(false)
  const result = saved?.result
  const ctxClue = (result?.clues || []).findIndex(c => c.field === 'context') + 1

  async function answer(isPhish) {
    setBusy(true)
    setError(null)
    try {
      const r = await checkAnswer(GAME, { itemId: item.id, isPhish })
      onAnswer(item, isPhish, r)
      onWin(r.explanation)
    } catch (err) {
      setError(err.message)
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className="card">
      <h3><span className="num">{item.level}</span>Phishing or legitimate?</h3>
      <p className="explain">
        <b>The situation:</b> <span className={ctxClue ? 'clue-mark' : ''}>{item.context}</span>
        {ctxClue > 0 && <ClueNum n={ctxClue} />}
      </p>
      <Message item={item} clues={result?.clues} />
      {!result && (
        <div className="row" style={{ marginTop: 14 }}>
          <button className="btn danger" disabled={busy} onClick={() => answer(true)}>🎣 Phishing</button>
          <button className="btn" disabled={busy} onClick={() => answer(false)}>✓ Legitimate</button>
          <span className="muted" style={{ fontSize: 13 }}>Check the <b>sender</b>, the <b>link</b> and the <b>request</b>.</span>
        </div>
      )}
      {error && <div className="error">{error}</div>}
      {result && (
        <div style={{ marginTop: 14 }}>
          <p>
            <span className={`pill ${result.correct ? 'ok' : 'bad'}`}>{result.correct ? '✓ Correct' : '✗ Missed'}</span>{' '}
            You said <b>{saved.choice ? 'phishing' : 'legitimate'}</b>. It is <b>{result.isPhish ? 'phishing' : 'legitimate'}</b>.
          </p>
          <ol className="clue-list">
            {result.clues.map((c, i) => (
              <li key={i}><b>{c.field === 'context' ? 'situation' : c.field}:</b> {c.why}</li>
            ))}
          </ol>
        </div>
      )}
    </div>
  )
}

function label(item) {
  return item.subject || `Text from ${item.from}`
}

function Score({ answers, onRestart }) {
  const list = Object.values(answers)
  const missed = list.filter(a => !a.result.correct)
  const missedPhish = missed.filter(a => a.result.isPhish).length
  const falseAlarms = missed.length - missedPhish
  return (
    <>
      <p><b>Score: {list.length - missed.length} / {list.length}</b></p>
      <p>Missed phishing: <b>{missedPhish}</b> · False alarms: <b>{falseAlarms}</b></p>
      {missed.length > 0 && (
        <ul>
          {missed.map(a => (
            <li key={a.item.id}>{label(a.item)}: {a.result.isPhish ? 'phishing you trusted' : 'legitimate, but you flagged it'}</li>
          ))}
        </ul>
      )}
      <p>
        <b>Remember:</b> typos are not the test. Check <b>who sent it</b>, <b>where the link really goes</b> (the domain
        just before the first single slash) and <b>what it asks you to do</b>. Never send a code or pay a new account
        because a message says so.
      </p>
      <button className="btn primary" onClick={onRestart}>New round →</button>
    </>
  )
}

export default function PhishOrLegit({ onLevelComplete }) {
  const [round, setRound] = useState(0)
  const [answers, setAnswers] = useState({}) // item id -> { item, choice, result }

  function record(item, choice, result) {
    setAnswers(a => ({ ...a, [item.id]: { item, choice, result } }))
  }

  function restart() {
    setAnswers({})
    setRound(r => r + 1)
  }

  return (
    <GameShell
      key={round}
      game={GAME}
      hint="Read the address up to the first single slash: the real domain is the end of that part. Does it belong to whoever the message claims to be?"
      debrief={<Score answers={answers} onRestart={restart} />}
      onLevelComplete={onLevelComplete}
    >
      {(item, win) => <Board key={item.id} item={item} saved={answers[item.id]} onAnswer={record} onWin={win} />}
    </GameShell>
  )
}
