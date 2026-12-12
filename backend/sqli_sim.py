"""SQL injection simulator, used by /api/sqli (main.py) and the SQL Injection
Escape Room game (games.py).

Nothing here ever runs SQL. The query is only built as text, then classified
character by character, and the outcome is decided by regex and heuristics over
the in-memory FAKE_USERS list.

This module must never import from ``main.py`` (circular import).
"""
import re
from typing import Any, Dict, List, Tuple

from pydantic import BaseModel, Field

FAKE_USERS = [
    {"id": 1, "username": "admin", "password": "S3cure!Admin", "role": "admin"},
    {"id": 2, "username": "alice", "password": "wonderland", "role": "user"},
    {"id": 3, "username": "bob", "password": "builder42", "role": "user"},
]

# Shared input limits, also used by the game's check body.
USERNAME_FIELD_MAX = 200
PASSWORD_FIELD_MAX = 200


class SqliIn(BaseModel):
    username: str = Field(max_length=USERNAME_FIELD_MAX)
    password: str = Field(max_length=PASSWORD_FIELD_MAX)
    mode: str = Field(pattern="^(vulnerable|safe)$")


def classify_query(parts: List[Dict[str, Any]]) -> List[Dict[str, str]]:
    """Walk the concatenated query char by char, tracking whether we're inside a
    string literal. User-supplied characters that land OUTSIDE a literal are
    being executed as SQL code: that's the injection."""
    chars = []
    for part in parts:
        chars += [(c, part["user"]) for c in part["text"]]
    out: List[Dict[str, str]] = []
    in_str, in_comment = False, False
    i = 0
    while i < len(chars):
        c, from_user = chars[i]
        if in_comment:
            kind = "comment"
        elif c == "'":
            kind = "injected" if from_user else "sql"
            in_str = not in_str
        elif in_str:
            kind = "data"
        elif c == "-" and i + 1 < len(chars) and chars[i + 1][0] == "-":
            in_comment = True
            kind = "comment"
        else:
            kind = "injected" if from_user else "sql"
        if out and out[-1]["type"] == kind:
            out[-1]["text"] += c
        else:
            out.append({"type": kind, "text": c})
        i += 1
    return out


def simulate_safe(u: str, p: str) -> Dict[str, Any]:
    rows = [x for x in FAKE_USERS if x["username"] == u and x["password"] == p]
    return {
        "query": "SELECT * FROM users WHERE username = ? AND password = ?",
        "segments": [
            {"type": "sql", "text": "SELECT * FROM users WHERE username = "},
            {"type": "param", "text": "?"},
            {"type": "sql", "text": " AND password = "},
            {"type": "param", "text": "?"},
        ],
        "params": [u, p],
        "rows": rows,
        "injected": False,
        "explanation": "The query shape is fixed before user input arrives. Input is sent "
        "separately as data, so quotes and dashes are just characters to compare.",
    }


def simulate_vulnerable(u: str, p: str) -> Tuple[Dict[str, Any], str, str]:
    """Returns (response, outcome, effective query). ``outcome`` is one of
    ``normal``, ``tautology``, ``comment``, ``syntax`` or ``noop``; the
    effective query is the text without the commented-out part."""
    parts = [
        {"text": "SELECT * FROM users WHERE username = '", "user": False},
        {"text": u, "user": True},
        {"text": "' AND password = '", "user": False},
        {"text": p, "user": True},
        {"text": "'", "user": False},
    ]
    query = "".join(x["text"] for x in parts)
    segments = classify_query(parts)
    injected = any(s["type"] == "injected" for s in segments)
    unbalanced = query.split("--")[0].count("'") % 2 == 1

    effective = "".join(s["text"] for s in segments if s["type"] != "comment")
    tautology = re.search(r"\bor\b\s*('?)(\w+)\1\s*=\s*\1\2\1", effective, re.I)
    if not injected:
        outcome = "normal"
        rows = [x for x in FAKE_USERS if x["username"] == u and x["password"] == p]
        explanation = "No quote escaped the string, so the input stayed as data."
    elif tautology:
        outcome = "tautology"
        rows = list(FAKE_USERS)
        explanation = f"{tautology.group(0).strip()} is always true, so the WHERE clause matches every row."
    elif any(s["type"] == "comment" for s in segments):
        outcome = "comment"
        m = re.match(r"SELECT \* FROM users WHERE username = '([^']*)'", effective)
        name = m.group(1) if m else ""
        rows = [x for x in FAKE_USERS if x["username"] == name]
        explanation = "'--' starts a SQL comment, so the password check was deleted from the query."
    elif unbalanced:
        outcome = "syntax"
        rows = []
        explanation = "Syntax error: the stray quote broke the query. Errors like this tell attackers the input reaches SQL."
    else:
        outcome = "noop"
        rows = []
        explanation = "Input escaped the string, but this payload didn't change which rows match."
    response = {"query": query, "segments": segments, "rows": rows, "injected": injected, "explanation": explanation}
    return response, outcome, effective


def simulate(body: SqliIn) -> Dict[str, Any]:
    """The /api/sqli response."""
    if body.mode == "safe":
        return simulate_safe(body.username, body.password)
    return simulate_vulnerable(body.username, body.password)[0]
