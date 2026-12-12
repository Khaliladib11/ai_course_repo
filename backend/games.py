"""Games: /api/games/*

Every game follows the same contract:

- ``GET  /api/games/<game>`` returns ``{"levels": [...]}``. The levels must
  never contain the answers.
- ``POST /api/games/<game>/check`` takes ``level`` plus the answer and returns
  ``{"correct": bool, "explanation": "..."}`` plus any game-specific fields.
  A wrong answer's explanation is a hint, never the solution. An unknown level
  returns a 404.

How to add a game:

1. Add the level data as a module-level list of dicts. Keep the answers in
   keys listed in a ``*_SECRET`` tuple, and build the GET response with
   ``public_levels(levels, secret_keys)`` so they can't leak.
2. Add a Pydantic model for the check body. Use ``level: int = LEVEL_FIELD``
   and give every other field a limit.
3. Add the two endpoints on ``router``; look levels up with
   ``find_level(levels, n)``, which raises the 404.
4. Add tests in ``tests/test_games.py`` and document the endpoints in API.md.

This module must never import from ``main.py`` (circular import).
"""
import json
import random
import re
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from sqli_sim import FAKE_USERS, PASSWORD_FIELD_MAX, USERNAME_FIELD_MAX, simulate_vulnerable

router = APIRouter(prefix="/api/games", tags=["games"])

# Shared limit for the `level` field of every check body.
LEVEL_FIELD = Field(ge=1, le=100)


def find_level(levels: List[Dict[str, Any]], n: int) -> Dict[str, Any]:
    for lv in levels:
        if lv["level"] == n:
            return lv
    raise HTTPException(404, "Unknown level")


def public_levels(levels: List[Dict[str, Any]], secret_keys: Sequence[str]) -> Dict[str, Any]:
    return {"levels": [{k: v for k, v in lv.items() if k not in secret_keys} for lv in levels]}


# ---------------------------------------------------------------- Caesar Cracker
CAESAR_LEVELS = [
    {"level": 1, "ciphertext": "PHHW PH DW WKH OLEUDUB", "preview": True,
     "shift": 3},
    {"level": 2, "ciphertext": "YPGPC CPFDP ESP DLXP ALDDHZCO ZY EHZ DTEPD", "preview": True,
     "shift": 11},
    # Level 3 hides the live preview, so the player needs the frequency chart.
    {"level": 3, "ciphertext": "MAX XGXFR DGHPL MAX LRLMXF LH DXXI HGER MAX DXR LXVKXM", "preview": False,
     "shift": 19},
]
CAESAR_SECRET = ("shift",)


def caesar_shift(text: str, shift: int) -> str:
    return "".join(chr((ord(c) - 65 + shift) % 26 + 65) if "A" <= c <= "Z" else c for c in text)


class CaesarCheckIn(BaseModel):
    level: int = LEVEL_FIELD
    shift: int = Field(ge=0, le=25)


@router.get("/caesar")
def caesar_levels():
    return public_levels(CAESAR_LEVELS, CAESAR_SECRET)


@router.post("/caesar/check")
def caesar_check(body: CaesarCheckIn):
    lv = find_level(CAESAR_LEVELS, body.level)
    if body.shift == lv["shift"]:
        return {
            "correct": True,
            "explanation": f"Shifting every letter back by {lv['shift']} turns the ciphertext into English.",
            "plaintext": caesar_shift(lv["ciphertext"], -lv["shift"]),
        }
    return {
        "correct": False,
        "explanation": "Not readable yet. Find the most common letter in the ciphertext: it probably stands for E.",
    }


# ---------------------------------------------------------------- Break the Key
# The player is Eve: factor n to rebuild the private key and read the PIN.
RSA_LEVELS = [
    {"level": 1, "n": 33, "e": 17, "cipher": 28,
     "p": 3, "q": 11, "message": 7},
    {"level": 2, "n": 3233, "e": 257, "cipher": 1512,
     "p": 61, "q": 53, "message": 1234},
    {"level": 3, "n": 54173879, "e": 65537, "cipher": 51792537,
     "p": 7919, "q": 6841, "message": 20251234},
]
RSA_SECRET = ("p", "q", "message")


