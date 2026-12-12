import { useState } from 'react'
import Hashing from './concepts/Hashing.jsx'
import Symmetric from './concepts/Symmetric.jsx'
import Rsa from './concepts/Rsa.jsx'
import DiffieHellman from './concepts/DiffieHellman.jsx'
import Passwords from './concepts/Passwords.jsx'
import Kdf from './concepts/Kdf.jsx'
import Totp from './concepts/Totp.jsx'
import SqlInjection from './concepts/SqlInjection.jsx'
import Xss from './concepts/Xss.jsx'
import Csrf from './concepts/Csrf.jsx'
import Jwt from './concepts/Jwt.jsx'
import Tls from './concepts/Tls.jsx'
import CaesarCracker from './games/CaesarCracker.jsx'
import BreakTheKey from './games/BreakTheKey.jsx'
import Player from './Player.jsx'
import Quiz from './quiz/Quiz.jsx'
import PhishOrLegit from './games/PhishOrLegit.jsx'
import SqlEscape from './games/SqlEscape.jsx'
import Leaderboard from './quiz/Leaderboard.jsx'

const CONCEPTS = [
  { id: 'hash', group: 'Cryptography', icon: '#', title: 'Hashing', tagline: 'One-way fingerprints & the avalanche effect', C: Hashing },
  { id: 'sym', group: 'Cryptography', icon: '⇄', title: 'Symmetric Encryption', tagline: 'One shared key locks and unlocks', C: Symmetric },
  { id: 'rsa', group: 'Cryptography', icon: '🔑', title: 'RSA (Public Key)', tagline: 'A lock anyone can close, only you can open', C: Rsa },
  { id: 'dh', group: 'Cryptography', icon: '🎨', title: 'Diffie-Hellman', tagline: 'Agreeing on a secret in public', C: DiffieHellman },
  { id: 'tls', group: 'Cryptography', icon: '🔒', title: 'TLS Handshake', tagline: 'What happens when you see the padlock', C: Tls },
  { id: 'pw', group: 'Authentication', icon: '⏱', title: 'Password Strength', tagline: 'Entropy and time-to-crack', C: Passwords },
  { id: 'kdf', group: 'Authentication', icon: '🐢', title: 'Key Stretching', tagline: 'Slow hashes on purpose', C: Kdf },
  { id: 'totp', group: 'Authentication', icon: '🔢', title: 'Two-Factor Codes', tagline: 'A shared secret plus the time', C: Totp },
  { id: 'jwt', group: 'Authentication', icon: '🎫', title: 'JSON Web Tokens', tagline: 'Signed, not encrypted', C: Jwt },
  { id: 'sqli', group: 'Web Attacks', icon: '💉', title: 'SQL Injection', tagline: 'When data becomes code', C: SqlInjection },
  { id: 'xss', group: 'Web Attacks', icon: '</>', title: 'Cross-Site Scripting', tagline: 'Injecting scripts into other people’s pages', C: Xss },
  { id: 'csrf', group: 'Web Attacks', icon: '🎣', title: 'Cross-Site Request Forgery', tagline: 'Another site sends requests as you', C: Csrf },
  { id: 'caesar-game', group: 'Games', icon: '🕵', title: 'Caesar Cracker', tagline: 'Break a cipher with letter frequencies', C: CaesarCracker },
  { id: 'rsa-game', group: 'Games', icon: '🗝', title: 'Break the Key', tagline: 'Play Eve: factor n to read the PIN', C: BreakTheKey },
  { id: 'phish-game', group: 'Games', icon: '📨', title: 'Phish or Legit?', tagline: 'Check the sender, the link and the request', C: PhishOrLegit },
  { id: 'sqli-game', group: 'Games', icon: '🚪', title: 'SQL Injection Escape Room', tagline: 'Break into a fake login, then pick the fix', C: SqlEscape },
  { id: 'quiz', group: 'Test yourself', icon: '?', title: 'Final Quiz', tagline: 'Ten questions, and what to revisit', C: Quiz },
  { id: 'leaderboard', group: 'Test yourself', icon: '🏆', title: 'Leaderboard', tagline: 'The best full-quiz scores', C: Leaderboard },
]

export default function App() {
  const [active, setActive] = useState(CONCEPTS[0].id)
  const current = CONCEPTS.find(c => c.id === active)
  const groups = [...new Set(CONCEPTS.map(c => c.group))]

  return (
    <div className="layout">
      <aside className="sidebar">
        <div className="brand">
          <span className="brand-mark">◉</span> CyberLens
        </div>
        <p className="brand-sub">Security concepts, visualized</p>
        {groups.map(g => (
          <div key={g} className="nav-group">
            <div className="nav-group-title">{g}</div>
            {CONCEPTS.filter(c => c.group === g).map(c => (
              <button
                key={c.id}
                className={`nav-item ${c.id === active ? 'active' : ''}`}
                onClick={() => setActive(c.id)}
              >
                <span className="nav-icon">{c.icon}</span>
                {c.title}
              </button>
            ))}
          </div>
        ))}
        <Player />
      </aside>
      <main className="content">
        <header className="page-head">
          <div className="eyebrow">{current.group}</div>
          <h1>{current.title}</h1>
          <p className="tagline">{current.tagline}</p>
        </header>
        <current.C key={current.id} onNavigate={setActive} concepts={CONCEPTS} />
      </main>
    </div>
  )
}
