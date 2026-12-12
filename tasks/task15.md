# Task 15: Save progress

**Phase 3. Needs:** tasks 9 and 14.

## Goal
Show players how far they've come, and keep it between visits.

## Backend (in `players.py`)
All of these return a 401 without a player.
- `GET /api/progress`: `{ "concepts": ["hash"], "games": [{ "gameId": "caesar", "level": 1, "bestSeconds": 42 }] }`
- `POST /api/progress/concepts` with `{ "conceptId", "done": true }`: marks or unmarks a concept.
- `POST /api/progress/games` with `{ "gameId", "level", "seconds" }`: keeps the best time. `seconds` is 1 to 86,400.

Check ids against a fixed list on the server; unknown ids return a 400. Game times come from the browser and can be faked, so never show them to other players.

## Frontend
- A "Mark as done" button at the bottom of each concept page, and a check mark in the sidebar.
- A progress bar in the sidebar: "5 of 12 concepts".
- Send game results through the `onLevelComplete` prop of `GameShell`, and show the best time on each level button. Phish or Legit has no levels: save a finished round as level 1.
- Without a player, "Mark as done" offers to save progress first. Games still work.
- If saving fails, show a message and keep the page usable.

## Acceptance criteria
- [ ] Progress survives a page reload and a server restart.
- [ ] A slower time doesn't replace a better one.
- [ ] One player can't read or change another's progress (tested with two clients).
- [ ] The standard checks in [PLAN.md](PLAN.md) pass.
