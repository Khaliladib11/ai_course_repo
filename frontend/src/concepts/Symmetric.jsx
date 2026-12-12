import { useState } from 'react'
import { useApi } from '../api.js'

function Bits({ s }) {
  return s.split('').map((b, i) => <span key={i} className={b === '1' ? 'b1' : 'b0'}>{b}</span>)
}

export default function Symmetric() {
  const [text, setText] = useState('Attack at dawn')
  const [shift, setShift] = useState(3)
  const [hover, setHover] = useState(null)
  const caesar = useApi('/caesar', { text, shift: Number(shift) }, 80)

  const [xText, setXText] = useState('SECRET')
  const [key, setKey] = useState('k3y')
  const xor = useApi('/xor', { text: xText, key }, 120)

  const c = caesar.data
  const maxFreq = c ? Math.max(1, ...Object.values(c.frequency)) : 1

  return (
    <>
      <div className="card">
        <h3><span className="num">1</span>The idea: one shared key</h3>
        <p className="explain">
          In symmetric encryption <b>the same key</b> encrypts and decrypts. It's fast, which is why it protects
          almost all data in transit and at rest (AES). The hard part is getting that key to the other person
          safely; see Diffie-Hellman and RSA.
        </p>
      </div>

      <div className="card">
        <h3><span className="num">2</span>Caesar cipher: the oldest example</h3>
        <p className="explain">Every letter moves <b>{shift}</b> places down the alphabet. The key is the shift number.</p>
        <div className="grid-2">
          <label className="field">Plaintext<input type="text" value={text} onChange={e => setText(e.target.value)} /></label>
          <label className="field">Key (shift = {shift})
            <input type="range" min="0" max="25" value={shift} onChange={e => setShift(e.target.value)} />
          </label>
        </div>
        {c && (
          <div style={{ marginTop: 14 }}>
            <div className="alpha">
              {c.plain.split('').map((ch, i) => (
                <div key={ch} className={hover === i ? 'hl' : ''} onMouseEnter={() => setHover(i)} onMouseLeave={() => setHover(null)}>{ch}</div>
              ))}
            </div>
            <div className="arrows">{c.plain.split('').map(ch => <span key={ch}>↓</span>)}</div>
            <div className="alpha shifted">
              {c.shifted.split('').map((ch, i) => (
                <div key={ch} className={hover === i ? 'hl' : ''} onMouseEnter={() => setHover(i)} onMouseLeave={() => setHover(null)}>{ch}</div>
              ))}
            </div>
            <div className="query" style={{ marginTop: 14 }}>
              <span className="muted">ciphertext → </span><span className="seg-sql">{c.result}</span>
            </div>
            <p className="explain" style={{ marginTop: 14 }}>
              <b className="bad">Why it's broken:</b> only 25 possible keys, and letter frequencies survive encryption.
              In English, <b>E</b> is the most common letter; find the tallest bar below and you've probably found where E went.
            </p>
            <div className="bars">
              {Object.entries(c.frequency).map(([k, v]) => <div key={k} className="b" style={{ height: `${(v / maxFreq) * 100}%` }} title={`${k}: ${v}`} />)}
            </div>
            <div className="bars-labels">{Object.keys(c.frequency).map(k => <span key={k}>{k}</span>)}</div>
          </div>
        )}
      </div>

      <div className="card">
        <h3><span className="num">3</span>XOR: the building block of modern ciphers</h3>
        <p className="explain">
          Computers encrypt <b>bits</b>, not letters. XOR outputs 1 when two bits differ. XOR with the key to
          encrypt, XOR with the <b>same key</b> again to decrypt. AES and ChaCha20 are built from operations like this,
          mixed over many rounds.
        </p>
        <div className="grid-2">
          <label className="field">Plaintext<input type="text" maxLength={40} value={xText} onChange={e => setXText(e.target.value)} /></label>
          <label className="field">Key (repeats if shorter)<input type="text" maxLength={40} value={key} onChange={e => setKey(e.target.value || 'k')} /></label>
        </div>
        {xor.data && (
          <div style={{ overflowX: 'auto', marginTop: 14 }}>
            <table className="xor">
              <tbody>
                <tr><th>char</th>{xor.data.rows.map((r, i) => <td key={i}>{r.char}</td>)}</tr>
                <tr><th>bits</th>{xor.data.rows.map((r, i) => <td key={i}><Bits s={r.charBits} /></td>)}</tr>
                <tr><th>⊕ key</th>{xor.data.rows.map((r, i) => <td key={i}><Bits s={r.keyBits} /><div className="muted">{r.keyChar}</div></td>)}</tr>
                <tr><th>= cipher</th>{xor.data.rows.map((r, i) => <td key={i}><Bits s={r.xorBits} /><div className="warn">0x{r.hex}</div></td>)}</tr>
                <tr><th>⊕ key again</th>{xor.data.rows.map((r, i) => <td key={i} className="ok">{r.back}</td>)}</tr>
              </tbody>
            </table>
          </div>
        )}
        {(caesar.error || xor.error) && <div className="error">{caesar.error || xor.error}</div>}
      </div>
    </>
  )
}
