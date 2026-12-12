"""Task 16: ranked quiz attempts and the leaderboard."""

import sqlite3
import threading

import players
import quiz


def player(client):
    assert client.post("/api/me").status_code == 200
    return client.get("/api/me").json()["player"]["nickname"]


def start(client):
    r = client.post("/api/quiz/attempts")
    assert r.status_code == 200, r.text
    return r.json()


def answer(client, attempt_id, qid, choice):
    return client.post(
        "/api/quiz/attempts/{}/answers".format(attempt_id), json={"questionId": qid, "choice": choice}
    )


def finish(client, right):
    """Start an attempt and answer it with `right` correct answers."""
    d = start(client)
    last = None
    for i, q in enumerate(d["questions"]):
        good = quiz.BY_ID[q["id"]]["answer"]
        last = answer(client, d["attemptId"], q["id"], good if i < right else (good + 1) % 4)
        assert last.status_code == 200, last.text
    return d["attemptId"], last.json()


def set_times(path, attempt_id, started, finished):
    with sqlite3.connect(str(path)) as conn:
        conn.execute(
            "UPDATE quiz_attempts SET started_at = ?, finished_at = ? WHERE id = ?",
            (started, finished, attempt_id),
        )


# ---------------------------------------------------------------- attempts
def test_attempts_need_a_player(client):
    assert client.post("/api/quiz/attempts").status_code == 401
    r = client.post("/api/quiz/attempts/1/answers", json={"questionId": "x", "choice": 0})
    assert r.status_code == 401


def test_start_attempt_has_no_answers(client, temp_database):
    player(client)
    r = client.post("/api/quiz/attempts")
    d = r.json()
    assert d["count"] == 10 == len(d["questions"])
    assert len({q["id"] for q in d["questions"]}) == 10
    assert len({q["concept"] for q in d["questions"]}) == min(10, len(quiz.CONCEPTS))
    assert '"answer"' not in r.text and '"explanation"' not in r.text
    assert d["previousBest"] is None
    with sqlite3.connect(str(temp_database)) as conn:
        stored = conn.execute(
            "SELECT question_id FROM quiz_answers WHERE attempt_id = ? ORDER BY position", (d["attemptId"],)
        ).fetchall()
    assert [s[0] for s in stored] == [q["id"] for q in d["questions"]]


def test_answers_score_and_finish(client, temp_database):
    player(client)
    d = start(client)
    for i, q in enumerate(d["questions"]):
        good = quiz.BY_ID[q["id"]]["answer"]
        r = answer(client, d["attemptId"], q["id"], good if i % 2 == 0 else (good + 1) % 4).json()
        assert r["correct"] is (i % 2 == 0)
        assert r["answer"] == good and r["explanation"] and r["questionId"] == q["id"]
        if i < 9:
            assert r["finished"] is False and r["score"] is None
    assert r["finished"] is True and r["score"] == 5
    with sqlite3.connect(str(temp_database)) as conn:
        score, finished = conn.execute(
            "SELECT score, finished_at FROM quiz_attempts WHERE id = ?", (d["attemptId"],)
        ).fetchone()
    assert score == 5 and finished is not None


def test_answering_twice_is_409(client):
    player(client)
    d = start(client)
    q = d["questions"][0]
    good = quiz.BY_ID[q["id"]]["answer"]
    assert answer(client, d["attemptId"], q["id"], (good + 1) % 4).json()["correct"] is False
    r = answer(client, d["attemptId"], q["id"], good)
    assert r.status_code == 409
    # The first answer stays: finishing with all-correct for the rest gives 9.
    for q2 in d["questions"][1:]:
        last = answer(client, d["attemptId"], q2["id"], quiz.BY_ID[q2["id"]]["answer"])
    assert last.json()["score"] == 9
    # A finished attempt can't be scored again.
    assert answer(client, d["attemptId"], q["id"], good).status_code == 409


def test_question_not_in_attempt(client):
    player(client)
    d = start(client)
    inside = {q["id"] for q in d["questions"]}
    outside = next(q["id"] for q in quiz.QUESTIONS if q["id"] not in inside)
    assert answer(client, d["attemptId"], outside, 0).status_code == 400
    assert answer(client, d["attemptId"], "no-such-question", 0).status_code == 400


def test_other_players_attempt_is_404(make_client):
    alice, bob = make_client(), make_client()
    player(alice)
    player(bob)
    d = start(alice)
    q = d["questions"][0]
    assert answer(bob, d["attemptId"], q["id"], 0).status_code == 404
    assert answer(bob, 999999, q["id"], 0).status_code == 404
    # Bob's try changed nothing: Alice can still answer it.
    assert answer(alice, d["attemptId"], q["id"], 0).status_code == 200


