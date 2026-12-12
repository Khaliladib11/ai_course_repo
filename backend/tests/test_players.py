import sqlite3
from pathlib import Path

import pytest

import db
import players

BACKEND_DIR = Path(__file__).resolve().parent.parent
TABLES = ["players", "concept_progress", "game_results", "quiz_attempts", "quiz_answers"]


def raw(path):
    conn = sqlite3.connect(str(path))
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def count(path, table):
    with raw(path) as conn:
        # Table names come from the fixed TABLES list above, not from input.
        return conn.execute("SELECT COUNT(*) FROM " + table).fetchone()[0]


def token_of(client):
    return client.cookies.get(players.COOKIE_NAME)


# ------------------------------------------------------------ migrations
def test_migrations_create_tables(client, temp_database):
    with raw(temp_database) as conn:
        names = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type = 'table'")}
        version = conn.execute("PRAGMA user_version").fetchone()[0]
    assert set(TABLES) <= names
    assert version == db.list_migrations()[-1][0]


def test_migrations_twice_change_nothing(temp_database):
    first = db.migrate()
    with raw(temp_database) as conn:
        schema = conn.execute("SELECT sql FROM sqlite_master ORDER BY name").fetchall()
    assert db.migrate() == first
    with raw(temp_database) as conn:
        assert conn.execute("SELECT sql FROM sqlite_master ORDER BY name").fetchall() == schema


def test_migration_numbers_are_unique():
    numbers = [n for n, _ in db.list_migrations()]
    assert numbers and len(numbers) == len(set(numbers))


def test_failed_migration_rolls_back(temp_database, tmp_path, monkeypatch):
    db.migrate()
    bad = tmp_path / "migrations"
    bad.mkdir()
    for _, path in db.list_migrations():
        (bad / path.name).write_text(path.read_text())
    (bad / "999_broken.sql").write_text("CREATE TABLE extra (x INTEGER);\nTHIS IS NOT SQL;")
    monkeypatch.setattr(db, "MIGRATIONS_DIR", bad)
    with pytest.raises(sqlite3.Error):
        db.migrate()
    with raw(temp_database) as conn:
        assert conn.execute("PRAGMA user_version").fetchone()[0] == 1
        assert conn.execute("SELECT name FROM sqlite_master WHERE name = 'extra'").fetchone() is None


def test_connection_pragmas(temp_database):
    db.migrate()
    conn = db.connect()
    try:
        assert conn.execute("PRAGMA foreign_keys").fetchone()[0] == 1
        assert conn.execute("PRAGMA busy_timeout").fetchone()[0] == 5000
        assert conn.execute("PRAGMA journal_mode").fetchone()[0] == "wal"
    finally:
        conn.close()


def test_tests_never_touch_the_real_database(client, temp_database):
    client.post("/api/me")
    assert temp_database.exists()
    assert db.database_path() == str(temp_database)
    assert not (BACKEND_DIR / "cyberlens.db").exists()


# ------------------------------------------------------------ /api/me
def test_no_player_by_default(client):
    assert client.get("/api/me").json() == {"player": None}


def test_create_player_sets_cookie(client):
    r = client.post("/api/me")
    assert r.status_code == 200
    nickname = r.json()["player"]["nickname"]
    adjective, animal, number = nickname.split(" ")
    assert adjective in players.ADJECTIVES and animal in players.ANIMALS
    assert 1 <= int(number) <= 99

    cookie = r.headers["set-cookie"]
    assert cookie.startswith(players.COOKIE_NAME + "=")
    lower = cookie.lower()
    assert "httponly" in lower and "samesite=lax" in lower and "path=/" in lower
    assert "max-age=31536000" in lower
    assert "secure" not in lower
    assert client.get("/api/me").json() == {"player": {"nickname": nickname}}


def test_cookie_secure_when_configured(client, monkeypatch):
    monkeypatch.setenv("COOKIE_SECURE", "1")
    r = client.post("/api/me")
    assert "secure" in r.headers["set-cookie"].lower()


def test_post_twice_returns_same_player(client, temp_database):
    a = client.post("/api/me").json()
    b = client.post("/api/me").json()
    assert a == b
    assert count(temp_database, "players") == 1


def test_raw_token_never_stored_or_returned(client, temp_database):
    r = client.post("/api/me")
    token = token_of(client)
    assert token and len(token) >= 43
    assert token not in r.text
    assert token not in client.get("/api/me").text
    with raw(temp_database) as conn:
        rows = conn.execute("SELECT * FROM players").fetchall()
    assert len(rows) == 1
    assert token not in repr(rows)
    assert rows[0][1] == players.hash_token(token)
    # The SQLite files (including the WAL) never contain the raw token either.
    for path in temp_database.parent.iterdir():
        assert token.encode() not in path.read_bytes()


