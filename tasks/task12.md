# Task 12: Game: SQL Injection Escape Room

**Phase 2. Needs:** task 9.

## Goal
Use the existing simulator as a puzzle: break into a fake login, then **pick the fix that actually works**.

## Safety
SQL injection stays **simulated and never executed**. Don't connect this game to the real database from task 14.

## Step 1: move the simulator
Move `FAKE_USERS`, `SqliIn`, `classify_query` and the logic of `sqli` from `main.py` to `backend/sqli_sim.py`. `main.py` and `games.py` both import it. `/api/sqli` must return the same responses, and `CLAUDE.md` should mention the new location.

## Step 2: levels (game id `sqli`)
`check` takes `{ "level", "username", "password" }` for levels 1 to 4, with the same limits as `SqliIn`, and `{ "level", "choice" }` for level 5. It also returns the simulator's `segments` and the usernames of the matching rows, never the passwords.

| Level | Goal | Wins when | Example solution |
|---|---|---|---|
| 1 | Break the query | Syntax error | username `O'Brien` |
| 2 | Log in as admin without the password | Injected, only `admin` returned | username `admin'--` |
| 3 | List every user | Injected, all rows returned | password `' OR '1'='1` |
| 4 | Same, but a filter blocks any input containing a digit or `--` | As level 3 | password `' OR 'a'='a` |
| 5 | Choose the fix | Picks the parameterized query | |

- Level 4 shows why blocking bad input isn't a fix. The filter runs on the server.
- Level 5 choices: block the word `OR`; hide error messages; limit the input to 20 characters; use a parameterized query. Explain why each wrong one fails.
- Knowing the real admin password must not win level 2: require `injected`.
- The simulator doesn't recognize every valid payload, such as `OR 2>1`. Reply "The simulator doesn't understand that one. Try a simpler condition".

## Page: `frontend/src/games/SqlEscape.jsx`
A login form with the query built live below it, using the `query`, `seg-*` and `legend` classes. Move the segment display from `SqlInjection.jsx` into a shared component.

## Acceptance criteria
- [ ] Tests cover the example solution and one wrong answer for each level, and the level 4 filter.
- [ ] `/api/sqli` tests from task 5 pass unchanged.
- [ ] The standard checks in [PLAN.md](PLAN.md) pass.
