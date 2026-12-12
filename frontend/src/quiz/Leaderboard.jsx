import { useApi } from '../api.js'

// Top 20 players by their best full quiz. Only generated nicknames are shown.
export default function Leaderboard({ onNavigate }) {
  const { data, error } = useApi('/leaderboard', undefined, 0)
  const leaders = data?.leaders || []

  return (
    <div className="card">
      <h3><span className="num">🏆</span>Top players</h3>
      <p className="explain">
        Ranked by each player's <b>best full quiz</b>, then the <b>fastest</b> time. Topic practice isn't ranked.
      </p>
      {error && <div className="error" role="alert">{error}</div>}
      {!data && !error && <p className="muted">Loading…</p>}
      {data && leaders.length === 0 && (
        <p className="muted">No scores yet. Finish a full quiz to be the first.</p>
      )}
      {leaders.length > 0 && (
        <table className="users leaderboard">
          <thead>
            <tr><th scope="col">Rank</th><th scope="col">Player</th><th scope="col">Score</th><th scope="col">Time</th></tr>
          </thead>
          <tbody>
            {leaders.map(l => (
              <tr key={l.rank} className={l.isMe ? 'me' : ''} aria-current={l.isMe ? 'true' : undefined}>
                <td>{l.rank}</td>
                <td>{l.nickname}{l.isMe && <b> (you)</b>}</td>
                <td>{l.score} / 10</td>
                <td>{l.seconds}s</td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
      {onNavigate && (
        <div className="row" style={{ marginTop: 14 }}>
          <button className="btn primary" onClick={() => onNavigate('quiz')}>Take the quiz →</button>
        </div>
      )}
    </div>
  )
}
