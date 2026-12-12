"""SQLite storage for player data (stdlib sqlite3 only).

Concept endpoints stay stateless; only players and their progress live here.
Every query uses ? placeholders. Never build SQL from strings.

Usage in a router:

    from fastapi import Depends
    from db import get_db, transaction

    @router.get("/api/thing")
    def thing(conn: sqlite3.Connection = Depends(get_db)):
        rows = conn.execute("SELECT ... WHERE player_id = ?", (pid,)).fetchall()
        with transaction(conn):          # several writes, all or nothing
            conn.execute("INSERT ...", (...))
            conn.execute("UPDATE ...", (...))

Connections are in autocommit mode: a single statement is saved at once,
and `transaction(conn)` groups statements with BEGIN IMMEDIATE.
"""

import os
import re
import sqlite3
from contextlib import asynccontextmanager, contextmanager
from pathlib import Path
from typing import Iterator, List, Tuple

BACKEND_DIR = Path(__file__).resolve().parent
DEFAULT_PATH = BACKEND_DIR / "cyberlens.db"
MIGRATIONS_DIR = BACKEND_DIR / "migrations"
MIGRATION_NAME = re.compile(r"^(\d+)_[A-Za-z0-9_]+\.sql$")


def database_path() -> str:
    """Read at call time, so tests can point DATABASE_PATH at a temp file."""
    return os.environ.get("DATABASE_PATH") or str(DEFAULT_PATH)


def connect() -> sqlite3.Connection:
    # check_same_thread=False: FastAPI may open the connection in one worker
    # thread and run the endpoint in another. Each request gets its own
    # connection and never shares it, so this is safe.
    conn = sqlite3.connect(database_path(), check_same_thread=False, isolation_level=None)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    conn.execute("PRAGMA busy_timeout = 5000")
    conn.execute("PRAGMA journal_mode = WAL")
    return conn


def get_db() -> Iterator[sqlite3.Connection]:
    """FastAPI dependency: one connection per request, closed afterwards."""
    conn = connect()
    try:
        yield conn
    finally:
        conn.close()


@contextmanager
def transaction(conn: sqlite3.Connection) -> Iterator[sqlite3.Connection]:
    """BEGIN IMMEDIATE ... COMMIT, or ROLLBACK if the block raises."""
    conn.execute("BEGIN IMMEDIATE")
    try:
        yield conn
    except BaseException:
        conn.execute("ROLLBACK")
        raise
    conn.execute("COMMIT")


def list_migrations() -> List[Tuple[int, Path]]:
    found = []
    for path in MIGRATIONS_DIR.iterdir():
        m = MIGRATION_NAME.match(path.name)
        if m:
            found.append((int(m.group(1)), path))
    found.sort()
    return found


def migrate() -> int:
    """Run the migrations newer than PRAGMA user_version. Returns the new version."""
    conn = connect()
    try:
        version = conn.execute("PRAGMA user_version").fetchone()[0]
        for number, path in list_migrations():
            if number <= version:
                continue
            sql = path.read_text(encoding="utf-8")
            # PRAGMA can't take a ? placeholder; `number` is an int parsed by
            # MIGRATION_NAME from our own file name, never user input.
            script = "BEGIN;\n{}\nPRAGMA user_version = {:d};\nCOMMIT;".format(sql, number)
            try:
                conn.executescript(script)
            except Exception:
                if conn.in_transaction:
                    conn.execute("ROLLBACK")
                raise
            version = number
        return version
    finally:
        conn.close()


@asynccontextmanager
async def lifespan(app):
    """Pass to FastAPI(lifespan=...) so migrations run at startup."""
    migrate()
    yield
