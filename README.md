# CyberLens: security concepts, visualized

Interactive React + Python (FastAPI) app that explains cyber security concepts by letting you poke at them.
Concept pages use no database: the backend computes them in memory per request. A small SQLite file stores only anonymous players (a random nickname and a cookie), created when you click "Save my progress". SQL injection is still simulated, never run against it.

| Concept | What you can do |
|---|---|
| Hashing | See MD5/SHA-1/SHA-256, the avalanche effect as a 256-bit grid, and why salts matter |
| Symmetric encryption | Caesar cipher with a slider + frequency analysis, XOR bit-by-bit |
| RSA | Build a key pair from small primes step by step, encrypt, decrypt, sign |
| Diffie-Hellman | The paint-mixing analogy with real modular math, and what Eve sees |
| TLS handshake | Animated TLS 1.3 sequence diagram tying all the crypto together |
| Password strength | Entropy, character pools, time-to-crack for different attackers |
| JWT | Sign a token, decode it, try to tamper with it and watch verification fail |
| SQL injection | Colour-coded query showing exactly where input becomes code; vulnerable vs parameterized |
| XSS | Raw vs escaped rendering in a sandboxed (scripts-disabled) preview |

## Run it

You need Python 3.9 or later and Node.js.

The quickest way starts both servers in one terminal (it installs dependencies on the first run):

```bash
./local.sh
```

Or run them yourself in two terminals:

```bash
# 1) backend  → http://127.0.0.1:8000  (API docs at /docs)
cd backend
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt   # first time only
.venv/bin/uvicorn main:app --reload --port 8000

# 2) frontend → http://localhost:5173
cd frontend
npm install        # first time only
npm run dev
```

The database file is `backend/cyberlens.db` unless you set `DATABASE_PATH`; set `COOKIE_SECURE=1` when serving over HTTPS.

Vite proxies `/api/*` to the backend, so just open http://localhost:5173. If the backend runs on another port, set `BACKEND_PORT` before `npm run dev` (`local.sh` does this for you).

## Layout

```
backend/main.py              app setup and concept endpoints (FastAPI, stdlib crypto only)
backend/db.py                SQLite connection and migrations (player data only)
backend/players.py           anonymous players: /api/me
backend/migrations/          numbered SQL files, run at startup
frontend/src/App.jsx         sidebar + routing between concepts
frontend/src/concepts/*.jsx  one visual page per concept
frontend/src/api.js          fetch helper + debounced useApi hook
```

The crypto here uses tiny numbers so you can follow it. It's for learning, not for real use.
