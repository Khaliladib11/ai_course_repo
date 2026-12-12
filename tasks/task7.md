# Task 7: Concept: two-factor codes (TOTP)

**Phase 1. Needs:** task 5.

## Goal
Show that a six-digit authenticator code is **a shared secret plus the current time**, run through an HMAC. Nothing is sent to the phone.

## Backend: `POST /api/totp` in `main.py`
Request: `{ "secret": "GEZDGNBVGY3TQOJQGEZDGNBVGY3TQOJQ", "at": 59 }`
- `secret`: Base32, 16 to 64 characters, ignoring spaces and case. Invalid Base32 returns a 400.
- `at`: optional Unix time from 0 to 4102444800. Defaults to now.

Response: `code`, `counter`, `secondsLeft`, `hmac` (hex), `offset`, `slice` (hex), and `window` (a list of `{counter, code}` for the previous, current and next steps, without negative counters).

Method (RFC 6238, 30-second steps, HMAC-SHA1):
1. `counter = at // 30`, packed as 8 big-endian bytes.
2. `hmac = HMAC-SHA1(secret, counter)`.
3. `offset` is the low 4 bits of the last byte; `slice` is the 4 bytes starting there.
4. Clear the top bit of `slice`, take it modulo 1,000,000 and pad to 6 digits.

## Page: `frontend/src/concepts/Totp.jsx`
1. **Phone and server.** Two cards with the same secret and code, and a countdown. "New secret" uses `crypto.getRandomValues`.
2. **How the code is made.** The four steps with real values, highlighting the chosen 4 bytes.
3. **The clock drifts.** Move the phone's clock by up to 90 seconds and see whether the server, which allows one step either way, accepts the code.
4. **What it doesn't stop.** A fake site can ask for the code and use it right away; passkeys prevent that.

Register it as `totp` in "Authentication". Tell learners not to paste a real authenticator secret.

## Acceptance criteria
- [ ] With the secret above, `at=59` gives `287082` and `at=1111111109` gives `081804` (RFC 6238 vectors, last six digits).
- [ ] Invalid Base32 returns a 400; an out-of-range `at` returns a 422.
- [ ] The page refetches when the step or an input changes, not every second.
- [ ] The standard checks in [PLAN.md](PLAN.md) pass.
