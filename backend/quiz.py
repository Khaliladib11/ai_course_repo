"""Final quiz: /api/quiz/*.

Questions live in quiz_questions.json. GET /api/quiz hands them out without
`answer` or `explanation`; POST /api/quiz/check grades one answer on the server.
These are stateless: the question bank is loaded once at import time.

Ranked attempts (task 16) need a player: /api/quiz/attempts stores the 10
questions picked by the server, and each answer is graded from that stored
list, so a client can never send its own score."""

import json
import random
import sqlite3
import time
from pathlib import Path
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, HTTPException, Path as PathParam, Query
from pydantic import BaseModel, Field

from db import get_db, transaction
from players import require_player

router = APIRouter(prefix="/api/quiz", tags=["quiz"])

QUESTIONS_FILE = Path(__file__).resolve().parent / "quiz_questions.json"
PUBLIC_FIELDS = ("id", "concept", "difficulty", "question", "code", "options")


def load_questions(path: Path = QUESTIONS_FILE) -> List[Dict[str, Any]]:
    with open(path, encoding="utf-8") as f:
        return json.load(f)["questions"]


QUESTIONS = load_questions()
BY_ID: Dict[str, Dict[str, Any]] = {q["id"]: q for q in QUESTIONS}
# Concept ids in the order they first appear in the file.
CONCEPTS: List[str] = list(dict.fromkeys(q["concept"] for q in QUESTIONS))


def public(q: Dict[str, Any]) -> Dict[str, Any]:
    """A question as the client may see it: never the answer or explanation."""
    return {k: q[k] for k in PUBLIC_FIELDS if k in q}


def pick(pool: List[Dict[str, Any]], count: int, rng: random.Random) -> List[Dict[str, Any]]:
    """Pick `count` questions, covering as many concepts as possible before
    repeating one: shuffle each concept's questions, then deal round-robin."""
    by_concept: Dict[str, List[Dict[str, Any]]] = {}
    for q in pool:
        by_concept.setdefault(q["concept"], []).append(q)
    decks = list(by_concept.values())
    for deck in decks:
        rng.shuffle(deck)
    rng.shuffle(decks)
    picked: List[Dict[str, Any]] = []
    while len(picked) < count and any(decks):
        for deck in decks:
            if deck and len(picked) < count:
                picked.append(deck.pop())
    rng.shuffle(picked)
    return picked


def grade(question_id: str, choice: int) -> Dict[str, Any]:
    """Grade one answer. Plain dict, so a later task can store it as is."""
    q = BY_ID.get(question_id)
    if q is None:
        raise HTTPException(404, "Unknown question")
    return {
        "questionId": q["id"],
        "concept": q["concept"],
        "choice": choice,
        "correct": choice == q["answer"],
        "answer": q["answer"],
        "explanation": q["explanation"],
    }


@router.get("")
def get_quiz(
    count: int = Query(10, ge=1, le=20),
    concepts: Optional[str] = Query(None, max_length=300),
):
    pool = QUESTIONS
    if concepts:
        wanted = [c.strip() for c in concepts.split(",") if c.strip()]
        unknown = [c for c in wanted if c not in CONCEPTS]
        if unknown:
            raise HTTPException(400, f"Unknown concept: {', '.join(unknown)[:100]}")
        if wanted:
            pool = [q for q in QUESTIONS if q["concept"] in wanted]
    questions = pick(pool, count, random.Random())
    return {"count": len(questions), "questions": [public(q) for q in questions]}


@router.get("/topics")
def get_topics():
    return {"topics": [{"id": c, "count": sum(q["concept"] == c for q in QUESTIONS)} for c in CONCEPTS]}


class CheckIn(BaseModel):
    questionId: str = Field(min_length=1, max_length=64)
    choice: int = Field(ge=0, le=3)


@router.post("/check")
def check(body: CheckIn):
    return grade(body.questionId, body.choice)


# ---------------------------------------------------------------- ranked attempts
ATTEMPT_SIZE = 10
MAX_ID = 2**62  # keeps path ids inside SQLite's 64-bit integers


def best_attempt(conn: sqlite3.Connection, player_id: int) -> Optional[Dict[str, int]]:
    """The player's best finished attempt: highest score, then fastest, then earliest."""
    row = conn.execute(
        "SELECT score, finished_at - started_at AS seconds FROM quiz_attempts"
        " WHERE player_id = ? AND finished_at IS NOT NULL AND score IS NOT NULL"
        " ORDER BY score DESC, seconds ASC, finished_at ASC, id ASC LIMIT 1",
        (player_id,),
    ).fetchone()
    return {"score": row["score"], "seconds": row["seconds"]} if row else None


@router.post("/attempts")
def start_attempt(
    player: sqlite3.Row = Depends(require_player),
    conn: sqlite3.Connection = Depends(get_db),
):
    previous = best_attempt(conn, player["id"])
    questions = pick(QUESTIONS, ATTEMPT_SIZE, random.Random())
    with transaction(conn):
        cur = conn.execute(
            "INSERT INTO quiz_attempts (player_id, started_at) VALUES (?, ?)",
            (player["id"], int(time.time())),
        )
        attempt_id = cur.lastrowid
        conn.executemany(
            "INSERT INTO quiz_answers (attempt_id, position, question_id) VALUES (?, ?, ?)",
            [(attempt_id, i, q["id"]) for i, q in enumerate(questions)],
        )
    return {
        "attemptId": attempt_id,
        "count": len(questions),
        "questions": [public(q) for q in questions],
        "previousBest": previous,
    }


@router.post("/attempts/{attempt_id}/answers")
def answer_attempt(
    body: CheckIn,
    attempt_id: int = PathParam(ge=1, le=MAX_ID),
    player: sqlite3.Row = Depends(require_player),
    conn: sqlite3.Connection = Depends(get_db),
):
    # BEGIN IMMEDIATE takes the write lock first, so two requests for the same
    # question run one after the other and the second sees the saved answer.
    with transaction(conn):
        attempt = conn.execute(
            "SELECT id FROM quiz_attempts WHERE id = ? AND player_id = ?",
            (attempt_id, player["id"]),
        ).fetchone()
        if attempt is None:
            # Someone else's attempt looks exactly like a missing one.
            raise HTTPException(404, "Unknown attempt")
        row = conn.execute(
            "SELECT choice FROM quiz_answers WHERE attempt_id = ? AND question_id = ?",
            (attempt_id, body.questionId),
        ).fetchone()
        if row is None:
            raise HTTPException(400, "This question isn't part of the attempt")
        if row["choice"] is not None:
            raise HTTPException(409, "You already answered this question")
        result = grade(body.questionId, body.choice)
        cur = conn.execute(
            "UPDATE quiz_answers SET choice = ?, correct = ?"
            " WHERE attempt_id = ? AND question_id = ? AND choice IS NULL",
            (body.choice, int(result["correct"]), attempt_id, body.questionId),
        )
        if cur.rowcount != 1:
            raise HTTPException(409, "You already answered this question")
        left, correct = conn.execute(
            "SELECT SUM(choice IS NULL), SUM(COALESCE(correct, 0)) FROM quiz_answers WHERE attempt_id = ?",
            (attempt_id,),
        ).fetchone()
        finished = left == 0
        score = None
        if finished:
            score = int(correct)
            conn.execute(
                "UPDATE quiz_attempts SET finished_at = ?, score = ? WHERE id = ? AND finished_at IS NULL",
                (int(time.time()), score, attempt_id),
            )
    return {**result, "finished": finished, "score": score}
