---
name: add-cyberlens-concept
description: Add a new interactive security concept page to the CyberLens app end to end — FastAPI endpoint in backend/main.py, React page in frontend/src/concepts/, and the CONCEPTS registry entry in App.jsx — then verify it with curl and a build. Use this whenever the user wants to add, build, create or teach a new topic, lesson, page, demo or visualization in CyberLens (e.g. "add a page on CSRF", "can we teach AES / HMAC / Vigenère / salting / clickjacking", "new concept for timing attacks"), even if they don't say "concept" or name the files. Also use it when extending the sidebar with a new topic or group.
---

# Add a CyberLens concept

CyberLens teaches security ideas by letting learners poke at a live calculation: they change an input, the backend computes the real thing, and the page shows what happened and why. A new concept is only good if it keeps that loop. A page of static text, or a backend that returns canned strings, misses the point of the app.

Every concept touches exactly three places:

1. `backend/main.py`: a Pydantic input model and an `/api/<slug>` endpoint
2. `frontend/src/concepts/<Name>.jsx`: the page component
3. `frontend/src/App.jsx`: an import plus one entry in `CONCEPTS`

Don't touch anything else unless the user asks. In particular, never add dependencies (`package.json` and `requirements.txt` are off limits), and don't edit `CLAUDE.md`. If you think `CLAUDE.md` should list the new concept, suggest that to the user.

## Step 0: read before writing

Open `backend/main.py`, `frontend/src/App.jsx`, `frontend/src/api.js`, `frontend/src/styles.css` and one or two existing pages close to the new idea. `Rsa.jsx` is a good reference for stepped math, `SqlInjection.jsx` for attack demos, and `Hashing.jsx` for before/after comparisons. Match what is there rather than what you'd do in a fresh project. Also check that the concept doesn't already exist: if it overlaps an existing page (e.g. "salting" is partly covered in Hashing), say so and ask whether to extend that page or make a new one.

## Step 1: design the lesson

Before coding, decide three things. Briefly tell the user what you chose.

- **The one insight.** What should the learner walk away understanding? For example: "a MAC fails if a single byte changes", or "CSRF works because the browser attaches cookies automatically".
- **The knob.** Which inputs can the learner change to see it? Choose good defaults and a few preset chips, including at least one that shows the failure or attack case.
- **What the backend computes.** It must be real, deterministic logic driven by the inputs, such as intermediate steps, bits, or a classification. The frontend should only render.

**Keep the math tiny and legible.** The app uses small primes and short keys on purpose so humans can follow every step. Don't "upgrade" anything to production strength, but do say on the page what real-world sizes look like, like `Rsa.jsx` does ("Real keys use 2048-bit numbers").

## Step 2: backend (`backend/main.py`)

Add a section with the same banner comment style as the others, placed near related concepts:

```python
# ---------------------------------------------------------------- HMAC
class HmacIn(BaseModel):
    message: str = Field(max_length=500)
    key: str = Field(min_length=1, max_length=100)


@app.post("/api/hmac")
def hmac_demo(body: HmacIn):
    if ...:  # a domain rule the type can't express
        raise HTTPException(400, "Plain-English message the page can show")
    ...
    return {"tag": ..., "steps": [{"title": "...", "math": "..."}]}
```

These rules exist for real reasons:

- **Use only the stdlib** (`hashlib`, `hmac`, `secrets`, `base64`, `math`, `re`, `html`, ...). There's no crypto library on purpose: the point is to show the mechanics. Reuse helpers already in the file (`is_prime`, `to_bits`, `b64url`, ...) instead of redefining them.
- **Keep it Python 3.9 compatible.** Use `typing.List/Dict/Optional/Any`, not `list[str]` or `X | None`, and nothing that needs 3.10+ (`match`, etc.).
- **Put limits in `Field`s** (`max_length`, `ge`/`le`, `pattern`). Every string and number needs a bound so that one request can't make the server do unbounded work. That matters doubly here because some demos loop or call `pow`.
- **Raise `HTTPException(400, "...")` for domain errors** with a sentence a learner can understand. The frontend shows it as-is (`api.js` reads `detail`).
- **Name response keys in camelCase** (`changedBits`, `signatureCheck`) because the frontend reads them directly.
- **Stay stateless.** Don't use globals that change between requests, files, or a database. Small constant tables like `FAKE_USERS` or `COMMON` are fine.
- **Use POST with a body** for interactive concepts. Use a plain `GET` (like `/api/tls`) only for fixed content with no inputs.
- **Returning `steps: [{title, math}]`** is a good pattern for anything procedural, because the page can reveal them one at a time.

### Attack demos are simulated, never executed

For attack concepts (CSRF, command injection, path traversal, SSRF, XXE, deserialization, ...), the backend never runs the dangerous thing. Don't use `eval`, `exec`, `subprocess`, `os.system`, real file paths from user input, outbound HTTP, or real SQL. Instead, do what `/api/sqli` does: build the string the vulnerable code *would* produce, classify its parts (for example with `type: sql | data | injected | comment`), and decide the outcome with regexes and heuristics against small in-memory fake data. Also return a "safe" mode so the page can contrast the fix. The demo must stay harmless even if a learner pastes a real payload into it.

