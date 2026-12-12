"""CyberLens backend: small, stateless endpoints that compute the real thing
(hashes, ciphers, RSA, Diffie-Hellman, JWT...) so the frontend can visualize it.
Concept endpoints use no database: everything lives in memory for the duration
of a request. Only player data is stored (db.py, players.py)."""

import base64
import hashlib
import hmac
import html
import json
import math
import re
import secrets
import time
from typing import Any, Dict, List, Optional

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

import db
import players
from games import router as games_router
from quiz import router as quiz_router

app = FastAPI(title="CyberLens API", lifespan=db.lifespan)


@app.exception_handler(UnicodeEncodeError)
def bad_text(request, exc):
    # JSON can carry a lone surrogate like "\ud800": Pydantic accepts it as a
    # str, but it can't be encoded to UTF-8. Answer 400 instead of a 500.
    from fastapi.responses import JSONResponse
    return JSONResponse({"detail": "The text contains an invalid character"}, status_code=400)


def reject_constant(name: str):
    # json.loads accepts NaN and Infinity, which aren't valid JSON and can't be
    # sent back in a response.
    raise ValueError(f"{name} is not valid JSON")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(games_router)
app.include_router(players.router)
app.include_router(quiz_router)


def to_bits(hex_str: str) -> str:
    return bin(int(hex_str, 16))[2:].zfill(len(hex_str) * 4)


# ---------------------------------------------------------------- hashing
class HashIn(BaseModel):
    text: str = Field(max_length=2000)
    compare: str = Field(default="", max_length=2000)


@app.post("/api/hash")
def hash_text(body: HashIn):
    def digests(t: str) -> Dict[str, str]:
        b = t.encode()
        return {
            "md5": hashlib.md5(b).hexdigest(),
            "sha1": hashlib.sha1(b).hexdigest(),
            "sha256": hashlib.sha256(b).hexdigest(),
        }

    a, b = digests(body.text), digests(body.compare)
    bits_a, bits_b = to_bits(a["sha256"]), to_bits(b["sha256"])
    diff = [x != y for x, y in zip(bits_a, bits_b)]
    salted = []
    for _ in range(2):
        salt = secrets.token_hex(4)
        salted.append({"salt": salt, "hash": hashlib.sha256((salt + body.text).encode()).hexdigest()})
    return {
        "a": a,
        "b": b,
        "bitsA": bits_a,
        "bitsB": bits_b,
        "diff": diff,
        "changedBits": sum(diff),
        "salted": salted,
    }


# ---------------------------------------------------------------- symmetric
class CaesarIn(BaseModel):
    text: str = Field(max_length=500)
    shift: int = Field(ge=0, le=25)


@app.post("/api/caesar")
def caesar(body: CaesarIn):
    alphabet = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
    shifted = alphabet[body.shift:] + alphabet[: body.shift]
    out = []
    for ch in body.text:
        if ch.upper() in alphabet:
            c = shifted[alphabet.index(ch.upper())]
            out.append(c if ch.isupper() else c.lower())
        else:
            out.append(ch)
    cipher = "".join(out)
    # Frequency analysis: why Caesar is easy to break.
    letters = [c for c in cipher.upper() if c in alphabet]
    freq = {c: letters.count(c) for c in alphabet}
    return {"plain": alphabet, "shifted": shifted, "result": cipher, "frequency": freq}


class XorIn(BaseModel):
    text: str = Field(max_length=40)
    key: str = Field(min_length=1, max_length=40)


def show_byte(b: int) -> str:
    """A printable ASCII byte as itself, anything else as \\xNN."""
    return chr(b) if 0x20 <= b < 0x7F else f"\\x{b:02X}"


@app.post("/api/xor")
def xor(body: XorIn):
    # XOR works on bytes, so encode first: a non-ASCII character becomes 2-4 rows.
    text, key = body.text.encode("utf-8"), body.key.encode("utf-8")
    rows = []
    for i, ch in enumerate(text):
        k = key[i % len(key)]
        x = ch ^ k
        rows.append(
            {
                "char": show_byte(ch),
                "keyChar": show_byte(k),
                "charBits": format(ch, "08b"),
                "keyBits": format(k, "08b"),
                "xorBits": format(x, "08b"),
                "hex": format(x, "02x"),
                "back": show_byte(x ^ k),
            }
        )
    return {"rows": rows, "cipherHex": "".join(r["hex"] for r in rows)}


# ---------------------------------------------------------------- RSA
def is_prime(n: int) -> bool:
    if n < 2:
        return False
    for i in range(2, int(math.isqrt(n)) + 1):
        if n % i == 0:
            return False
    return True


