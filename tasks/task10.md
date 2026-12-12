# Task 10: Game: Break the Key

**Phase 2. Needs:** task 9.

## Goal
The player is Eve. They see an RSA public key and an encrypted PIN, and factor `n` to read it. Each level is harder, until it's clear that **RSA is safe only because real keys are far too big to factor**.

## Backend (game id `rsa`, in `games.py`)
`GET` returns `level`, `n`, `e` and `cipher` only. `check` takes `{ "level": 1, "factor": 3 }`, with `factor` from 2 to 100,000,000. It is correct when `1 < factor < n` and `n % factor == 0`. Then also return `p`, `q`, `phi`, `d` and `message`.

| Level | p, q | n | e | cipher | message |
|---|---|---|---|---|---|
| 1 | 3, 11 | 33 | 17 | 28 | 7 |
| 2 | 61, 53 | 3233 | 257 | 1512 | 1234 |
| 3 | 7919, 6841 | 54173879 | 65537 | 51792537 | 20251234 |

## Page: `frontend/src/games/BreakTheKey.jsx`
- Levels 1 and 2: the player types a factor, and the page shows `n mod guess` as feedback.
- Level 3: unlock "Let the computer try", which does trial division in the browser and animates the number of attempts. Keep the page responsive.
- After each win, show the steps from factor to `phi`, `d` and the PIN.
- **Level 4 is a finale, not a puzzle:** explain that a 2048-bit `n` has factors around 2^1024, so trial division could never finish. Mention that large quantum computers would change this, which is why post-quantum algorithms exist.

## Acceptance criteria
- [ ] A test recomputes every row of the table with `pow()`.
- [ ] `GET` doesn't reveal `p`, `q`, `d` or `message`.
- [ ] Either factor is accepted; 1 and `n` are not.
- [ ] The standard checks in [PLAN.md](PLAN.md) pass.