def test_attempt_input_limits(client):
    player(client)
    d = start(client)
    qid = d["questions"][0]["id"]
    for path in ("0", "-1", "abc", str(2**63), "9" * 40, "1.5"):
        r = client.post("/api/quiz/attempts/{}/answers".format(path), json={"questionId": qid, "choice": 0})
        assert r.status_code == 422, path
    for body in ({"questionId": qid, "choice": 4}, {"questionId": "", "choice": 0},
                 {"questionId": "x" * 65, "choice": 0}, {"choice": 0}, {}):
        assert answer_raw(client, d["attemptId"], body).status_code == 422, body


def answer_raw(client, attempt_id, body):
    return client.post("/api/quiz/attempts/{}/answers".format(attempt_id), json=body)


def test_simultaneous_answers_save_one(client, make_client, temp_database):
    player(client)
    twin = make_client()
    twin.cookies.set(players.COOKIE_NAME, client.cookies.get(players.COOKIE_NAME))
    d = start(client)
    q = d["questions"][0]
    barrier = threading.Barrier(2)
    codes = []

    def go(c, choice):
        barrier.wait()
        codes.append(answer(c, d["attemptId"], q["id"], choice).status_code)

    threads = [threading.Thread(target=go, args=(c, i)) for i, c in enumerate((client, twin))]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert sorted(codes) == [200, 409]
    with sqlite3.connect(str(temp_database)) as conn:
        n = conn.execute(
            "SELECT COUNT(*) FROM quiz_answers WHERE attempt_id = ? AND choice IS NOT NULL", (d["attemptId"],)
        ).fetchone()[0]
    assert n == 1


def test_previous_best(client, temp_database):
    player(client)
    first, _ = finish(client, 6)
    set_times(temp_database, first, 1000, 1100)
    assert start(client)["previousBest"] == {"score": 6, "seconds": 100}


# ---------------------------------------------------------------- leaderboard
def test_leaderboard_empty_and_public(client):
    r = client.get("/api/leaderboard")
    assert r.status_code == 200 and r.json() == {"leaders": []}


def test_unfinished_attempts_never_appear(make_client):
    a = make_client()
    player(a)
    d = start(a)
    for q in d["questions"][:9]:
        answer(a, d["attemptId"], q["id"], quiz.BY_ID[q["id"]]["answer"])
    assert a.get("/api/leaderboard").json() == {"leaders": []}


def test_leaderboard_order_with_ties(make_client, temp_database):
    clients = [make_client() for _ in range(5)]
    names = [player(c) for c in clients]
    # (correct answers, started, finished) per player
    plan = [(8, 1000, 1300), (9, 1000, 1500), (8, 2000, 2200), (8, 900, 1100), (5, 0, 10)]
    for c, (right, started, finished) in zip(clients, plan):
        attempt_id, last = finish(c, right)
        assert last["score"] == right
        set_times(temp_database, attempt_id, started, finished)
    # Player 0 also has a worse attempt and an unfinished one; only the best counts.
    worse, _ = finish(clients[0], 2)
    set_times(temp_database, worse, 0, 5)
    start(clients[0])

    board = clients[0].get("/api/leaderboard").json()["leaders"]
    # 9 first; then the 8s by time (200s, 200s, 300s), the 200s tie broken by earlier finish.
    assert [b["nickname"] for b in board] == [names[1], names[3], names[2], names[0], names[4]]
    assert [b["rank"] for b in board] == [1, 2, 3, 4, 5]
    assert [(b["score"], b["seconds"]) for b in board] == [(9, 500), (8, 200), (8, 200), (8, 300), (5, 10)]
    assert [b["isMe"] for b in board] == [False, False, False, True, False]
    for b in board:
        assert set(b) == {"rank", "nickname", "score", "seconds", "isMe"}
    assert all(not b["isMe"] for b in make_client().get("/api/leaderboard").json()["leaders"])


def test_leaderboard_top_20(make_client):
    for _ in range(21):
        c = make_client()
        player(c)
        finish(c, 3)
    assert len(make_client().get("/api/leaderboard").json()["leaders"]) == 20


def test_leaderboard_hides_ids_and_tokens(client):
    player(client)
    token = client.cookies.get(players.COOKIE_NAME)
    finish(client, 10)
    text = client.get("/api/leaderboard").text
    assert token not in text and players.hash_token(token) not in text
    assert '"id"' not in text and "player_id" not in text
