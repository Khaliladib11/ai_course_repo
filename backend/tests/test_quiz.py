import re
from collections import Counter
from pathlib import Path

import quiz

APP_JSX = Path(__file__).resolve().parents[2] / "frontend" / "src" / "App.jsx"
ORIGINAL = {"hash", "sym", "rsa", "dh", "tls", "pw", "jwt", "sqli", "xss"}
QS = quiz.load_questions()


def concept_ids():
    """Ids registered in the frontend's CONCEPTS list."""
    return set(re.findall(r"\{\s*id:\s*'([\w-]+)'", APP_JSX.read_text(encoding="utf-8")))


# ---------------------------------------------------------------- question file
def test_file_has_enough_questions():
    assert len(QS) >= 30
    per = Counter(q["concept"] for q in QS)
    for c in ORIGINAL:
        assert per[c] >= 3, c


def test_ids_unique():
    ids = [q["id"] for q in QS]
    assert len(ids) == len(set(ids))
    for i in ids:
        assert re.fullmatch(r"[a-z0-9-]{1,64}", i), i


def test_concepts_known():
    known = concept_ids()
    assert "hash" in known  # the regex still matches App.jsx
    for q in QS:
        assert q["concept"] in known, q["id"]
        assert q["concept"] != "quiz"


def test_question_shape():
    allowed = {"id", "concept", "difficulty", "question", "code", "options", "answer", "explanation"}
    for q in QS:
        assert set(q) <= allowed, q["id"]
        assert q["difficulty"] in (1, 2, 3), q["id"]
        assert q["question"].strip() and q["explanation"].strip(), q["id"]
        assert "code" not in q or q["code"].strip(), q["id"]
        opts = q["options"]
        assert len(opts) == 4 and all(o.strip() for o in opts), q["id"]
        assert len(set(opts)) == 4, q["id"]
        assert isinstance(q["answer"], int) and 0 <= q["answer"] <= 3, q["id"]


def test_answer_positions_spread():
    per = Counter(q["answer"] for q in QS)
    for pos in range(4):
        assert abs(per[pos] - len(QS) / 4) <= len(QS) * 0.05 + 1, per


def test_enough_scenarios():
    assert sum("code" in q for q in QS) >= 8


# ---------------------------------------------------------------- GET /api/quiz
def test_quiz_default_count_and_no_answers(client):
    for _ in range(20):
        r = client.get("/api/quiz")
        assert r.status_code == 200
        d = r.json()
        assert d["count"] == 10 == len(d["questions"])
        for q in d["questions"]:
            assert "answer" not in q and "explanation" not in q
            assert len(q["options"]) == 4
        assert '"answer"' not in r.text and '"explanation"' not in r.text


def test_quiz_no_duplicates_and_covers_concepts(client):
    n = len(quiz.CONCEPTS)
    d = client.get("/api/quiz?count=20").json()
    ids = [q["id"] for q in d["questions"]]
    assert len(ids) == len(set(ids)) == 20
    per = Counter(q["concept"] for q in d["questions"])
    assert len(per) == n
    assert max(per.values()) - min(per.values()) <= 1


def test_quiz_small_count_has_distinct_concepts(client):
    for _ in range(10):
        d = client.get("/api/quiz?count=5").json()
        concepts = [q["concept"] for q in d["questions"]]
        assert len(concepts) == len(set(concepts)) == 5


def test_quiz_concept_filter(client):
    d = client.get("/api/quiz?count=20&concepts=hash, rsa").json()
    assert {q["concept"] for q in d["questions"]} == {"hash", "rsa"}
    # fewer questions than asked: return what exists
    assert d["count"] == sum(q["concept"] in ("hash", "rsa") for q in QS)


def test_quiz_single_concept_only(client):
    for c in quiz.CONCEPTS:
        d = client.get(f"/api/quiz?concepts={c}").json()
        assert d["count"] > 0 and all(q["concept"] == c for q in d["questions"])


def test_quiz_empty_filter_means_all(client):
    assert client.get("/api/quiz?concepts=,").json()["count"] == 10


def test_quiz_unknown_concept(client):
    r = client.get("/api/quiz?concepts=hash,nope")
    assert r.status_code == 400
    assert "nope" in r.json()["detail"]


def test_quiz_limits(client):
    assert client.get("/api/quiz?count=1").json()["count"] == 1
    for bad in ("0", "21", "-1", "abc", "1e9"):
        assert client.get(f"/api/quiz?count={bad}").status_code == 422, bad
    assert client.get("/api/quiz?concepts=" + "a" * 301).status_code == 422


# ---------------------------------------------------------------- topics
def test_topics(client):
    d = client.get("/api/quiz/topics").json()
    assert [t["id"] for t in d["topics"]] == quiz.CONCEPTS
    assert sum(t["count"] for t in d["topics"]) == len(QS)


# ---------------------------------------------------------------- POST /api/quiz/check
def test_check_every_question(client):
    for q in QS:
        right = client.post("/api/quiz/check", json={"questionId": q["id"], "choice": q["answer"]}).json()
        assert right["correct"] is True
        assert right["answer"] == q["answer"]
        assert right["explanation"] == q["explanation"]
        assert right["concept"] == q["concept"]
        wrong = (q["answer"] + 1) % 4
        r = client.post("/api/quiz/check", json={"questionId": q["id"], "choice": wrong}).json()
        assert r["correct"] is False and r["answer"] == q["answer"] and r["choice"] == wrong


def test_check_unknown_question(client):
    r = client.post("/api/quiz/check", json={"questionId": "nope", "choice": 0})
    assert r.status_code == 404


def test_check_limits(client):
    qid = QS[0]["id"]
    for body in (
        {"questionId": qid, "choice": 4},
        {"questionId": qid, "choice": -1},
        {"questionId": qid, "choice": "a"},
        {"questionId": "", "choice": 0},
        {"questionId": "x" * 65, "choice": 0},
        {"questionId": None, "choice": 0},
        {"choice": 0},
        {"questionId": qid},
        {},
    ):
        assert client.post("/api/quiz/check", json=body).status_code == 422, body
    r = client.post("/api/quiz/check", content=b"not json", headers={"Content-Type": "application/json"})
    assert r.status_code == 422
