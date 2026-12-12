# CyberLens expansion plan

**Status: draft, waiting for the owner's approval.** Read this first, then your task file. Tasks are listed in [TODO.md](TODO.md); unscheduled ideas are in [IDEAS.md](IDEAS.md).

## Goal

Turn CyberLens from nine interactive pages into a small learning path: **explore a concept → play a game that uses it → take a final quiz → see your progress**. Then put it online.

**Not goals:** real attack tooling, production crypto, email/password accounts, a UI framework.

## Decisions

These are proposals until the owner approves the plan.

| # | Decision | Why | Alternative |
|---|---|---|---|
| D1 | Games and the quiz work **without** a database; saving comes later | Each phase is useful alone | Database first: slower to anything playable |
| D2 | **Anonymous players**: random cookie token and a generated nickname | No passwords, emails or nickname moderation | Real accounts: more security work and personal data |
| D3 | **SQLite through the stdlib `sqlite3`**, plain parameterized SQL | No dependency or server; shows the fix the SQL injection page teaches | Postgres: choose it if the host has no persistent disk |
| D4 | **One container**: FastAPI serves the built frontend and `/api` | Same origin, so no CORS and simple cookies | Static host plus separate API |
| D5 | Answers are checked **on the server**; only quiz scores reach the leaderboard | Game results are only for the player, so cheating there doesn't matter | Leaderboards for games too |
| D6 | Keep code **Python 3.9 compatible** and pin FastAPI to 0.128.8 | 0.129.0 dropped Python 3.9, which the owner's machine uses (3.9.6) | Move to a newer Python |

D3 replaces the "No database, by design" rule in `CLAUDE.md`, but only for player data. **Concept endpoints stay stateless, and SQL injection stays simulated.** Task 14 updates `CLAUDE.md`.

## Target structure

```text
backend/
  main.py            app setup, concept endpoints, include_router calls
  sqli_sim.py        SQL injection simulator, moved out of main.py (task 12)
  games.py           /api/games/*            (tasks 9-12)
  quiz.py            /api/quiz/*             (tasks 13, 16)
  quiz_questions.json
  db.py              connection and migrations (task 14)
  migrations/001_init.sql
  players.py         /api/me, /api/progress, /api/leaderboard (tasks 14-16)
  tests/
frontend/src/
  concepts/  games/  quiz/
```

New modules define an `APIRouter` that `main.py` includes. They must never import from `main.py`: that is a circular import.

## Phases and dependencies

| Phase | Tasks | Needs |
|---|---|---|
| 0. Foundation | 4 cleanup, 5 tests and bug fixes | 5 needs 4 |
| 1. Concepts and UI | 1 KDF API, 2 UI polish, 6 KDF page, 7 TOTP, 8 CSRF | 5; task 6 also needs 1 |
| 2. Games and quiz | 9 game framework, 10, 11 and 12 games, 13 quiz | 5; tasks 10-12 also need 9 |
| 3. Database | 14 database and players, 15 progress, 16 leaderboard | 14 needs 5; 15 needs 9 and 14; 16 needs 13 and 14 |
| 4. Deployment | 3 research, 17 production build, 18 CI, 19 deploy | 3 any time; 17 needs 14; 18 needs 17; 19 needs 3, 17 and 18 |
| 5. Final review | 20 independent review | all other tasks |

**Can run in parallel:** 1, 7, 8, 9 and 13 after task 5; 10, 11 and 12 after task 9. Run tasks 2 and 4 alone, because they touch many files.

## Rules for agents

1. Read `CLAUDE.md`, this file and your task file. Check that the tasks yours needs are ticked in `TODO.md`.
2. Work on a branch named `task-<n>-<short-name>`. In `TODO.md`, change `[ ]` to `[~]` when you start, and to `[x]` when every acceptance criterion passes.
3. Stay in scope. Put new ideas in `IDEAS.md` instead of building them.
4. `App.jsx`, `main.py`, `styles.css`, `API.md` and `TODO.md` are shared. Make small additions and don't reformat.
5. Write backend tests with the code. Every input needs a Pydantic limit, and no input may cause a 500.
6. Reuse the existing CSS classes and text style: short, second person, key terms in bold.
7. Document new endpoints in `API.md`, and look up current docs before using an unfamiliar library API.
8. Before finishing, run the standard checks, then the `security-reviewer` and `frontend-reviewer` agents on what you changed.
9. Commit, push, deploy or spend money only when the owner says so.

## Standard checks

Run from the repository root (`pytest` is available after task 5):

```bash
(cd backend && .venv/bin/python -m pytest -q)
(cd frontend && npm run build)
```

Then open the changed page at desktop width and at 400px, and check the browser console for errors.
