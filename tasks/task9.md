# Task 9: Games: framework and Caesar Cracker

**Phase 2. Needs:** task 5. Tasks 10, 11 and 12 build on it.

## Goal
Add a "Games" section with one finished game, and a small shared structure for the others.

## Shared contract (`backend/games.py`)
Create an `APIRouter` and include it in `main.py`. Every game has:
- `GET /api/games/<game>`: returns `{ "levels": [...] }`. It must **never contain the answers**.
- `POST /api/games/<game>/check`: takes `level` plus the answer, and returns `{ "correct": bool, "explanation": "…" }` plus any game-specific fields. An unknown level returns a 404.

Levels are fixed data in `games.py`, so no session is needed. `explanation` for a wrong answer gives a hint, not the solution.

## Shared frontend (`frontend/src/games/GameShell.jsx`)
Shows the level buttons, a timer, the hint button and a "Level complete" panel with "Next level". Each game renders its own board inside it. Progress lives in React state for now; task 15 saves it, so `GameShell` takes an `onLevelComplete(level, seconds)` prop.

Register games in `CONCEPTS` with the group "Games".

## Caesar Cracker (`games/CaesarCracker.jsx`, game id `caesar`)
The player moves a slider (0 to 25) until the text is readable, then submits the shift.

| Level | Ciphertext | Shift |
|---|---|---|
| 1 | `PHHW PH DW WKH OLEUDUB` | 3 |
| 2 | `YPGPC CPFDP ESP DLXP ALDDHZCO ZY EHZ DTEPD` | 11 |
| 3 | `MAX XGXFR DGHPL MAX LRLMXF LH DXXI HGER MAX DXR LXVKXM` | 19 |

- Show the ciphertext's letter frequencies with the `.bars` styles next to typical English frequencies. In all three, the most common letter stands for E.
- Decrypt in the browser as the slider moves. Level 3 hides the live preview until the player commits to a guess, so they need the chart.
- Hint: "E is the most common letter in English. Which letter is most common here?"
- Debrief: only 25 keys to try, and letter patterns survive. Modern ciphers hide both.

## Acceptance criteria
- [ ] All three levels can be solved, and the `GET` response contains no shift or plaintext.
- [ ] Tests cover a correct answer, a wrong answer, an unknown level and an out-of-range shift.
- [ ] The game can be played with the keyboard only.
- [ ] The standard checks in [PLAN.md](PLAN.md) pass.
