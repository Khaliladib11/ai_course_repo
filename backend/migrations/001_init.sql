-- Player data only. Concept endpoints stay stateless.
-- Never edit this file once merged: add 002_<name>.sql instead.
-- Times are Unix seconds.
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