## Step 3: frontend page (`frontend/src/concepts/<Name>.jsx`)

Use a PascalCase file name and a default export. The skeleton most pages follow:

```jsx
import { useState } from 'react'
import { useApi } from '../api.js'

const PRESETS = [ /* include at least one "attack" or "failure" case */ ]

export default function Hmac() {
  const [message, setMessage] = useState('transfer $10 to bob')
  const [key, setKey] = useState('s3cret')
  const { data, error } = useApi('/hmac', { message, key })

  return (
    <>
      <div className="card">
        <h3><span className="num">1</span>The idea in one picture</h3>
        <p className="explain">Analogy first, then the <b>key term</b> in bold.</p>
      </div>

      <div className="card">
        <h3><span className="num">2</span>Try it</h3>
        <div className="row">
          <label className="field">Message<input type="text" value={message} onChange={e => setMessage(e.target.value)} /></label>
        </div>
        <div className="chips" style={{ marginTop: 10 }}>
          {PRESETS.map(p => <button key={p.label} className="btn" onClick={() => ...}>{p.label}</button>)}
        </div>
        {error && <div className="error">{error}</div>}
        {data && !error && ( /* render the response */ )}
      </div>

      <div className="card">
        <h3>Defenses</h3>  {/* or "In the real world" */}
        <p className="explain" style={{ marginBottom: 0 }}>...</p>
      </div>
    </>
  )
}
```

Conventions and the reasons behind them:

- **Call `useApi(path, body)` with the path without `/api`**. `api.js` adds the prefix and Vite proxies it to the backend, so the code never contains a host or port. Convert number inputs with `Number(x)` in the body, because `<input type="number">` gives strings and Pydantic will reject `""`.
- **Guard rendering with `data && !error`**. The previous `data` stays around after an error, and you don't want to show stale results next to an error message.
- **Number the cards with `<span className="num">`** for the guided path, then end with an unnumbered "Defenses" or "In the real world" card. This narrative shape is what makes the pages feel consistent.
- **Use the shared classes in `styles.css` only**: `card`, `explain`, `row`, `grid-2`, `field`, `btn`/`btn primary`/`btn danger`, `chips`, `mono`, `muted`, `ok`/`bad`/`warn`, `pill`, `error`, `steps`/`step`/`shown`, `actors`/`actor`/`kv`, `query` + `seg-*`, `legend`, `toggle`, `meter`, `secret`/`public`. Pass colours through the `--c` CSS variable (`style={{ '--c': 'var(--danger)' }}`) and use the existing variables (`--accent`, `--danger`, `--ok`, `--warn`, `--accent-2`), not new hex colours. Small inline `style` tweaks (margins, font size) are fine. Only add CSS to `styles.css` if nothing fits, and then put it in a commented block at the end (before the `@media` rule) that reuses the variables.
- **Never render user input as HTML.** Don't use `dangerouslySetInnerHTML`. If the lesson needs to *show* rendered markup, use `<iframe sandbox="" srcDoc={...}>`, with no `allow-scripts` and nothing else in the sandbox attribute, exactly like `Xss.jsx`. React's normal `{text}` escaping covers everything else.
- **Write for a curious beginner.** Lead with an analogy, use short sentences, and bold the term being defined. The existing pages are the tone reference.

## Step 4: register it (`frontend/src/App.jsx`)

Import the component next to the others and add one line to `CONCEPTS`:

```js
{ id: 'hmac', group: 'Cryptography', icon: '✍', title: 'HMAC', tagline: 'Proving a message wasn’t changed', C: Hmac },
```

(Use a curly apostrophe `’` inside single-quoted strings, as the XSS entry does. A straight `'` will break the build.)

- The `id` must be short, lowercase and unique.
- Reuse an existing `group` (`Cryptography`, `Authentication`, `Web Attacks`) when it fits. A new group string automatically creates a new sidebar section.
- Place the entry with its group so the sidebar order makes sense. `icon` is a single emoji or short glyph, and `tagline` is a short hook, not a definition.

## Step 5: verify (don't skip this; there are no tests)

1. **Backend.** If nothing is serving on 8000, start it in the background from `backend/` with `.venv/bin/uvicorn main:app --reload --port 8000`. `--reload` matters: without it you'd be testing stale code. Then curl the happy path and at least one error path:

   ```bash
   curl -s localhost:8000/api/hmac -H 'Content-Type: application/json' -d '{"message":"hi","key":"k"}'
   curl -s localhost:8000/api/hmac -H 'Content-Type: application/json' -d '{"message":"hi","key":""}'   # expect 422 or 400
   ```

   Read the JSON and check that the numbers are actually right (recompute one by hand or with a quick `python3 -c`) and that the keys match what the page reads.

2. **Frontend.** Run `npm run build` in `frontend/`. It's the only compile check, and it catches bad imports and JSX errors.
3. **Stop anything you started.** If you started uvicorn yourself, stop it when you're done.

## Step 6: report back

Briefly tell the user:
- what the concept teaches
- the three files changed
- the curl results, with one sample response trimmed
- whether the build passed
- how to see the page (sidebar group and title)

If any check failed or you skipped one, say so plainly rather than implying it worked.