class RsaIn(BaseModel):
    p: int = Field(ge=2, le=10000)
    q: int = Field(ge=2, le=10000)
    message: int = Field(ge=0)


@app.post("/api/rsa")
def rsa(body: RsaIn):
    p, q, m = body.p, body.q, body.message
    if not (is_prime(p) and is_prime(q)):
        raise HTTPException(400, "p and q must both be prime")
    if p == q:
        raise HTTPException(400, "p and q must be different primes")
    n, phi = p * q, (p - 1) * (q - 1)
    if m >= n:
        raise HTTPException(400, f"message must be smaller than n = {n}")
    e = next((c for c in (65537, 257, 17, 5, 3) if c < phi and math.gcd(c, phi) == 1), None)
    if e is None:
        e = next((c for c in range(3, phi, 2) if math.gcd(c, phi) == 1), None)
    if e is None:
        # Only p, q = 2, 3 gets here: phi = 2 leaves no odd e with 1 < e < phi.
        raise HTTPException(400, "These primes are too small: no valid public exponent exists")
    d = pow(e, -1, phi)
    c = pow(m, e, n)
    return {
        "n": n,
        "phi": phi,
        "e": e,
        "d": d,
        "cipher": c,
        "decrypted": pow(c, d, n),
        "signature": pow(m, d, n),
        "signatureCheck": pow(pow(m, d, n), e, n),
        "steps": [
            {"title": "Pick two secret primes", "math": f"p = {p}, q = {q}"},
            {"title": "Public modulus", "math": f"n = p × q = {n}"},
            {"title": "Euler's totient", "math": f"φ(n) = (p−1)(q−1) = {phi}"},
            {"title": "Public exponent", "math": f"e = {e}   (gcd(e, φ) = 1)"},
            {"title": "Private exponent", "math": f"d = e⁻¹ mod φ = {d}   (e·d mod φ = {(e * d) % phi})"},
            {"title": "Encrypt with PUBLIC key", "math": f"c = mᵉ mod n = {m}^{e} mod {n} = {c}"},
            {"title": "Decrypt with PRIVATE key", "math": f"m = cᵈ mod n = {c}^{d} mod {n} = {pow(c, d, n)}"},
        ],
    }


# ---------------------------------------------------------------- Diffie-Hellman
class DhIn(BaseModel):
    p: int = Field(ge=5, le=100000)
    g: int = Field(ge=2, le=1000)
    a: int = Field(ge=1, le=10000)
    b: int = Field(ge=1, le=10000)


@app.post("/api/dh")
def diffie_hellman(body: DhIn):
    if not is_prime(body.p):
        raise HTTPException(400, "p must be prime")
    A = pow(body.g, body.a, body.p)
    B = pow(body.g, body.b, body.p)
    return {
        "A": A,
        "B": B,
        "aliceSecret": pow(B, body.a, body.p),
        "bobSecret": pow(A, body.b, body.p),
    }


# ---------------------------------------------------------------- passwords
COMMON = {
    "123456", "password", "123456789", "12345678", "qwerty", "abc123", "111111",
    "password1", "iloveyou", "admin", "welcome", "letmein", "monkey", "dragon",
    "football", "sunshine", "princess", "qwerty123", "000000", "passw0rd",
}


class PasswordIn(BaseModel):
    password: str = Field(max_length=128)


