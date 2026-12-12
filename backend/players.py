"""Anonymous players: a random cookie token and a generated nickname.

No passwords and no personal data. The cookie holds a random token; the
database stores only its SHA-256, so a leaked database can't be used to log in.

For other routers (tasks 15, 16):

    from players import current_player, require_player

    @router.get("/api/progress")
    def progress(player: sqlite3.Row = Depends(require_player),
                 conn: sqlite3.Connection = Depends(get_db)):
        ... player["id"] ...

`current_player` gives the row (id, nickname, created_at) or None;
`require_player` gives the row or answers 401. Both reuse the request's
`get_db` connection, so the endpoint and the dependency share it.
"""

import hashlib
import os
import secrets
import sqlite3
import time
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Request, Response

from db import get_db, transaction

router = APIRouter()

COOKIE_NAME = "cl_player"
COOKIE_MAX_AGE = 365 * 24 * 60 * 60  # one year, in seconds
MAX_TOKEN_LENGTH = 100  # token_urlsafe(32) is 43 characters; anything longer is junk

ADJECTIVES = [
    "Quiet", "Brave", "Clever", "Swift", "Calm", "Bright", "Lucky", "Gentle",
    "Bold", "Curious", "Happy", "Mighty", "Nimble", "Sly", "Witty", "Sunny",
]
ANIMALS = [
    "Otter", "Falcon", "Panda", "Fox", "Badger", "Heron", "Lynx", "Owl",
    "Tiger", "Koala", "Raven", "Gecko", "Wolf", "Dolphin", "Hedgehog", "Moose",
]


def hash_token(token: str) -> str:
    # A fast hash is fine here: the token is 256 random bits, not a password.
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def make_nickname() -> str:
    return "{} {} {}".format(
        secrets.choice(ADJECTIVES), secrets.choice(ANIMALS), secrets.randbelow(99) + 1
    )


def cookie_secure() -> bool:
    return os.environ.get("COOKIE_SECURE") == "1"


def _cookie_token(request: Request) -> Optional[str]:
    token = request.cookies.get(COOKIE_NAME)
    if not token or len(token) > MAX_TOKEN_LENGTH:
        return None
    return token


def current_player(
    request: Request, conn: sqlite3.Connection = Depends(get_db)
) -> Optional[sqlite3.Row]:
    """FastAPI dependency: the player for this request's cookie, or None."""
    token = _cookie_token(request)
    if token is None:
        return None
    return conn.execute(
        "SELECT id, nickname, created_at FROM players WHERE token_hash = ?",
        (hash_token(token),),
    ).fetchone()


def require_player(player: Optional[sqlite3.Row] = Depends(current_player)) -> sqlite3.Row:
    """FastAPI dependency: like current_player, but answers 401 without one."""
    if player is None:
        raise HTTPException(401, "Save your progress first to create a player")
    return player


def _set_cookie(response: Response, token: str) -> None:
    response.set_cookie(
        COOKIE_NAME,
        token,
        max_age=COOKIE_MAX_AGE,
        path="/",
        httponly=True,
        samesite="lax",
        secure=cookie_secure(),
    )


def _public(player: Optional[sqlite3.Row]) -> dict:
    # Only the nickname leaves the server: never the id or the token.
    return {"player": {"nickname": player["nickname"]} if player else None}


@router.get("/api/me")
def get_me(player: Optional[sqlite3.Row] = Depends(current_player)):
    return _public(player)


@router.post("/api/me")
def create_me(
    request: Request,
    response: Response,
    player: Optional[sqlite3.Row] = Depends(current_player),
    conn: sqlite3.Connection = Depends(get_db),
):
    if player is not None:
        # Already a player: refresh the cookie so it lasts another year.
        _set_cookie(response, _cookie_token(request))
        return _public(player)
    token = secrets.token_urlsafe(32)
    nickname = make_nickname()
    with transaction(conn):
        conn.execute(
            "INSERT INTO players (token_hash, nickname, created_at) VALUES (?, ?, ?)",
            (hash_token(token), nickname, int(time.time())),
        )
    _set_cookie(response, token)
    return {"player": {"nickname": nickname}}


@router.delete("/api/me")
def delete_me(
    response: Response,
    player: Optional[sqlite3.Row] = Depends(current_player),
    conn: sqlite3.Connection = Depends(get_db),
):
    if player is not None:
        # ON DELETE CASCADE removes progress, game results and quiz data too.
        with transaction(conn):
            conn.execute("DELETE FROM players WHERE id = ?", (player["id"],))
    response.delete_cookie(
        COOKIE_NAME, path="/", httponly=True, samesite="lax", secure=cookie_secure()
    )
    return {"player": None}


LEADERBOARD_SIZE = 20


@router.get("/api/leaderboard")
def leaderboard(
    player: Optional[sqlite3.Row] = Depends(current_player),
    conn: sqlite3.Connection = Depends(get_db),
):
    """Top players by their best finished quiz attempt (task 16).

    Order: highest score, then shortest time, then earliest finish. Unfinished
    attempts have no score and never count. Only nicknames leave the server."""
    rows = conn.execute(
        "WITH ranked AS ("
        "  SELECT player_id, score, finished_at - started_at AS seconds, finished_at,"
        "    ROW_NUMBER() OVER (PARTITION BY player_id"
        "      ORDER BY score DESC, finished_at - started_at ASC, finished_at ASC, id ASC) AS n"
        "  FROM quiz_attempts WHERE finished_at IS NOT NULL AND score IS NOT NULL"
        ")"
        " SELECT p.id, p.nickname, r.score, r.seconds FROM ranked r"
        " JOIN players p ON p.id = r.player_id WHERE r.n = 1"
        " ORDER BY r.score DESC, r.seconds ASC, r.finished_at ASC, p.id ASC LIMIT ?",
        (LEADERBOARD_SIZE,),
    ).fetchall()
    me = player["id"] if player else None
    return {
        "leaders": [
            {
                "rank": i + 1,
                "nickname": r["nickname"],
                "score": r["score"],
                "seconds": r["seconds"],
                "isMe": r["id"] == me,
            }
            for i, r in enumerate(rows)
        ]
    }
