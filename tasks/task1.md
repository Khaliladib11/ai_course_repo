# Task 1: Backend: add a key-stretching endpoint (`POST /api/kdf`)

## Goal
Add a new concept that teaches **why password hashes should be slow**. Today the Hashing page shows fast hashes (SHA-256) and salts, and the Password page mentions bcrypt as an attacker speed. This endpoint connects the two by showing what key stretching costs a defender compared with an attacker.

## Scope
Backend only (`backend/main.py`). The frontend page is a follow-up.

## Endpoint
`POST /api/kdf`

Request:
```json
{ "password": "hunter2", "iterations": 100000, "salt": "optional hex string" }
```
- `password`: string, 1 to 64 characters
- `iterations`: integer from 1 to 1,000,000 (use Pydantic `Field(ge=..., le=...)`)
- `salt`: optional hex string. If it is missing, generate 16 random bytes with `secrets`.

Response (suggested shape):
```json
{
  "salt": "…hex…",
  "sha256": { "hash": "…", "ms": 0.004 },
  "pbkdf2": { "hash": "…", "iterations": 100000, "ms": 52.1 },
  "slowdown": 13000,
  "attacker": [
    { "name": "Single GPU", "guessesPerSecFast": 1e10, "guessesPerSecSlow": 7.7e5 }
  ]
}
```

## Implementation notes
- Use only the standard library: `hashlib.sha256` and `hashlib.pbkdf2_hmac("sha256", ...)`. Don't add dependencies.
- Time each hash with `time.perf_counter()`, and report the time in milliseconds rounded to 3 decimals.
- Return `HTTPException(400, "...")` for a salt that isn't valid hex.
- Keep Python 3.9 compatibility (`typing.Optional`, not `str | None`).
- The 1,000,000 iteration cap keeps one request under about a second. Mention this in a comment.

## Acceptance criteria
- [ ] Sending the same password, salt and iterations returns the same `pbkdf2.hash` every time.
- [ ] Changing the salt changes both hashes.
- [ ] `iterations=1` and `iterations=1000000` both work, and values outside that range get a 422 response.
- [ ] `slowdown` grows roughly in line with `iterations`.
- [ ] The endpoint appears at http://127.0.0.1:8000/docs.
- [ ] This curl command works:
  ```bash
  curl -s localhost:8000/api/kdf -H 'Content-Type: application/json' \
    -d '{"password":"hunter2","iterations":100000}'
  ```

## Follow-up (not part of this task)
A `frontend/src/concepts/Kdf.jsx` page with an iterations slider and a "time to crack" comparison, registered in `CONCEPTS` in `App.jsx`.