class RsaCheckIn(BaseModel):
    level: int = LEVEL_FIELD
    factor: int = Field(ge=2, le=100_000_000)


@router.get("/rsa")
def rsa_levels():
    return public_levels(RSA_LEVELS, RSA_SECRET)


@router.post("/rsa/check")
def rsa_check(body: RsaCheckIn):
    lv = find_level(RSA_LEVELS, body.level)
    n, f = lv["n"], body.factor
    if 1 < f < n and n % f == 0:
        phi = (lv["p"] - 1) * (lv["q"] - 1)
        d = pow(lv["e"], -1, phi)
        return {
            "correct": True,
            "explanation": f"{f} × {n // f} = {n}. With both primes you can compute φ(n), "
                           "then the private key d, and decrypt the PIN.",
            "p": lv["p"], "q": lv["q"], "phi": phi, "d": d,
            "message": pow(lv["cipher"], d, n),
        }
    if f >= n:
        hint = f"A factor of n must be smaller than n itself ({n})."
    else:
        hint = f"{n} ÷ {f} leaves a remainder of {n % f}, so {f} isn't a factor. Try another number."
    return {"correct": False, "explanation": hint}
# ---------------------------------------------------------------- Phish or Legit?
# Items live in phishing_items.json. Unlike the level games, each round is 10
# random items, and the check body names an item by `itemId` instead of `level`.
# `level` in the GET is only the item's position in this round, for GameShell.
PHISH_ITEMS: List[Dict[str, Any]] = json.loads(
    (Path(__file__).resolve().parent / "phishing_items.json").read_text(encoding="utf-8"))
PHISH_SECRET = ("isPhish", "clues", "summary")
PHISH_ROUND = 10


class PhishCheckIn(BaseModel):
    itemId: str = Field(min_length=1, max_length=40, pattern=r"^[a-z0-9-]+$")
    isPhish: bool


@router.get("/phish")
def phish_items():
    picked = [dict(item, level=i + 1) for i, item in enumerate(random.sample(PHISH_ITEMS, PHISH_ROUND))]
    return public_levels(picked, PHISH_SECRET)


@router.post("/phish/check")
def phish_check(body: PhishCheckIn):
    item = next((it for it in PHISH_ITEMS if it["id"] == body.itemId), None)
    if item is None:
        raise HTTPException(404, "Unknown item")
    correct = body.isPhish == item["isPhish"]
    verdict = "phishing" if item["isPhish"] else "legitimate"
    lead = f"Right: this one is {verdict}." if correct else f"Not quite: this one is {verdict}."
    return {
        "correct": correct,
        "isPhish": item["isPhish"],
        "clues": item["clues"],
        "explanation": f"{lead} {item['summary']}",
    }
# ---------------------------------------------------------------- SQL Injection Escape Room
# Simulated, never executed: every attempt goes through sqli_sim.
SQLI_LEVELS = [
    {"level": 1, "kind": "login", "goal": "Break the query: make the database report a syntax error.",
     "filter": False, "win": "syntax"},
    {"level": 2, "kind": "login", "goal": "Log in as admin without knowing the password.",
     "filter": False, "win": "admin"},
    {"level": 3, "kind": "login", "goal": "Make the login return every user in the table.",
     "filter": False, "win": "all"},
    {"level": 4, "kind": "login", "goal": "Return every user again. This time a filter rejects any input containing a digit or --.",
     "filter": True, "win": "all"},
    {"level": 5, "kind": "choice", "goal": "Choose the fix that actually stops SQL injection.", "filter": False,
     "choices": [
         {"id": "block_or", "label": "Block the word OR in the input"},
         {"id": "hide_errors", "label": "Hide database error messages"},
         {"id": "limit_length", "label": "Limit the input to 20 characters"},
         {"id": "parameterized", "label": "Use a parameterized query"},
     ],
     "answer": "parameterized"},
]
SQLI_SECRET = ("win", "answer")

