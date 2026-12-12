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
from pathlib import Path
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
