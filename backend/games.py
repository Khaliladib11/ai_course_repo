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
from typing import Any, Dict, List, Sequence

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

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