def test_response_never_contains_player_id(client):
    body = client.post("/api/me").json()
    assert set(body["player"]) == {"nickname"}


def test_unknown_or_junk_cookie_is_no_player(client):
    for value in ("nope", "x" * 5000, "' OR 1=1 --"):
        client.cookies.set(players.COOKIE_NAME, value)
        r = client.get("/api/me")
        assert r.status_code == 200 and r.json() == {"player": None}, value
    client.cookies.clear()


def test_junk_cookie_on_post_creates_new_player(client):
    client.cookies.set(players.COOKIE_NAME, "x" * 5000)
    r = client.post("/api/me")
    assert r.status_code == 200 and r.json()["player"]
    new = r.headers["set-cookie"].split(";")[0].split("=", 1)[1]
    assert new and new != "x" * 5000


def test_players_are_separate(make_client):
    a, b = make_client(), make_client()
    na = a.post("/api/me").json()["player"]["nickname"]
    assert b.get("/api/me").json() == {"player": None}
    b.post("/api/me")
    assert a.get("/api/me").json()["player"]["nickname"] == na
    assert token_of(a) != token_of(b)


# ------------------------------------------------------------ DELETE /api/me
def seed_everything(path, player_id):
    with raw(path) as conn:
        conn.execute("INSERT INTO concept_progress VALUES (?, ?, ?)", (player_id, "hash", 1))
        conn.execute("INSERT INTO game_results VALUES (?, ?, ?, ?)", (player_id, "caesar", 1, 42))
        cur = conn.execute(
            "INSERT INTO quiz_attempts (player_id, started_at, finished_at, score) VALUES (?, ?, ?, ?)",
            (player_id, 1, 2, 7),
        )
        conn.execute("INSERT INTO quiz_answers VALUES (?, ?, ?, ?, ?)", (cur.lastrowid, 0, "q1", 2, 1))


def player_id(path, client):
    with raw(path) as conn:
        return conn.execute(
            "SELECT id FROM players WHERE token_hash = ?", (players.hash_token(token_of(client)),)
        ).fetchone()[0]


def test_delete_removes_rows_from_every_table(make_client, temp_database):
    a, b = make_client(), make_client()
    a.post("/api/me")
    b.post("/api/me")
    seed_everything(temp_database, player_id(temp_database, a))
    seed_everything(temp_database, player_id(temp_database, b))

    r = a.delete("/api/me")
    assert r.status_code == 200 and r.json() == {"player": None}
    assert 'max-age=0' in r.headers["set-cookie"].lower()
    assert a.get("/api/me").json() == {"player": None}

    # Only b's rows are left, one in each table.
    for table in TABLES:
        assert count(temp_database, table) == 1, table
    assert b.get("/api/me").json()["player"] is not None


def test_delete_with_old_cookie_finds_nothing(client):
    client.post("/api/me")
    token = token_of(client)
    client.delete("/api/me")
    client.cookies.clear()
    client.cookies.set(players.COOKIE_NAME, token)
    assert client.get("/api/me").json() == {"player": None}


def test_delete_without_player_is_harmless(client):
    r = client.delete("/api/me")
    assert r.status_code == 200 and r.json() == {"player": None}


# ------------------------------------------------------------ dependencies for later tasks
def test_require_player_dependency(client):
    from fastapi import Depends, FastAPI
    from fastapi.testclient import TestClient

    app = FastAPI()
    app.include_router(players.router)

    @app.get("/whoami")
    def whoami(player=Depends(players.require_player)):
        return {"nickname": player["nickname"]}

    with TestClient(app) as c:
        r = c.get("/whoami")
        assert r.status_code == 401
        nickname = c.post("/api/me").json()["player"]["nickname"]
        assert c.get("/whoami").json() == {"nickname": nickname}


def test_transaction_rolls_back_on_error(client, temp_database):
    conn = db.connect()
    try:
        with pytest.raises(RuntimeError):
            with db.transaction(conn):
                conn.execute(
                    "INSERT INTO players (token_hash, nickname, created_at) VALUES (?, ?, ?)",
                    ("h", "n", 1),
                )
                raise RuntimeError("boom")
    finally:
        conn.close()
    assert count(temp_database, "players") == 0
