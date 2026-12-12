# Task 14: Database and anonymous players

**Phase 3. Needs:** task 5, and the owner's approval of decisions D2 and D3 in [PLAN.md](PLAN.md).

## Goal
Add SQLite storage and an anonymous player, so progress can be saved without passwords or personal data.

## Database: `backend/db.py`
- Use the stdlib `sqlite3`. The path comes from `DATABASE_PATH` (default `backend/cyberlens.db`, which Git ignores).
- Open one connection per request through a FastAPI dependency. Set `foreign_keys=ON`, `busy_timeout=5000` and `journal_mode=WAL`. FastAPI may run the dependency and the endpoint in different threads, so check that the connection allows it.
- At startup, run the numbered files in `backend/migrations/` that are newer than `PRAGMA user_version`. Never edit a migration that has been merged; add a new one.
- **Every query uses `?` placeholders.** Never build SQL from strings.

`migrations/001_init.sql`:
```sql
CREATE TABLE players (
  id INTEGER PRIMARY KEY,
  token_hash TEXT NOT NULL UNIQUE,
  nickname TEXT NOT NULL,
  created_at INTEGER NOT NULL
);
CREATE TABLE concept_progress (
  player_id INTEGER NOT NULL REFERENCES players(id) ON DELETE CASCADE,
  concept_id TEXT NOT NULL,
  completed_at INTEGER NOT NULL,
  PRIMARY KEY (player_id, concept_id)
);
CREATE TABLE game_results (
  player_id INTEGER NOT NULL REFERENCES players(id) ON DELETE CASCADE,
  game_id TEXT NOT NULL,
  level INTEGER NOT NULL,
  best_seconds INTEGER NOT NULL,
  PRIMARY KEY (player_id, game_id, level)
);
CREATE TABLE quiz_attempts (
  id INTEGER PRIMARY KEY,
  player_id INTEGER NOT NULL REFERENCES players(id) ON DELETE CASCADE,
  started_at INTEGER NOT NULL,
  finished_at INTEGER,
  score INTEGER
);
CREATE TABLE quiz_answers (
  attempt_id INTEGER NOT NULL REFERENCES quiz_attempts(id) ON DELETE CASCADE,
  position INTEGER NOT NULL,
  question_id TEXT NOT NULL,
  choice INTEGER,
  correct INTEGER,
  PRIMARY KEY (attempt_id, question_id)
);
CREATE INDEX idx_attempts_player ON quiz_attempts(player_id);
```
Times are Unix seconds.

## Players: `backend/players.py`
- `GET /api/me`: `{ "player": null }` or `{ "player": { "nickname": "…" } }`.
- `POST /api/me`: creates a player, or returns the current one, and sets the cookie. Generate the nickname from two word lists and a number ("Quiet Otter 42"). Players can't type their own, so there's nothing to moderate.
- `DELETE /api/me`: deletes the player and all their data, and clears the cookie.

The token is `secrets.token_urlsafe(32)`. Store only its SHA-256 (a fast hash is fine for a long random token). The cookie is `HttpOnly`, `SameSite=Lax` and `Path=/`, lasts one year, and is `Secure` when `COOKIE_SECURE=1`.

## Frontend
At the bottom of the sidebar, show "Save my progress" for new visitors, or the nickname and "Delete my data" with an inline confirmation. Create a player only when asked, and say what is stored. Everything must still work without a player.

## Documentation
Update `CLAUDE.md`, `README.md` and `API.md`: the database holds player data only, concept endpoints stay stateless, and SQL injection is still simulated.

## Acceptance criteria
- [ ] Tests use a temporary database, never the real file.
- [ ] Running the migrations twice changes nothing.
- [ ] The raw token is never stored, logged or returned in a response body.
- [ ] Deleting a player removes their rows from every table.
- [ ] The standard checks in [PLAN.md](PLAN.md) pass.
