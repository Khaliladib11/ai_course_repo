# CLAUDE.md

Guidance for Claude Code when working in this repository.

## Overview

CyberLens is an educational app that explains security concepts interactively: hashing, Caesar/XOR, RSA, Diffie-Hellman, TLS, password entropy, JWT, SQL injection and XSS. It has a React (Vite) frontend and a FastAPI backend.

- **Concept endpoints use no database, by design.** Every concept result is computed in memory per request.
- **Player data only lives in SQLite** (`backend/db.py`, stdlib `sqlite3`): anonymous players (cookie token, generated nickname) and, later, their progress and quiz scores. Never store concept inputs.
- **The crypto uses tiny numbers on purpose** so the math is easy to follow. Don't "fix" it into production-grade crypto.

## Commands

```bash
# Backend: http://127.0.0.1:8000 (docs at /docs)
cd backend
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt   # first time only
.venv/bin/uvicorn main:app --reload --port 8000

# Frontend: http://localhost:5173 (Vite uses the next free port if taken)
cd frontend
npm install       # first time only
npm run dev
npm run build     # builds to dist/; the only compile check available
```

Always run uvicorn with `--reload`. Without it, edits to `main.py` aren't picked up and you'll be testing stale code.

## Verifying changes

Backend tests are in `backend/tests/`. Add tests with every backend change, and run them:

```bash
cd backend
.venv/bin/pip install -r requirements-dev.txt   # first time only
.venv/bin/python -m pytest -q
```

There is no linter and no frontend test suite. To check an endpoint by hand, curl it:

```bash
curl -s localhost:8000/api/rsa -H 'Content-Type: application/json' -d '{"p":61,"q":53,"message":42}'
```

## Architecture

### Backend (`backend/main.py`, the whole API)

- Each concept has a Pydantic input model and one `/api/<concept>` endpoint. Exceptions: JWT has `/api/jwt/sign` and `/api/jwt/verify`, and TLS is a static `GET /api/tls`.
- Crypto uses the stdlib only (`hashlib`, `hmac`, `secrets`, `base64`). Don't add third-party crypto libraries.
- Input limits live in the Pydantic `Field`s. Domain errors (e.g. non-prime p/q) raise `HTTPException(400, "message")`.
- Keep it Python 3.9 compatible: use `typing.List/Dict/Optional`, not `list[...]` or `X | None`.
- New modules define an `APIRouter` that `main.py` includes; never import from `main.py`.

### Database (`backend/db.py`, `backend/players.py`)

- The path comes from `DATABASE_PATH` (default `backend/cyberlens.db`, git-ignored). Tests get a temporary file from an autouse fixture in `tests/conftest.py`; never let them touch the real file.
- Use the `get_db` dependency for a per-request connection (autocommit mode) and `with transaction(conn):` to group writes. **Every query uses `?` placeholders**; never build SQL from strings.
- Schema changes go in a new numbered file in `backend/migrations/` (`002_name.sql`); never edit a merged migration. They run at startup up to `PRAGMA user_version`.
- `players.current_player` gives the cookie's player row or `None`; `players.require_player` answers 401 without one. The cookie token is never stored (only its SHA-256), logged or returned.

### Frontend (`frontend/src/`)

- **API calls go through the Vite proxy** (`/api` → `127.0.0.1:8000`, set in `vite.config.js`), so fetches use relative `/api/...` paths. CORS in `main.py` is only a fallback.
- **`api.js`**:
  - `api(path, body, method)` sends a GET when `body` is undefined and a POST otherwise, unless you pass `method`. It turns FastAPI's `detail` (a string or a validation list) into an `Error`.
  - `useApi(path, body, delay)` re-fetches, debounced, whenever the JSON of `body` changes. Most concept pages are just controlled inputs that feed `useApi` and render the response.
- **`App.jsx`** holds the `CONCEPTS` registry (`id, group, icon, title, tagline, C`). It drives the sidebar groups and decides which page renders.
- **Styling** is one hand-written `styles.css` with a dark theme and CSS variables (`--accent`, `--danger`, `--ok`). Components reuse its shared classes (`card`, `explain`, `query`, `seg-*`, `legend`, `toggle`, `chips`, `btn`). Pass per-item colours through the `--c` CSS variable.

### Adding a concept

1. Add an endpoint in `backend/main.py`.
2. Add a component in `frontend/src/concepts/`.
3. Add an entry to `CONCEPTS` in `App.jsx`.

## Safety rules for the demos

- **SQL injection is simulated, never executed**, even now that the app has a real database. The simulator lives in `backend/sqli_sim.py`, shared by `/api/sqli` and the SQL Injection Escape Room game. `classify_query` walks the built query character by character and labels each segment `sql`, `data`, `injected`, `comment` or `param`. Login outcomes are decided by regex and heuristics over the in-memory `FAKE_USERS` list:
  - tautology → all rows
  - `--` comment → that user
  - unbalanced quote → syntax error
- **XSS previews render in `<iframe sandbox="">`** (no `allow-scripts`), so payloads never run. Keep it that way, and never use `dangerouslySetInnerHTML` for user payloads.
