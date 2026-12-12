"""Final quiz: /api/quiz/*.

Questions live in quiz_questions.json. GET /api/quiz hands them out without
`answer` or `explanation`; POST /api/quiz/check grades one answer on the server.
No database: the question bank is loaded once at import time."""

import json
import random
from pathlib import Path
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, Field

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
