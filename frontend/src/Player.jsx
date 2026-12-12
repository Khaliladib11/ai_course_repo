import { useEffect, useState } from 'react'
import { api } from './api.js'

// Bottom of the sidebar: create an anonymous player only when asked, or delete it.
export default function Player() {
  const [player, setPlayer] = useState(undefined) // undefined while loading, null if none
  const [confirming, setConfirming] = useState(false)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState(null)

  useEffect(() => {
    api('/me').then(d => setPlayer(d.player)).catch(() => setPlayer(null))
  }, [])

  function run(path, method) {
    setBusy(true)
    setError(null)
    api(path, undefined, method)
      .then(d => { setPlayer(d.player); setConfirming(false) })
      .catch(e => setError(e.message))
      .finally(() => setBusy(false))
  }

  if (player === undefined) return null

  return (
    <div className="nav-group" style={{ borderTop: '1px solid var(--border)', paddingTop: 14, margin: '18px 10px 0' }}>
      <div className="nav-group-title" style={{ padding: '0 0 6px' }}>Your progress</div>
      {player ? (
        <>
          <p className="muted" style={{ fontSize: 13, margin: '0 0 8px' }}>
            Saving as <b style={{ color: 'var(--text)' }}>{player.nickname}</b>
          </p>
          {confirming ? (
            <>
              <p className="muted" style={{ fontSize: 13, margin: '0 0 8px' }}>
                This <b>permanently deletes</b> your nickname and everything saved with it.
              </p>
              <div className="row" style={{ gap: 8 }}>
                <button className="btn danger" disabled={busy} onClick={() => run('/me', 'DELETE')}>Yes, delete</button>
                <button className="btn" disabled={busy} onClick={() => setConfirming(false)}>Cancel</button>
              </div>
            </>
          ) : (
            <button className="btn danger" onClick={() => setConfirming(true)}>Delete my data</button>
          )}
        </>
      ) : (
        <>
          <p className="muted" style={{ fontSize: 13, margin: '0 0 8px' }}>
            Everything works without saving. If you save, you get a <b>random nickname</b> and a cookie
            that remembers it. No name, email or password is stored.
          </p>
          <button className="btn primary" disabled={busy} onClick={() => run('/me', 'POST')}>Save my progress</button>
        </>
      )}
      {error && <div className="error">{error}</div>}
    </div>
  )
}