SQLI_CHOICE_FEEDBACK = {
    "block_or": "Attackers don't need OR: commenting out the password check uses no OR at all, and a lone quote "
    "still breaks the query. Word filters chase payloads instead of removing the cause.",
    "hide_errors": "Hiding errors only makes the attack quieter. The comment trick and an always-true condition "
    "never cause an error at all, so they still work.",
    "limit_length": "Short payloads are plenty: every attack in this game fits in about a dozen characters, "
    "well under 20.",
    "parameterized": "The query shape is fixed before the input arrives, and the input travels separately as data. "
    "Quotes and dashes become plain characters to compare, so there is nothing left to inject.",
}
SQLI_NOT_UNDERSTOOD = "The simulator doesn't understand that one. Try a simpler condition."


def sqli_filter_blocks(text: str) -> bool:
    """Level 4's input filter: rejects any digit or a -- sequence."""
    return bool(re.search(r"[0-9]", text)) or "--" in text


class SqliCheckIn(BaseModel):
    level: int = LEVEL_FIELD
    username: Optional[str] = Field(default=None, max_length=USERNAME_FIELD_MAX)
    password: Optional[str] = Field(default=None, max_length=PASSWORD_FIELD_MAX)
    choice: Optional[str] = Field(default=None, pattern="^(block_or|hide_errors|limit_length|parameterized)$")


@router.get("/sqli")
def sqli_levels():
    return public_levels(SQLI_LEVELS, SQLI_SECRET)


def sqli_check_choice(lv: Dict[str, Any], choice: Optional[str]) -> Dict[str, Any]:
    if choice is None:
        raise HTTPException(400, "This level needs a choice")
    return {"correct": choice == lv["answer"], "explanation": SQLI_CHOICE_FEEDBACK[choice], "choice": choice}


def sqli_check_login(lv: Dict[str, Any], u: Optional[str], p: Optional[str]) -> Dict[str, Any]:
    if u is None or p is None:
        raise HTTPException(400, "This level needs a username and a password")
    if lv["filter"] and (sqli_filter_blocks(u) or sqli_filter_blocks(p)):
        return {
            "correct": False,
            "blocked": True,
            "explanation": "Blocked by the filter: your input contains a digit or --. Find a condition that is "
            "always true without them.",
            "segments": [],
            "users": [],
            "injected": False,
        }
    res, outcome, effective = simulate_vulnerable(u, p)
    users = [r["username"] for r in res["rows"]]
    injected = res["injected"]
    win = lv["win"]
    # An OR the simulator can't evaluate: the heuristics would misjudge it, so it never wins.
    unknown_or = injected and outcome != "tautology" and bool(re.search(r"\bor\b", effective, re.I))
    if win == "syntax":
        correct = outcome == "syntax"
    elif win == "admin":
        correct = injected and users == ["admin"] and not unknown_or
    else:
        correct = injected and len(users) == len(FAKE_USERS) and not unknown_or

    if correct:
        explanation = res["explanation"]
        if win == "admin":
            explanation += " You are logged in as admin without the password."
        elif lv["filter"]:
            explanation += (" The filter blocked digits and --, but there are endless ways to write an always-true "
                            "condition. Blocking bad input is a guessing game, not a fix.")
    elif unknown_or and win in ("admin", "all"):
        explanation = SQLI_NOT_UNDERSTOOD
    elif win == "syntax":
        explanation = ("No syntax error yet. A single quote ends a SQL string: what happens if your input "
                       "leaves one unmatched?")
    elif win == "admin" and not injected and users == ["admin"]:
        explanation = "That's the real password, so nothing was injected. Get in without it."
    elif win == "admin":
        explanation = ("Not in as admin yet. Close the username string, then make the database ignore the rest "
                       "of the query, including the password check.")
    else:
        explanation = ("Not every user yet. Close the string, then add a condition that is true for every row.")
    return {
        "correct": correct,
        "blocked": False,
        "explanation": explanation,
        "segments": res["segments"],
        "users": users,
        "injected": injected,
    }


@router.post("/sqli/check")
def sqli_check(body: SqliCheckIn):
    lv = find_level(SQLI_LEVELS, body.level)
    if lv["kind"] == "choice":
        return sqli_check_choice(lv, body.choice)
    return sqli_check_login(lv, body.username, body.password)
