# Task 16: Quiz scores and leaderboard

**Phase 3. Needs:** tasks 13 and 14.

## Goal
Save full quiz attempts and show a leaderboard. Scores are public, so **the server decides everything**: questions, answers and time.

## Backend
In `quiz.py`, all needing a player (401 without one):
- `POST /api/quiz/attempts`: picks 10 questions across all concepts, saves them and returns the attempt id and the questions without answers.
- `POST /api/quiz/attempts/{id}/answers` with `{ "questionId", "choice" }`: the same response as `/api/quiz/check`, plus `finished` and `score`. The first answer is final; a second returns a 409. The tenth answer sets `finished_at` and `score` in the same transaction.
- An attempt that belongs to another player returns a 404.

In `players.py`, public:
- `GET /api/leaderboard`: the top 20 players by best finished attempt, then shortest time, then earliest finish. Return rank, nickname, score, seconds and `isMe`. Never return player ids.

Topic practice keeps using the stateless endpoints from task 13 and isn't ranked.

**Accepted limit:** someone can look up answers through `/api/quiz/check`. That's fine for a learning app; don't build anti-cheating.

## Frontend
- A full quiz uses an attempt when there's a player, and the stateless endpoints otherwise, with the note "Save your progress to join the leaderboard".
- Add a "Leaderboard" page in "Test yourself" with the player's own row highlighted.
- On the result page, show the player's previous best.

## Acceptance criteria
- [ ] Tests cover answering twice, a question that isn't in the attempt, another player's attempt, and the ranking order with ties.
- [ ] Two simultaneous answers to the same question save only one.
- [ ] Unfinished attempts never appear on the leaderboard.
- [ ] The standard checks in [PLAN.md](PLAN.md) pass.