@app.post("/api/password")
def password_strength(body: PasswordIn):
    pw = body.password
    pools = [
        ("lowercase a-z", r"[a-z]", 26),
        ("uppercase A-Z", r"[A-Z]", 26),
        ("digits 0-9", r"[0-9]", 10),
        ("symbols", r"[^a-zA-Z0-9]", 33),
    ]
    used = [{"name": n, "size": s, "used": bool(re.search(rx, pw))} for n, rx, s in pools]
    charset = sum(p["size"] for p in used if p["used"])
    entropy = len(pw) * math.log2(charset) if charset else 0.0
    is_common = pw.lower() in COMMON
    if is_common:
        entropy = min(entropy, 5.0)
    if re.search(r"(.)\1\1", pw):
        entropy *= 0.8
    guesses = 2 ** entropy / 2  # on average the attacker finds it halfway through
    attackers = [
        {"name": "Online login (rate limited)", "rate": 10},
        {"name": "Laptop GPU, fast hash", "rate": 1e9},
        {"name": "GPU cluster, fast hash", "rate": 1e12},
        {"name": "GPU cluster, bcrypt", "rate": 1e5},
    ]
    for a in attackers:
        a["seconds"] = guesses / a["rate"]
    score = 0 if is_common else min(4, int(entropy // 20))
    return {
        "length": len(pw),
        "pools": used,
        "charset": charset,
        "entropy": round(entropy, 1),
        "isCommon": is_common,
        "score": score,
        "attackers": attackers,
    }


# ---------------------------------------------------------------- key stretching
class KdfIn(BaseModel):
    password: str = Field(min_length=1, max_length=64)
    # 1,000,000 PBKDF2-SHA256 rounds take well under a second, which keeps one
    # request cheap enough that nobody can tie up the server with it.
    iterations: int = Field(ge=1, le=1_000_000)
    salt: Optional[str] = Field(default=None, max_length=64)


ATTACKERS_PER_SEC = [
    ("Laptop GPU", 1e9),
    ("Single high-end GPU", 1e10),
    ("GPU cluster", 1e12),
]


@app.post("/api/kdf")
def kdf(body: KdfIn):
    if body.salt is None:
        salt = secrets.token_bytes(16)
    else:
        try:
            salt = bytes.fromhex(body.salt)
        except ValueError:
            raise HTTPException(400, "salt must be a hex string, like 9f3a0c")
        if not salt:
            raise HTTPException(400, "salt must be a hex string, like 9f3a0c")
    pw = body.password.encode()

    # One SHA-256 is too quick to time on its own, so time 1,000 and divide.
    reps = 1000
    start = time.perf_counter()
    for _ in range(reps):
        fast = hashlib.sha256(salt + pw).hexdigest()
    fast_ms = (time.perf_counter() - start) * 1000 / reps

    start = time.perf_counter()
    slow = hashlib.pbkdf2_hmac("sha256", pw, salt, body.iterations).hex()
    slow_ms = (time.perf_counter() - start) * 1000

    return {
        "salt": salt.hex(),
        "sha256": {"hash": fast, "ms": round(fast_ms, 6)},
        "pbkdf2": {"hash": slow, "iterations": body.iterations, "ms": round(slow_ms, 3)},
        "slowdown": round(slow_ms / fast_ms) if fast_ms else body.iterations,
        # Each PBKDF2 round costs about one fast hash, so an attacker's guess
        # rate drops by the iteration count.
        "attacker": [
            {"name": n, "guessesPerSecFast": r, "guessesPerSecSlow": r / body.iterations}
            for n, r in ATTACKERS_PER_SEC
        ],
    }


# ---------------------------------------------------------------- two-factor codes (TOTP)
class TotpIn(BaseModel):
    # Spaces are ignored, so the raw string may be a bit longer than the
    # 64 Base32 characters allowed after they are removed.
    secret: str = Field(min_length=1, max_length=128)
    # Unix time; None means now. 4102444800 is 2100-01-01.
    at: Optional[int] = Field(default=None, ge=0, le=4102444800)


TOTP_STEP = 30
TOTP_BAD_SECRET = "secret must be Base32 (letters A-Z and digits 2-7), 16 to 64 characters"


def totp_code(key: bytes, counter: int) -> Dict[str, Any]:
    """RFC 6238 / RFC 4226: HMAC-SHA1 over the counter, then dynamic truncation."""
    mac = hmac.new(key, counter.to_bytes(8, "big"), hashlib.sha1).digest()
    offset = mac[-1] & 0x0F
    chunk = mac[offset:offset + 4]
    code = (int.from_bytes(chunk, "big") & 0x7FFFFFFF) % 1_000_000
    return {"hmac": mac.hex(), "offset": offset, "slice": chunk.hex(), "code": f"{code:06d}"}


@app.post("/api/totp")
def totp(body: TotpIn):
    secret = re.sub(r"\s+", "", body.secret).upper().rstrip("=")
    if not 16 <= len(secret) <= 64:
        raise HTTPException(400, TOTP_BAD_SECRET)
    try:
        key = base64.b32decode(secret + "=" * (-len(secret) % 8))
    except ValueError:  # binascii.Error, or non-ASCII characters
        raise HTTPException(400, TOTP_BAD_SECRET)

    at = int(time.time()) if body.at is None else body.at
    counter = at // TOTP_STEP
    result = totp_code(key, counter)
    return {
        "code": result["code"],
        "counter": counter,
        "secondsLeft": TOTP_STEP - at % TOTP_STEP,
        "hmac": result["hmac"],
        "offset": result["offset"],
        "slice": result["slice"],
        # The previous, current and next steps: a server usually accepts all three.
        "window": [
            {"counter": c, "code": totp_code(key, c)["code"]}
            for c in (counter - 1, counter, counter + 1)
            if c >= 0
        ],
    }


# ---------------------------------------------------------------- SQL injection
FAKE_USERS = [
    {"id": 1, "username": "admin", "password": "S3cure!Admin", "role": "admin"},
    {"id": 2, "username": "alice", "password": "wonderland", "role": "user"},
    {"id": 3, "username": "bob", "password": "builder42", "role": "user"},
]


class SqliIn(BaseModel):
    username: str = Field(max_length=200)
    password: str = Field(max_length=200)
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


@app.post("/api/sqli")
def sqli(body: SqliIn):
    u, p = body.username, body.password
    if body.mode == "safe":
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
        rows = [x for x in FAKE_USERS if x["username"] == u and x["password"] == p]
        explanation = "No quote escaped the string, so the input stayed as data."
    elif tautology:
        rows = list(FAKE_USERS)
        explanation = f"{tautology.group(0).strip()} is always true, so the WHERE clause matches every row."
    elif any(s["type"] == "comment" for s in segments):
        m = re.match(r"SELECT \* FROM users WHERE username = '([^']*)'", effective)
        name = m.group(1) if m else ""
        rows = [x for x in FAKE_USERS if x["username"] == name]
        explanation = "'--' starts a SQL comment, so the password check was deleted from the query."
    elif unbalanced:
        rows = []
        explanation = "Syntax error: the stray quote broke the query. Errors like this tell attackers the input reaches SQL."
    else:
        rows = []
        explanation = "Input escaped the string, but this payload didn't change which rows match."
    return {"query": query, "segments": segments, "rows": rows, "injected": injected, "explanation": explanation}


# ---------------------------------------------------------------- XSS
class XssIn(BaseModel):
    comment: str = Field(max_length=500)


@app.post("/api/xss")
def xss(body: XssIn):
    c = body.comment
    findings = []
    checks = [
        (r"<\s*script", "<script> tag: runs JavaScript directly"),
        (r"\bon\w+\s*=", "Event handler attribute (onerror, onload, onclick…) runs JavaScript"),
        (r"javascript\s*:", "javascript: URL runs code when clicked"),
        (r"<\s*(iframe|object|embed)", "Embeds another document or plugin"),
        (r"<\s*\w+", "HTML tag: the browser will parse it as markup"),
    ]
    for rx, label in checks:
        if re.search(rx, c, re.I):
            findings.append(label)
    return {
        "unsafeHtml": f"<div class=\"comment\">{c}</div>",
        "escapedHtml": f"<div class=\"comment\">{html.escape(c)}</div>",
        "escapedText": html.escape(c),
        "findings": findings,
    }


# ---------------------------------------------------------------- CSRF
# Simulated: nothing is sent anywhere. A victim logged in to bank.example
# clicks a button on evil.example that navigates to the bank's transfer URL.
class CsrfIn(BaseModel):
    method: str = Field(pattern="^(GET|POST)$")
    sameSite: str = Field(pattern="^(none|lax|strict)$")
    csrfToken: bool


SAMESITE_RULES = {
    "none": "SameSite=None: the browser attaches the cookie to every request, whichever site starts it.",
    "lax": "SameSite=Lax: the cookie goes with top-level GET navigations from other sites, but not with cross-site POSTs.",
    "strict": "SameSite=Strict: the cookie never goes with a request that another site starts.",
}


@app.post("/api/csrf")
def csrf(body: CsrfIn):
    m, ss = body.method, body.sameSite
    cookie_sent = ss == "none" or (ss == "lax" and m == "GET")

    if m == "GET":
        lines = ["GET /transfer?to=evil&amount=500 HTTP/1.1", "Host: bank.example", "Referer: https://evil.example/"]
    else:
        lines = [
            "POST /transfer HTTP/1.1",
            "Host: bank.example",
            "Origin: https://evil.example",
            "Content-Type: application/x-www-form-urlencoded",
        ]
    if cookie_sent:
        lines.append("Cookie: session=victim-session-id")
    request = "\n".join(lines) + "\n\n"
    if m == "POST":
        request += "to=evil&amount=500"

    trap = (
        "a link that sends your browser to bank.example/transfer?to=evil&amount=500"
        if m == "GET"
        else "a hidden form that POSTs to=evil&amount=500 to bank.example/transfer"
    )
    steps = [
        {"title": "You click \"Claim your prize\"", "detail": f"evil.example's button is {trap}."},
        {
            "title": "The browser decides on the cookie",
            "detail": SAMESITE_RULES[ss] + (" So it attaches your bank session cookie." if cookie_sent else " So no cookie is attached."),
        },
    ]

    if not cookie_sent:
        status, worked = 401, False
        steps.append({"title": "The bank checks the login", "detail": "No session cookie: the bank doesn't know who you are and answers 401."})
        explanation = "The bank doesn't know who you are, so the forged request is refused. SameSite kept your cookie at home."
    elif body.csrfToken:
        status, worked = 403, False
        steps.append({"title": "The bank checks the login", "detail": "The session cookie is valid, so the bank thinks it's you."})
        steps.append({
            "title": "The bank checks the CSRF token",
            "detail": "Real forms on bank.example carry a secret token. evil.example can't read it, so the forged request has none: 403.",
        })
        explanation = "The forged request has no valid token, so the bank refuses it even though your cookie came along."
    else:
        status, worked = 200, True
        steps.append({"title": "The bank checks the login", "detail": "The session cookie is valid, so the bank thinks it's you."})
        steps.append({"title": "No token check", "detail": "Nothing proves the request came from the bank's own page, so the transfer goes through: 200."})
        explanation = "The browser attached your cookie automatically, and the bank couldn't tell the request came from evil.example. 500 transferred."

    return {
        "cookieSent": cookie_sent,
        "status": status,
        "attackWorked": worked,
        "request": request,
        "steps": steps,
        "explanation": explanation,
    }


# ---------------------------------------------------------------- JWT
def b64url(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode()


def b64url_decode(s: str) -> bytes:
    return base64.urlsafe_b64decode(s + "=" * (-len(s) % 4))


class JwtSignIn(BaseModel):
    payload: Dict[str, Any]
    secret: str = Field(min_length=1, max_length=200)


@app.post("/api/jwt/sign")
def jwt_sign(body: JwtSignIn):
    header = {"alg": "HS256", "typ": "JWT"}
    h = b64url(json.dumps(header, separators=(",", ":")).encode())
    try:
        p = b64url(json.dumps(body.payload, separators=(",", ":"), allow_nan=False).encode())
    except ValueError:
        raise HTTPException(400, "The payload can't contain NaN or Infinity")
    sig = b64url(hmac.new(body.secret.encode(), f"{h}.{p}".encode(), hashlib.sha256).digest())
    return {"token": f"{h}.{p}.{sig}", "header": header, "payload": body.payload}


class JwtVerifyIn(BaseModel):
    token: str = Field(max_length=5000)
    secret: str = Field(min_length=1, max_length=200)


@app.post("/api/jwt/verify")
def jwt_verify(body: JwtVerifyIn):
    parts = body.token.strip().split(".")
    if len(parts) != 3:
        raise HTTPException(400, "A JWT has exactly three dot-separated parts")
    h, p, sig = parts
    try:
        header = json.loads(b64url_decode(h), parse_constant=reject_constant)
        payload = json.loads(b64url_decode(p), parse_constant=reject_constant)
    except Exception:
        raise HTTPException(400, "Header or payload is not valid base64url JSON")
    expected = b64url(hmac.new(body.secret.encode(), f"{h}.{p}".encode(), hashlib.sha256).digest())
    return {
        # compare_digest rejects non-ASCII str, so compare bytes instead.
        "valid": hmac.compare_digest(expected.encode(), sig.encode("utf-8")),
        "header": header,
        "payload": payload,
        "providedSig": sig,
        "expectedSig": expected,
    }


# ---------------------------------------------------------------- TLS handshake (content)
@app.get("/api/tls")
def tls_steps():
    return {
        "steps": [
            {"from": "client", "label": "ClientHello", "detail": "Supported TLS versions & cipher suites, a random nonce, and the client's key share (ephemeral Diffie-Hellman public value).", "phase": "hello"},
            {"from": "server", "label": "ServerHello", "detail": "Chosen cipher suite and the server's own key share. Both sides can now compute the same shared secret; everything after this is encrypted.", "phase": "hello"},
            {"from": "server", "label": "Certificate", "detail": "The server's certificate: its public key, signed by a Certificate Authority the browser already trusts.", "phase": "auth"},
            {"from": "server", "label": "CertificateVerify", "detail": "A signature over the handshake made with the server's private key: proof it really owns the certificate.", "phase": "auth"},
            {"from": "server", "label": "Finished", "detail": "A MAC over the whole handshake so nobody tampered with it.", "phase": "auth"},
            {"from": "client", "label": "Finished", "detail": "Client confirms the same. Handshake done in one round trip (TLS 1.3).", "phase": "auth"},
            {"from": "client", "label": "Application Data 🔒", "detail": "HTTP requests now travel encrypted with fast symmetric keys (e.g. AES-GCM) derived from the shared secret.", "phase": "data"},
        ]
    }


@app.get("/api/health")
def health():
    return {"ok": True}
