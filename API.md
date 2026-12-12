# CyberLens API

The FastAPI backend behind CyberLens. Concept endpoints are defined in [`backend/main.py`](backend/main.py), games in [`backend/games.py`](backend/games.py), the quiz in [`backend/quiz.py`](backend/quiz.py), and player endpoints in [`backend/players.py`](backend/players.py). The SQL injection simulator behind `/api/sqli` and the SQL Injection Escape Room is in [`backend/sqli_sim.py`](backend/sqli_sim.py).

> **For teaching only.** The crypto deliberately uses tiny numbers, and SQL injection is simulated, never executed. Don't reuse any of this as production crypto.

Concept endpoints use no database: every result is computed in memory per request, and nothing is stored. The only stored data is anonymous players (see [`/api/me`](#get-apime)): a generated nickname and the SHA-256 of a random cookie token. There are no passwords or accounts. SQL injection stays simulated and never touches the database.

## Basics

**Base URL:** `http://127.0.0.1:8000`. Interactive docs are at [`/docs`](http://127.0.0.1:8000/docs), and the OpenAPI schema is at `/openapi.json`.

**Run the backend:**

```bash
cd backend
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt   # first time only
.venv/bin/uvicorn main:app --reload --port 8000
```

**From the frontend:** call relative `/api/...` paths. The Vite dev server proxies them to port 8000.

**Content type:** POST bodies are JSON and need the `Content-Type: application/json` header; without it, the request fails with a 422. Successful responses are JSON with status 200.

### Errors

| Status | Cause | Body |
|---|---|---|
| 400 | Valid fields, but the values break a rule of the concept (e.g. non-prime `p`) | `detail` is a string |
| 400 | Text with a character that can't be encoded as UTF-8 (a lone surrogate like `\ud800`) | `detail` is `The text contains an invalid character` |
| 401 | Endpoint needs a player and the request has no player cookie (ranked quiz) | `detail` is a string |
| 404 | Unknown game level or item (game endpoints only) | `detail` is a string |
| 404 | Unknown or another player's quiz attempt | `detail` is a string |
| 409 | A ranked quiz question that already has an answer | `detail` is a string |
| 422 | Pydantic validation: missing field, wrong type, value out of limits, malformed JSON | `detail` is a list, one item per problem |
| 500 | Unhandled exception | Plain text `Internal Server Error`, not JSON |

Any POST endpoint can return a 422, so the sections below list only their 400 errors.

Example 400:

```bash
curl -s http://127.0.0.1:8000/api/rsa -H 'Content-Type: application/json' \
  -d '{"p":4,"q":3,"message":1}'
```

```json
{"detail": "p and q must both be prime"}
```

Example 422:

```bash
curl -s http://127.0.0.1:8000/api/caesar -H 'Content-Type: application/json' \
  -d '{"text":"a","shift":26}'
```

```json
{
  "detail": [
    {
      "type": "less_than_equal",
      "loc": ["body", "shift"],
      "msg": "Input should be less than or equal to 25",
      "input": 26,
      "ctx": {"le": 25}
    }
  ]
}
```

In the example responses below, whitespace is added for readability and `… (trimmed)` marks shortened strings and arrays.

## Endpoints

| Method | Path | Purpose |
|---|---|---|
| POST | [`/api/hash`](#post-apihash) | Hash two texts, compare their SHA-256 bits, show salting |
| POST | [`/api/caesar`](#post-apicaesar) | Caesar cipher with letter frequencies |
| POST | [`/api/xor`](#post-apixor) | XOR cipher, byte by byte |
| POST | [`/api/rsa`](#post-apirsa) | RSA key generation, encryption and signing |
| POST | [`/api/dh`](#post-apidh) | Diffie-Hellman key exchange |
| POST | [`/api/password`](#post-apipassword) | Password entropy and crack-time estimates |
| POST | [`/api/kdf`](#post-apikdf) | Fast SHA-256 vs slow PBKDF2: why password hashes should be slow |
| POST | [`/api/totp`](#post-apitotp) | Two-factor (TOTP) code for a secret and a time, with each step |
| POST | [`/api/sqli`](#post-apisqli) | Simulated SQL injection on a login query |
| POST | [`/api/xss`](#post-apixss) | Unsafe and escaped HTML for a comment |
| POST | [`/api/csrf`](#post-apicsrf) | Simulated cross-site request forgery against a bank transfer |
| POST | [`/api/jwt/sign`](#post-apijwtsign) | Create an HS256 JWT |
| POST | [`/api/jwt/verify`](#post-apijwtverify) | Decode a JWT and check its signature |
| GET | [`/api/tls`](#get-apitls) | Static list of TLS 1.3 handshake steps |
| GET | [`/api/games/caesar`](#get-apigamescaesar) | Caesar Cracker levels (no answers) |
| POST | [`/api/games/caesar/check`](#post-apigamescaesarcheck) | Check a Caesar Cracker shift |
| GET | [`/api/games/rsa`](#get-apigamesrsa) | Break the Key levels (no factors or PIN) |
| POST | [`/api/games/rsa/check`](#post-apigamesrsacheck) | Check a Break the Key factor |
| GET | [`/api/games/phish`](#get-apigamesphish) | Ten random Phish or Legit? messages (no answers) |
| POST | [`/api/games/phish/check`](#post-apigamesphishcheck) | Check a phishing-or-legitimate answer and get the clues |
| GET | [`/api/games/sqli`](#get-apigamessqli) | SQL Injection Escape Room levels (no answers) |
| POST | [`/api/games/sqli/check`](#post-apigamessqlicheck) | Check an Escape Room login attempt or fix |
| GET | [`/api/quiz`](#get-apiquiz) | Random quiz questions, without answers |
| GET | [`/api/quiz/topics`](#get-apiquiztopics) | Concepts that have quiz questions |
| POST | [`/api/quiz/check`](#post-apiquizcheck) | Check one quiz answer |
| POST | [`/api/quiz/attempts`](#post-apiquizattempts) | Start a ranked full quiz (needs a player) |
| POST | [`/api/quiz/attempts/{id}/answers`](#post-apiquizattemptsidanswers) | Answer one question of a ranked quiz (needs a player) |
| GET | [`/api/health`](#get-apihealth) | Health check |
| GET | [`/api/me`](#get-apime) | The current anonymous player, or `null` |
| POST | [`/api/me`](#post-apime) | Create a player (or return the current one) and set its cookie |
| DELETE | [`/api/me`](#delete-apime) | Delete the player and all their data, and clear the cookie |
| GET | [`/api/leaderboard`](#get-apileaderboard) | Top 20 players by their best full quiz |

## POST /api/hash

Hashes `text` and `compare`, then compares the two SHA-256 digests bit by bit (the avalanche effect). Also hashes `text` with two random salts.

**Request**

| Field | Type | Required / default | Limits |
|---|---|---|---|
| `text` | string | required | max 2000 characters |
| `compare` | string | default `""` | max 2000 characters |

**Response**

| Field | Type | Meaning |
|---|---|---|
| `a` | object | Hex digests of `text`: `md5`, `sha1`, `sha256` |
| `b` | object | The same digests for `compare` |
| `bitsA`, `bitsB` | string | SHA-256 digests of `text` and `compare` as 256 binary digits |
| `diff` | boolean[] | 256 items; `true` where the bits differ |
| `changedBits` | integer | Number of `true` values in `diff` |
| `salted` | object[] | Two items. `salt` is 8 random hex characters; `hash` is the SHA-256 of `salt + text` |

**Example**

`salted` is random and varies on every request. Everything else is deterministic.

```bash
curl -s http://127.0.0.1:8000/api/hash -H 'Content-Type: application/json' \
  -d '{"text":"hello","compare":"hellp"}'
```

```json
{
  "a": {
    "md5": "5d41402abc4b2a76b9719d911017c592",
    "sha1": "aaf4c61ddcc5e8a2dabede0f3b482cd9aea9434d",
    "sha256": "2cf24dba5fb0a30e26e83b2ac5b9e29e1b161e5c1fa7425e73043362938b9824"
  },
  "b": {
    "md5": "c983190483df167d2a3841463c2a9341",
    "sha1": "d4baaad7a68a379b1e133e0fea0603051b0124ca",
    "sha256": "fdd7585e08c4e2afd71dcabdb4636c89d557a3f42db9e2040c8bbd1708aa4ce7"
  },
  "bitsA": "0010110011110010… (trimmed)",
  "bitsB": "1111110111010111… (trimmed)",
  "diff": [true, true, false, true, "… (trimmed)"],
  "changedBits": 131,
  "salted": [
    {"salt": "cac2684a", "hash": "fd8b6de5f72a963d30bad3c160e700ea70bc3bdee8b7e783c2b4603af03001ec"},
    {"salt": "b3d42e56", "hash": "08421409b813ed6506acfff9eb68b5920af3b2baeccac0f71a0865aed2cfce6d"}
  ]
}
```

**Domain errors:** none.

## POST /api/caesar

Shifts each letter A-Z forward by `shift`, keeping its case. Other characters pass through unchanged.

**Request**

| Field | Type | Required / default | Limits |
|---|---|---|---|
| `text` | string | required | max 500 characters |
| `shift` | integer | required | 0 to 25 |

**Response**

| Field | Type | Meaning |
|---|---|---|
| `plain` | string | The alphabet, A to Z |
| `shifted` | string | The alphabet after the shift, aligned with `plain` |
| `result` | string | The encrypted text |
| `frequency` | object | Count of each letter A-Z in `result`, ignoring case |

To decrypt, send the ciphertext with a shift of `(26 - shift) % 26`.

**Example**

```bash
curl -s http://127.0.0.1:8000/api/caesar -H 'Content-Type: application/json' \
  -d '{"text":"Hello, World!","shift":3}'
```

```json
{
  "plain": "ABCDEFGHIJKLMNOPQRSTUVWXYZ",
  "shifted": "DEFGHIJKLMNOPQRSTUVWXYZABC",
  "result": "Khoor, Zruog!",
  "frequency": {
    "A": 0, "B": 0, "C": 0, "D": 0, "E": 0, "F": 0, "G": 1, "H": 1, "I": 0,
    "J": 0, "K": 1, "L": 0, "M": 0, "N": 0, "O": 3, "P": 0, "Q": 0, "R": 2,
    "S": 0, "T": 0, "U": 1, "V": 0, "W": 0, "X": 0, "Y": 0, "Z": 1
  }
}
```

**Domain errors:** none.

## POST /api/xor

XORs each UTF-8 byte of `text` with the matching byte of `key`, repeating the key as needed.

**Request**

| Field | Type | Required / default | Limits |
|---|---|---|---|
| `text` | string | required | max 40 characters |
| `key` | string | required | 1 to 40 characters |

**Response**

| Field | Type | Meaning |
|---|---|---|
| `rows` | object[] | One item per byte of `text` (fields below) |
| `cipherHex` | string | Every row's `hex` joined together |

Each item in `rows`:

| Field | Type | Meaning |
|---|---|---|
| `char`, `keyChar` | string | The text byte and the key byte used, as characters |
| `charBits`, `keyBits`, `xorBits` | string | The 8 bits of each byte and of the XOR result |
| `hex` | string | The XOR result in hex, always 2 digits |
| `back` | string | The result XORed with the key again, which gives back `char` |

A byte that isn't printable ASCII appears as `\xNN` in `char`, `keyChar` and `back`. A character outside ASCII takes 2 to 4 bytes, so it gets 2 to 4 rows: `é` becomes `\xC3` and `\xA9`.

**Example**

```bash
curl -s http://127.0.0.1:8000/api/xor -H 'Content-Type: application/json' \
  -d '{"text":"Hi!","key":"K"}'
```

```json
{
  "rows": [
    {
      "char": "H",
      "keyChar": "K",
      "charBits": "01001000",
      "keyBits": "01001011",
      "xorBits": "00000011",
      "hex": "03",
      "back": "H"
    },
    "… (trimmed)"
  ],
  "cipherHex": "03226a"
}
```

**Domain errors:** none.

## POST /api/rsa

Builds an RSA key pair from two small primes, then encrypts, decrypts and signs `message`. This is textbook RSA: no padding, and no hashing before signing.

**Request**

| Field | Type | Required / default | Limits |
|---|---|---|---|
| `p` | integer | required | 2 to 10000, must be prime |
| `q` | integer | required | 2 to 10000, must be prime and different from `p` |
| `message` | integer | required | 0 or more, must be less than `p × q` |

**Response**

| Field | Type | Meaning |
|---|---|---|
| `n` | integer | Public modulus, `p × q` |
| `phi` | integer | Euler's totient, `(p − 1)(q − 1)` |
| `e` | integer | Public exponent: the first of 65537, 257, 17, 5, 3 that is less than `phi` and coprime to it, otherwise the smallest odd number from 3 up that is |
| `d` | integer | Private exponent, the inverse of `e` mod `phi` |
| `cipher` | integer | `message` encrypted with the public key |
| `decrypted` | integer | `cipher` decrypted with the private key; equals `message` |
| `signature` | integer | `message` signed with the private key |
| `signatureCheck` | integer | `signature` checked with the public key; equals `message` |
| `steps` | object[] | Seven worked steps for display, each with a `title` and a `math` string |

**Example**

```bash
curl -s http://127.0.0.1:8000/api/rsa -H 'Content-Type: application/json' \
  -d '{"p":61,"q":53,"message":42}'
```

```json
{
  "n": 3233,
  "phi": 3120,
  "e": 257,
  "d": 2513,
  "cipher": 1581,
  "decrypted": 42,
  "signature": 808,
  "signatureCheck": 42,
  "steps": [
    {"title": "Pick two secret primes", "math": "p = 61, q = 53"},
    {"title": "Public modulus", "math": "n = p × q = 3233"},
    "… (trimmed)"
  ]
}
```

**Domain errors (400), checked in this order**

| `detail` | When |
|---|---|
| `p and q must both be prime` | Either value is not prime |
| `p and q must be different primes` | `p` equals `q` |
| `message must be smaller than n = <n>` | `message` is `p × q` or more |
| `These primes are too small: no valid public exponent exists` | `p` and `q` are 2 and 3, in either order |

## POST /api/dh

Runs a Diffie-Hellman exchange: Alice and Bob each derive the same shared secret from their private key and the other's public value.

**Request**

| Field | Type | Required / default | Limits |
|---|---|---|---|
| `p` | integer | required | 5 to 100000, must be prime |
| `g` | integer | required | 2 to 1000 |
| `a` | integer | required | 1 to 10000 |
| `b` | integer | required | 1 to 10000 |

`p` is the public modulus, `g` the public base, and `a` and `b` are Alice's and Bob's private keys. `g` is not checked against `p`: if it is a multiple of `p`, every result is 0.

**Response**

| Field | Type | Meaning |
|---|---|---|
| `A` | integer | Alice's public value, `g^a mod p` |
| `B` | integer | Bob's public value, `g^b mod p` |
| `aliceSecret` | integer | `B^a mod p` |
| `bobSecret` | integer | `A^b mod p`; always equals `aliceSecret` |

**Example**

```bash
curl -s http://127.0.0.1:8000/api/dh -H 'Content-Type: application/json' \
  -d '{"p":23,"g":5,"a":6,"b":15}'
```

```json
{"A": 8, "B": 19, "aliceSecret": 2, "bobSecret": 2}
```

**Domain errors (400)**

| `detail` | When |
|---|---|
| `p must be prime` | `p` is not prime |

## POST /api/password

Estimates a password's entropy and how long four kinds of attacker would need to guess it.

**Request**

| Field | Type | Required / default | Limits |
|---|---|---|---|
| `password` | string | required | max 128 characters; empty is allowed |

**Response**

| Field | Type | Meaning |
|---|---|---|
| `length` | integer | Number of characters |
| `pools` | object[] | The four character sets. Each has a `name`, a `size`, and `used` (whether the password contains one) |
| `charset` | integer | Sum of the sizes of the used pools |
| `entropy` | number | Estimated bits of entropy, rounded to 1 decimal |
| `isCommon` | boolean | Whether the password is in a built-in list of 20 common ones, ignoring case |
| `score` | integer | 0 (weak) to 4 (strong): one point per full 20 bits of entropy, always 0 if common |
| `attackers` | object[] | Each has a `name`, a `rate` (guesses per second), and `seconds` (average time to crack) |

Entropy is `length × log2(charset)`. It is capped at 5 bits for common passwords, then multiplied by 0.8 if any character appears three times in a row. `seconds` is `2^entropy / 2 / rate`, using the unrounded entropy.

**Example**

```bash
curl -s http://127.0.0.1:8000/api/password -H 'Content-Type: application/json' \
  -d '{"password":"Tr0ub4dor&3"}'
```

```json
{
  "length": 11,
  "pools": [
    {"name": "lowercase a-z", "size": 26, "used": true},
    {"name": "uppercase A-Z", "size": 26, "used": true},
    {"name": "digits 0-9", "size": 10, "used": true},
    {"name": "symbols", "size": 33, "used": true}
  ],
  "charset": 95,
  "entropy": 72.3,
  "isCommon": false,
  "score": 3,
  "attackers": [
    {"name": "Online login (rate limited)", "rate": 10, "seconds": 2.8440004613822946e+20},
    {"name": "Laptop GPU, fast hash", "rate": 1000000000.0, "seconds": 2844000461382.295},
    {"name": "GPU cluster, fast hash", "rate": 1000000000000.0, "seconds": 2844000461.3822947},
    {"name": "GPU cluster, bcrypt", "rate": 100000.0, "seconds": 2.8440004613822948e+16}
  ]
}
```

**Domain errors:** none.

## POST /api/kdf

Hashes `password` two ways with the same salt: one fast SHA-256 and PBKDF2-SHA256 with `iterations` rounds. It times both, to show what key stretching costs a defender compared with an attacker.

**Request**

| Field | Type | Required / default | Limits |
|---|---|---|---|
| `password` | string | required | 1 to 64 characters |
| `iterations` | integer | required | 1 to 1,000,000 (the cap keeps one request well under a second) |
| `salt` | string | optional; 16 random bytes if missing | hex, max 64 characters |

**Response**

| Field | Type | Meaning |
|---|---|---|
| `salt` | string | The salt used, in hex |
| `sha256` | object | `hash`: SHA-256 of salt + password. `ms`: time for one hash (the average of 1,000) |
| `pbkdf2` | object | `hash`, `iterations`, and `ms`: the time for the whole PBKDF2 run |
| `slowdown` | integer | `pbkdf2.ms` divided by `sha256.ms`, which grows with `iterations` |
| `attacker` | object[] | `name`, `guessesPerSecFast` and `guessesPerSecSlow` (the fast rate divided by `iterations`) |

Timings vary between runs and machines. The same password, salt and iterations always give the same hashes.

**Example**

```bash
curl -s http://127.0.0.1:8000/api/kdf -H 'Content-Type: application/json' \
  -d '{"password":"hunter2","iterations":100000}'
```

```json
{
  "salt": "ab66ab10a9400054bf031019bc7207a9",
  "sha256": {"hash": "d06a61e1… (trimmed)", "ms": 0.000396},
  "pbkdf2": {"hash": "4c71945f… (trimmed)", "iterations": 100000, "ms": 31.07},
  "slowdown": 78434,
  "attacker": [
    {"name": "Laptop GPU", "guessesPerSecFast": 1000000000.0, "guessesPerSecSlow": 10000.0},
    "… (trimmed)"
  ]
}
```

**Domain errors (400)**

| `detail` | When |
|---|---|
| `salt must be a hex string, like 9f3a0c` | `salt` is empty, has an odd length, or contains non-hex characters |

## POST /api/totp

Computes the six-digit authenticator code for `secret` at time `at`, as in RFC 6238: 30-second steps and HMAC-SHA1. It returns each intermediate value, and the codes for the neighbouring steps that a server usually also accepts.

**Request**

| Field | Type | Required / default | Limits |
|---|---|---|---|
| `secret` | string | required | Base32; spaces, case and trailing `=` are ignored. 16 to 64 characters after removing spaces (max 128 as sent) |
| `at` | integer | optional; the server's current time if missing | Unix time, 0 to 4102444800 (2100-01-01) |

**Response**

| Field | Type | Meaning |
|---|---|---|
| `code` | string | The six-digit code, zero-padded |
| `counter` | integer | `at // 30`, the step number that is HMACed (as 8 big-endian bytes) |
| `secondsLeft` | integer | Seconds until the next step, 1 to 30 |
| `hmac` | string | HMAC-SHA1(secret, counter) in hex, 20 bytes |
| `offset` | integer | The low 4 bits of the last HMAC byte, 0 to 15 |
| `slice` | string | The 4 HMAC bytes starting at `offset`, in hex. Clear its top bit and take it modulo 1,000,000 to get `code` |
| `window` | object[] | `{counter, code}` for the previous, current and next steps; a negative counter is left out |

**Example**

```bash
curl -s http://127.0.0.1:8000/api/totp -H 'Content-Type: application/json' \
  -d '{"secret":"GEZDGNBVGY3TQOJQGEZDGNBVGY3TQOJQ","at":59}'
```

```json
{
  "code": "287082",
  "counter": 1,
  "secondsLeft": 1,
  "hmac": "75a48a19d4cbe100644e8ac1397eea747a2d33ab",
  "offset": 11,
  "slice": "c1397eea",
  "window": [
    {"counter": 0, "code": "755224"},
    {"counter": 1, "code": "287082"},
    {"counter": 2, "code": "359152"}
  ]
}
```

**Domain errors (400)**

| `detail` | When |
|---|---|
| `secret must be Base32 (letters A-Z and digits 2-7), 16 to 64 characters` | `secret` has characters outside Base32, an impossible Base32 length, or fewer than 16 or more than 64 characters after removing spaces |

## POST /api/sqli

Shows what a login query looks like with the given input, and which users it would return. No SQL is ever run: the outcome comes from pattern matching over three fake users (`admin`, `alice`, `bob`), so unusual payloads may not behave as they would in a real database.

**Request**

| Field | Type | Required / default | Limits |
|---|---|---|---|
| `username` | string | required | max 200 characters |
| `password` | string | required | max 200 characters |
| `mode` | string | required | `vulnerable` or `safe` |

- `vulnerable` concatenates the input into the query string.
- `safe` uses a parameterized query, so the input is only ever compared as data.

**Response**

| Field | Type | Meaning |
|---|---|---|
| `query` | string | The full query text |
| `segments` | object[] | The query split into pieces, each with a `type` and its `text` |
| `params` | string[] | The username and password sent as parameters. **`safe` mode only** |
| `rows` | object[] | Matching fake users: `id`, `username`, `password`, `role` |
| `injected` | boolean | Whether any input ended up as SQL code; always `false` in `safe` mode |
| `explanation` | string | What happened, in plain English |

Segment types:

| `type` | Meaning |
|---|---|
| `sql` | Query text written by the app |
| `data` | Text inside a string literal |
| `injected` | User input that landed outside a string literal, or a quote typed by the user |
| `comment` | A `--` outside a string literal, and everything after it |
| `param` | A `?` placeholder (`safe` mode only) |

How `rows` is decided in `vulnerable` mode (first match wins):

| Condition | `rows` |
|---|---|
| Nothing injected | Users whose username and password both match |
| An `OR x=x` pattern, such as `OR 1=1` | All users |
| A `--` comment | The user named in the query, with the password check skipped |
| Unbalanced quotes | Empty, explained as a syntax error |
| Anything else | Empty |

**Example: vulnerable mode**

The username is `admin' --`. Inside a single-quoted shell string, `'\''` produces one `'`.

```bash
curl -s http://127.0.0.1:8000/api/sqli -H 'Content-Type: application/json' \
  -d '{"username":"admin'\'' --","password":"x","mode":"vulnerable"}'
```

```json
{
  "query": "SELECT * FROM users WHERE username = 'admin' --' AND password = 'x'",
  "segments": [
    {"type": "sql", "text": "SELECT * FROM users WHERE username = '"},
    {"type": "data", "text": "admin"},
    {"type": "injected", "text": "' "},
    {"type": "comment", "text": "--' AND password = 'x'"}
  ],
  "rows": [
    {"id": 1, "username": "admin", "password": "S3cure!Admin", "role": "admin"}
  ],
  "injected": true,
  "explanation": "'--' starts a SQL comment, so the password check was deleted from the query."
}
```

**Example: safe mode, same input**

```bash
curl -s http://127.0.0.1:8000/api/sqli -H 'Content-Type: application/json' \
  -d '{"username":"admin'\'' --","password":"x","mode":"safe"}'
```

```json
{
  "query": "SELECT * FROM users WHERE username = ? AND password = ?",
  "segments": [
    {"type": "sql", "text": "SELECT * FROM users WHERE username = "},
    {"type": "param", "text": "?"},
    {"type": "sql", "text": " AND password = "},
    {"type": "param", "text": "?"}
  ],
  "params": ["admin' --", "x"],
  "rows": [],
  "injected": false,
  "explanation": "The query shape is fixed before user input arrives. Input is sent separately as data, so quotes and dashes are just characters to compare."
}
```

**Domain errors:** none. A simulated SQL syntax error is still a 200; see `explanation`.

## POST /api/xss

Wraps a comment in HTML with and without escaping, and lists the risky patterns it contains.

**Request**

| Field | Type | Required / default | Limits |
|---|---|---|---|
| `comment` | string | required | max 500 characters |

**Response**

| Field | Type | Meaning |
|---|---|---|
| `unsafeHtml` | string | The raw comment inside `<div class="comment">` |
| `escapedHtml` | string | The same, with the comment HTML-escaped |
| `escapedText` | string | Only the escaped comment, without the wrapper |
| `findings` | string[] | A description of each risky pattern found; empty if none |

`findings` checks for `<script>` tags, event handler attributes, `javascript:` URLs, `iframe`/`object`/`embed` tags, and any other HTML tag.

**Warning:** `unsafeHtml` contains the payload as is. Render it only in an `<iframe sandbox="">` without `allow-scripts`, as the frontend does.

**Example**

```bash
curl -s http://127.0.0.1:8000/api/xss -H 'Content-Type: application/json' \
  -d '{"comment":"<img src=x onerror=alert(1)>"}'
```

```json
{
  "unsafeHtml": "<div class=\"comment\"><img src=x onerror=alert(1)></div>",
  "escapedHtml": "<div class=\"comment\">&lt;img src=x onerror=alert(1)&gt;</div>",
  "escapedText": "&lt;img src=x onerror=alert(1)&gt;",
  "findings": [
    "Event handler attribute (onerror, onload, onclick…) runs JavaScript",
    "HTML tag: the browser will parse it as markup"
  ]
}
```

**Domain errors:** none.

## POST /api/csrf

Simulates a cross-site request forgery. A victim logged in to `bank.example` clicks a button on `evil.example` that sends the browser to the bank's transfer URL. The endpoint works out whether the browser attaches the session cookie and how the bank answers. Nothing is sent to another site.

**Request**

| Field | Type | Required / default | Limits |
|---|---|---|---|
| `method` | string | required | `GET` or `POST` |
| `sameSite` | string | required | `none`, `lax` or `strict` |
| `csrfToken` | boolean | required | Whether the bank checks a CSRF token |

**Response**

| Field | Type | Meaning |
|---|---|---|
| `cookieSent` | boolean | Whether the browser attaches the bank's session cookie |
| `status` | integer | The bank's simulated answer: 401, 403 or 200 |
| `attackWorked` | boolean | `true` when the transfer goes through (status 200) |
| `request` | string | The raw HTTP request the browser sends, with a `Cookie:` line only if `cookieSent` |
| `steps` | object[] | What happens, in order; each item has `title` and `detail` |
| `explanation` | string | One-sentence summary of the outcome |

The cookie is sent always with `none`, only for `GET` with `lax`, and never with `strict`. Without the cookie the bank answers 401. With the cookie, it answers 403 if `csrfToken` is on and 200 (money transferred) if it's off. So the attack works only for `none` with either method and for `lax` with `GET`, each without a token.

`status` is part of the simulation: the endpoint itself always responds with 200.

**Example**

```bash
curl -s http://127.0.0.1:8000/api/csrf -H 'Content-Type: application/json' \
  -d '{"method":"GET","sameSite":"lax","csrfToken":false}'
```

```json
{
  "cookieSent": true,
  "status": 200,
  "attackWorked": true,
  "request": "GET /transfer?to=evil&amount=500 HTTP/1.1\nHost: bank.example\nReferer: https://evil.example/\nCookie: session=victim-session-id\n\n",
  "steps": [
    {"title": "You click \"Claim your prize\"", "detail": "evil.example's button is a link that sends your browser to bank.example/transfer?to=evil&amount=500."},
    … (trimmed)
  ],
  "explanation": "The browser attached your cookie automatically, and the bank couldn't tell the request came from evil.example. 500 transferred."
}
```

**Domain errors:** none.

## POST /api/jwt/sign

Creates a JWT signed with HMAC-SHA256 (HS256).

**Request**

| Field | Type | Required / default | Limits |
|---|---|---|---|
| `payload` | object | required | any JSON object |
| `secret` | string | required | 1 to 200 characters |

**Response**

| Field | Type | Meaning |
|---|---|---|
| `token` | string | The signed token, `header.payload.signature` |
| `header` | object | Always `{"alg": "HS256", "typ": "JWT"}` |
| `payload` | object | The payload you sent; no claims are added |

**Example**

```bash
curl -s http://127.0.0.1:8000/api/jwt/sign -H 'Content-Type: application/json' \
  -d '{"payload":{"sub":"alice","role":"user"},"secret":"my-secret"}'
```

```json
{
  "token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiJhbGljZSIsInJvbGUiOiJ1c2VyIn0.bRZdfP7Ci7Dzz1C7QA9ha0TVAInN9hiKjFuzMdUXPx8",
  "header": {"alg": "HS256", "typ": "JWT"},
  "payload": {"sub": "alice", "role": "user"}
}
```

**Domain errors:** none.

## POST /api/jwt/verify

Decodes a JWT and checks its signature against `secret`. A wrong signature is not an error: the response is a 200 with `valid: false`, and the decoded contents are still returned.

Only the signature is checked, always as HS256. The header's `alg` and claims such as `exp` are ignored.

**Request**

| Field | Type | Required / default | Limits |
|---|---|---|---|
| `token` | string | required | max 5000 characters; surrounding whitespace is ignored |
| `secret` | string | required | 1 to 200 characters |

**Response**

| Field | Type | Meaning |
|---|---|---|
| `valid` | boolean | Whether the signature matches |
| `header` | any JSON, normally an object | Decoded header |
| `payload` | any JSON, normally an object | Decoded payload |
| `providedSig` | string | The signature in the token |
| `expectedSig` | string | The signature computed with `secret` |

**Example**

```bash
curl -s http://127.0.0.1:8000/api/jwt/verify -H 'Content-Type: application/json' \
  -d '{"token":"eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiJhbGljZSIsInJvbGUiOiJ1c2VyIn0.bRZdfP7Ci7Dzz1C7QA9ha0TVAInN9hiKjFuzMdUXPx8","secret":"my-secret"}'
```

```json
{
  "valid": true,
  "header": {"alg": "HS256", "typ": "JWT"},
  "payload": {"sub": "alice", "role": "user"},
  "providedSig": "bRZdfP7Ci7Dzz1C7QA9ha0TVAInN9hiKjFuzMdUXPx8",
  "expectedSig": "bRZdfP7Ci7Dzz1C7QA9ha0TVAInN9hiKjFuzMdUXPx8"
}
```

**Domain errors (400)**

| `detail` | When |
|---|---|
| `A JWT has exactly three dot-separated parts` | The token doesn't split into three parts on `.` |
| `Header or payload is not valid base64url JSON` | Either part can't be decoded or parsed |

## GET /api/tls

Returns a fixed description of the TLS 1.3 handshake. No real handshake takes place.

**Request:** no parameters.

**Response**

`steps` is an array of seven items, in order: ClientHello, ServerHello, Certificate, CertificateVerify, Finished (server), Finished (client), Application Data.

| Field | Type | Meaning |
|---|---|---|
| `from` | string | Who sends the message: `client` or `server` |
| `label` | string | Message name |
| `detail` | string | What the message does |
| `phase` | string | `hello`, `auth` or `data` |

**Example**

```bash
curl -s http://127.0.0.1:8000/api/tls
```

```json
{
  "steps": [
    {
      "from": "client",
      "label": "ClientHello",
      "detail": "Supported TLS versions & cipher suites, a random nonce, and the client's key share (ephemeral Diffie-Hellman public value).",
      "phase": "hello"
    },
    "… (trimmed)"
  ]
}
```

**Domain errors:** none.

## GET /api/games/caesar

Lists the Caesar Cracker levels. Like every game's `GET` (defined in [`backend/games.py`](backend/games.py)), it **never contains the answers**: no shift and no plaintext.

**Request:** no parameters.

**Response:** `levels` (object[]), each with:

| Field | Type | Meaning |
|---|---|---|
| `level` | integer | Level number, 1 to 3 |
| `ciphertext` | string | Uppercase text, encrypted with a Caesar shift |
| `preview` | boolean | Whether the page shows a live decryption as the slider moves (`false` on level 3) |

**Example**

```bash
curl -s http://127.0.0.1:8000/api/games/caesar
```

```json
{
  "levels": [
    {"level": 1, "ciphertext": "PHHW PH DW WKH OLEUDUB", "preview": true},
    "… (trimmed)"
  ]
}
```

**Domain errors:** none.

## POST /api/games/caesar/check

Checks the player's shift for one level. A wrong answer's `explanation` is a hint, never the solution.

**Request**

| Field | Type | Required / default | Limits |
|---|---|---|---|
| `level` | integer | required | 1 to 100 |
| `shift` | integer | required | 0 to 25 |
## GET /api/quiz

Returns random questions from [`backend/quiz_questions.json`](backend/quiz_questions.json). The response **never contains `answer` or `explanation`**: answers are checked with [`POST /api/quiz/check`](#post-apiquizcheck). Without a filter, the questions cover as many concepts as possible before any concept repeats.

**Request** (query parameters)

| Field | Type | Required / default | Limits |
|---|---|---|---|
| `count` | integer | default `10` | 1 to 20 |
| `concepts` | string | optional; all concepts if missing or empty | comma-separated concept ids (e.g. `hash,rsa`), max 300 characters |

If the chosen concepts have fewer than `count` questions, all of them are returned.

**Response**

| Field | Type | Meaning |
|---|---|---|
| `correct` | boolean | Whether `shift` decrypts the level |
| `explanation` | string | Why it worked, or a hint if it didn't |
| `plaintext` | string | The decrypted message; only when `correct` is `true` |

**Example**

```bash
curl -s http://127.0.0.1:8000/api/games/caesar/check -H 'Content-Type: application/json' \
  -d '{"level":1,"shift":3}'
| `count` | integer | Number of questions returned |
| `questions` | object[] | `id`, `concept`, `difficulty` (1 to 3), `question`, `options` (four strings) and, for some questions, `code` (a monospace block) |

**Example**

The questions are random and vary on every request.

```bash
curl -s 'http://127.0.0.1:8000/api/quiz?count=1&concepts=hash'
```

```json
{
  "correct": true,
  "explanation": "Shifting every letter back by 3 turns the ciphertext into English.",
  "plaintext": "MEET ME AT THE LIBRARY"
  "count": 1,
  "questions": [
    {
      "id": "hash-avalanche",
      "concept": "hash",
      "difficulty": 1,
      "question": "You change one letter of a message. About how many of the 256 SHA-256 output bits flip?",
      "options": ["1", "8", "About 128", "All 256"]
    }
  ]
}
```

**Domain errors (400)**

| `detail` | When |
|---|---|
| `Unknown concept: <ids>` | `concepts` names an id that has no questions |

## GET /api/quiz/topics

Lists the concepts that have quiz questions, in the order of the question file.

**Request:** no parameters.

**Response:** `topics` is an array of objects with `id` (concept id) and `count` (number of questions).

**Example**

```bash
curl -s http://127.0.0.1:8000/api/quiz/topics
```

```json
{"topics": [{"id": "hash", "count": 4}, {"id": "sym", "count": 4}, "… (trimmed)"]}
```

**Domain errors:** none.

## POST /api/quiz/check

Checks one answer on the server and explains it.

**Request**

| Field | Type | Required / default | Limits |
|---|---|---|---|
| `questionId` | string | required | 1 to 64 characters |
| `choice` | integer | required | 0 to 3, the index of the chosen option |

**Response**

| Field | Type | Meaning |
|---|---|---|
| `questionId` | string | The question checked |
| `concept` | string | The question's concept id |
| `choice` | integer | The choice that was sent |
| `correct` | boolean | `true` if `choice` equals `answer` |
| `answer` | integer | Index of the correct option |
| `explanation` | string | Why that option is correct |

**Example**

```bash
curl -s http://127.0.0.1:8000/api/quiz/check -H 'Content-Type: application/json' \
  -d '{"questionId":"hash-avalanche","choice":3}'
```

```json
{
  "questionId": "hash-avalanche",
  "concept": "hash",
  "choice": 3,
  "correct": false,
  "answer": 2,
  "explanation": "About half the bits flip, so similar inputs give unrelated hashes."
}
```

**Errors**

| Status | `detail` | When |
|---|---|---|
| 404 | `Unknown level` | `level` is within limits but no such level exists |
| 404 | `Unknown question` | No question has this `questionId` |

## POST /api/quiz/attempts

Starts a **ranked** full quiz for the cookie's player. The server picks 10 questions across all concepts and stores them, so the score is always graded from that stored list, never from anything the client sends. Needs a player (see [`POST /api/me`](#post-apime)); topic practice uses the stateless endpoints above and isn't ranked.

**Request:** no body (send `{}` or nothing).

**Response**

| Field | Type | Meaning |
|---|---|---|
| `attemptId` | integer | The attempt to answer with [`/api/quiz/attempts/{id}/answers`](#post-apiquizattemptsidanswers) |
| `count` | integer | Number of questions, always 10 |
| `questions` | object[] | Same shape as in [`GET /api/quiz`](#get-apiquiz), without answers or explanations |
| `previousBest` | object or null | The player's best finished attempt before this one: `{"score", "seconds"}`, or `null` |

**Example**

```bash
curl -s -b cookies.txt -X POST http://127.0.0.1:8000/api/quiz/attempts
```

```json
{
  "attemptId": 7,
  "count": 10,
  "questions": [
    {"id": "hash-avalanche", "concept": "hash", "difficulty": 1, "question": "… (trimmed)", "options": ["… (trimmed)"]},
    "… (trimmed)"
  ],
  "previousBest": {"score": 8, "seconds": 143}
}
```

**Errors**

| Status | `detail` | When |
|---|---|---|
| 401 | `Save your progress first to create a player` | No player cookie |

## POST /api/quiz/attempts/{id}/answers

Answers one question of the player's attempt. The **first answer is final**. The tenth answer finishes the attempt: the server sets its finish time and score in the same transaction. Two requests for the same question at the same moment save only one answer; the other gets a 409.

**Request**

| Field | Type | Required / default | Limits |
|---|---|---|---|
| `id` (path) | integer | required | 1 to 2^62 |
| `questionId` | string | required | 1 to 64 characters |
| `choice` | integer | required | 0 to 3, the index of the chosen option |

**Response:** the same fields as [`POST /api/quiz/check`](#post-apiquizcheck), plus:

| Field | Type | Meaning |
|---|---|---|
| `finished` | boolean | `true` once all 10 questions are answered |
| `score` | integer or null | Correct answers out of 10 once `finished`, otherwise `null` |

**Example**

```bash
curl -s -b cookies.txt http://127.0.0.1:8000/api/quiz/attempts/7/answers -H 'Content-Type: application/json' \
  -d '{"questionId":"hash-avalanche","choice":2}'
```

```json
{
  "questionId": "hash-avalanche",
  "concept": "hash",
  "choice": 2,
  "correct": true,
  "answer": 2,
  "explanation": "About half the bits flip, so similar inputs give unrelated hashes.",
  "finished": false,
  "score": null
}
```

**Errors**

| Status | `detail` | When |
|---|---|---|
| 400 | `This question isn't part of the attempt` | `questionId` isn't one of the attempt's 10 questions |
| 401 | `Save your progress first to create a player` | No player cookie |
| 404 | `Unknown attempt` | No such attempt, or it belongs to another player |
| 409 | `You already answered this question` | The question already has an answer (this includes every question of a finished attempt) |

## GET /api/games/rsa

Lists the Break the Key levels: an RSA public key and an encrypted PIN for each. It **never contains the answers**: no `p`, `q`, `d` or PIN.

**Request:** no parameters.

**Response:** `levels` (object[]), each with:

| Field | Type | Meaning |
|---|---|---|
| `level` | integer | Level number, 1 to 3 |
| `n` | integer | Public modulus, the product of two secret primes |
| `e` | integer | Public exponent |
| `cipher` | integer | The PIN, encrypted as `PIN^e mod n` |

**Example**

```bash
curl -s http://127.0.0.1:8000/api/games/rsa
```

```json
{
  "levels": [
    {"level": 1, "n": 33, "e": 17, "cipher": 28},
    "… (trimmed)"
  ]
}
```

**Domain errors:** none.

## POST /api/games/rsa/check

Checks the player's factor of `n` for one level. Either prime is accepted; `n` itself is not. A wrong answer's `explanation` is a hint (the remainder), never the solution.

**Request**

| Field | Type | Required / default | Limits |
|---|---|---|---|
| `level` | integer | required | 1 to 100 |
| `factor` | integer | required | 2 to 100,000,000 |

**Response**

| Field | Type | Meaning |
|---|---|---|
| `correct` | boolean | Whether `1 < factor < n` and `n % factor == 0` |
| `explanation` | string | Why it worked, or a hint if it didn't |
| `p`, `q` | integer | The two primes; only when `correct` is `true` |
| `phi` | integer | `(p - 1)(q - 1)`; only when `correct` is `true` |
| `d` | integer | Private exponent, `e⁻¹ mod phi`; only when `correct` is `true` |
| `message` | integer | The decrypted PIN, `cipher^d mod n`; only when `correct` is `true` |

**Example**

```bash
curl -s http://127.0.0.1:8000/api/games/rsa/check -H 'Content-Type: application/json' \
  -d '{"level":1,"factor":3}'
```

```json
{
  "correct": true,
  "explanation": "3 × 11 = 33. With both primes you can compute φ(n), then the private key d, and decrypt the PIN.",
  "p": 3,
  "q": 11,
  "phi": 20,
  "d": 13,
  "message": 7
}
```

**Errors**

| Status | `detail` | When |
|---|---|---|
| 404 | `Unknown level` | `level` is within limits but no such level exists |

## GET /api/games/phish

Returns 10 of the 12 Phish or Legit? messages (in [`backend/phishing_items.json`](backend/phishing_items.json)), picked and ordered at random on every request. It **never contains the answers**: no `isPhish`, `clues` or `summary`. Every company is invented and every domain is reserved (`.example`, `example.com`, `example.net`, `example.org`).

**Request:** no parameters.

**Response:** `levels` (object[]), each with:

| Field | Type | Meaning |
|---|---|---|
| `level` | integer | Position in this round, 1 to 10 (only for the game shell; check answers by `id`) |
| `id` | string | Item id, sent back as `itemId` |
| `kind` | string | `email`, `sms` or `login` (a sign-in page reached from a link) |
| `context` | string | The situation the player is in, including the real domains or numbers to compare against |
| `from` | string | Sender: `Name <address>` for email, a phone number for SMS, `""` for login pages |
| `subject` | string | Email subject or page title; `""` for SMS |
| `body` | string | Plain text, may contain `\n` |
| `link` | object | Optional. `text` is what the message shows, `url` is where it really goes |

**Example**

```bash
curl -s http://127.0.0.1:8000/api/games/phish
```

```json
{
  "levels": [
    {"id": "bank-login", "kind": "login", "context": "You typed larkspurbank.example into the address bar yourself and clicked \"Sign in\".", "from": "", "subject": "Sign in to Larkspur Bank", "body": "Enter your customer number and password to continue to online banking.", "link": {"text": "https://login.larkspurbank.example/signin", "url": "https://login.larkspurbank.example/signin"}, "level": 1},
    "… (trimmed)"
  ]
}
```

**Domain errors:** none.

## POST /api/games/phish/check

Checks whether the player was right to call one message phishing or legitimate. Unlike the level games it takes `itemId` instead of `level`, and it returns the clues whether or not the answer was right, because each message is answered once.

**Request**

| Field | Type | Required / default | Limits |
|---|---|---|---|
| `itemId` | string | required | 1 to 40 characters: lowercase letters, digits and `-` |
| `isPhish` | boolean | required | `true` for phishing, `false` for legitimate |

**Response**

| Field | Type | Meaning |
|---|---|---|
| `correct` | boolean | Whether `isPhish` matches the message |
| `isPhish` | boolean | Whether the message is phishing |
| `clues` | object[] | What to notice: `field` (`from`, `subject`, `body`, `link` or `context`), `why`, and for `body` clues an optional `quote` to highlight |
| `explanation` | string | The verdict and a one-sentence summary |

**Example**

```bash
curl -s http://127.0.0.1:8000/api/games/phish/check -H 'Content-Type: application/json' \
  -d '{"itemId":"bank-login","isPhish":true}'
```

```json
{
  "correct": false,
  "isPhish": false,
  "clues": [
    {"field": "link", "why": "The part just before the first single slash ends in larkspurbank.example. Anything to the left of it, like login., is controlled by the bank."},
    {"field": "context", "why": "You got here by typing the address yourself, not from a link in a message."}
  ],
  "explanation": "Not quite: this one is legitimate. The extra \"login.\" is a subdomain of the real domain. What counts is the part just before the first single slash: larkspurbank.example."
}
```

**Errors**

| Status | `detail` | When |
|---|---|---|
| 404 | `Unknown item` | `itemId` is valid but no such item exists |

## GET /api/games/sqli

Lists the SQL Injection Escape Room levels. It **never contains the answers**: no win condition and no correct fix.

**Request:** no parameters.

**Response:** `levels` (object[]), each with:

| Field | Type | Meaning |
|---|---|---|
| `level` | integer | Level number, 1 to 5 |
| `kind` | string | `login` (levels 1 to 4: send a username and password) or `choice` (level 5: pick a fix) |
| `goal` | string | What the player must do |
| `filter` | boolean | Whether the server rejects input containing a digit or `--` (`true` on level 4 only) |
| `choices` | object[] | The possible fixes, each with an `id` and a `label`. **Level 5 only** |

**Example**

```bash
curl -s http://127.0.0.1:8000/api/games/sqli
```

```json
{
  "levels": [
    {"level": 1, "kind": "login", "goal": "Break the query: make the database report a syntax error.", "filter": false},
    "… (trimmed)",
    {
      "level": 5, "kind": "choice", "goal": "Choose the fix that actually stops SQL injection.", "filter": false,
      "choices": [
        {"id": "block_or", "label": "Block the word OR in the input"},
        "… (trimmed)"
      ]
    }
  ]
}
```

**Domain errors:** none.

## POST /api/games/sqli/check

Checks one attempt. Levels 1 to 4 run the login through the same simulator as [`/api/sqli`](#post-apisqli) in `vulnerable` mode: **no SQL is ever executed**. Level 5 checks the chosen fix. A wrong answer's `explanation` is a hint, never the solution.

| Level | Wins when |
|---|---|
| 1 | The query has a syntax error (an unmatched quote) |
| 2 | Input was injected and only `admin` is returned. The real admin password doesn't count |
| 3 | Input was injected and every user is returned |
| 4 | As level 3, but input containing a digit or `--` is blocked before the query is built |
| 5 | `choice` is `parameterized` |

If the input contains an `OR` condition the simulator can't evaluate (such as `OR 2>1`), the attempt doesn't win and `explanation` is `The simulator doesn't understand that one. Try a simpler condition.`

**Request**

| Field | Type | Required / default | Limits |
|---|---|---|---|
| `level` | integer | required | 1 to 100 |
| `username` | string | levels 1 to 4 | max 200 characters |
| `password` | string | levels 1 to 4 | max 200 characters |
| `choice` | string | level 5 | `block_or`, `hide_errors`, `limit_length` or `parameterized` |

Fields a level doesn't use are ignored.

**Response: levels 1 to 4**

| Field | Type | Meaning |
|---|---|---|
| `correct` | boolean | Whether the attempt meets the level's goal |
| `blocked` | boolean | Whether the level 4 filter rejected the input |
| `explanation` | string | What happened, or a hint if it didn't win |
| `segments` | object[] | The query split into typed pieces, as in [`/api/sqli`](#post-apisqli); empty when `blocked` |
| `users` | string[] | Usernames of the rows the query returns. Never the passwords |
| `injected` | boolean | Whether any input ended up as SQL code |

**Response: level 5**

| Field | Type | Meaning |
|---|---|---|
| `correct` | boolean | Whether `choice` is the fix that works |
| `explanation` | string | Why the fix works, or why it fails |
| `choice` | string | The `choice` that was sent |

**Example**

The username is `admin'--`. Inside a single-quoted shell string, `'\''` produces one `'`.

```bash
curl -s http://127.0.0.1:8000/api/games/sqli/check -H 'Content-Type: application/json' \
  -d '{"level":2,"username":"admin'\''--","password":"x"}'
```

```json
{
  "correct": true,
  "blocked": false,
  "explanation": "'--' starts a SQL comment, so the password check was deleted from the query. You are logged in as admin without the password.",
  "segments": [
    {"type": "sql", "text": "SELECT * FROM users WHERE username = '"},
    {"type": "data", "text": "admin"},
    {"type": "injected", "text": "'"},
    {"type": "comment", "text": "--' AND password = 'x'"}
  ],
  "users": ["admin"],
  "injected": true
}
```

**Errors**

| Status | `detail` | When |
|---|---|---|
| 400 | `This level needs a username and a password` | Levels 1 to 4 without `username` or `password` |
| 400 | `This level needs a choice` | Level 5 without `choice` |
| 404 | `Unknown level` | `level` is within limits but no such level exists |

## GET /api/health

Confirms that the server is running.

**Request:** no parameters.

**Response:** `ok` (boolean), always `true`.

**Example**

```bash
curl -s http://127.0.0.1:8000/api/health
```

```json
{"ok": true}
```

**Domain errors:** none.

## Players

A player is anonymous: a random token in a cookie and a generated nickname such as `Quiet Otter 42`. Players can't choose their nickname, so there's nothing to moderate. The server stores only the token's SHA-256, never the token itself, and no response body contains the token or the player's id.

**Cookie:** `cl_player`, `HttpOnly`, `SameSite=Lax`, `Path=/`, `Max-Age` one year, and `Secure` when the server runs with `COOKIE_SECURE=1`. A missing, unknown or oversized (over 100 characters) cookie counts as no player.

**Response** (all three endpoints):

| Field | Type | Meaning |
|---|---|---|
| `player` | object or null | `null` without a player, otherwise `{"nickname": "…"}` |

## GET /api/me

Returns the player for the request's cookie.

**Request:** no parameters.

**Example**

```bash
curl -s -b cookies.txt http://127.0.0.1:8000/api/me
```

```json
{"player": {"nickname": "Quiet Otter 42"}}
```

**Domain errors:** none.

## POST /api/me

Creates a player and sets the cookie. If the cookie already belongs to a player, returns that player and refreshes the cookie for another year; nothing new is created.

**Request:** no body.

**Example**

```bash
curl -s -c cookies.txt -X POST http://127.0.0.1:8000/api/me
```

```json
{"player": {"nickname": "Quiet Otter 42"}}
```

**Domain errors:** none.

## DELETE /api/me

Deletes the player and every row that belongs to them (progress, game results, quiz attempts and answers), and clears the cookie. Without a player it only clears the cookie.

**Request:** no body.

**Example**

```bash
curl -s -b cookies.txt -X DELETE http://127.0.0.1:8000/api/me
```

```json
{"player": null}
```

**Domain errors:** none.

## GET /api/leaderboard

Public. The top 20 players by their **best finished** full quiz: highest score, then shortest time, then earliest finish. Unfinished attempts never count, and topic practice isn't ranked. Only generated nicknames are returned, never player ids or tokens.

**Request:** no parameters. With a player cookie, that player's row has `isMe: true`.

**Response:** `leaders` (object[]), each with:

| Field | Type | Meaning |
|---|---|---|
| `rank` | integer | Position, 1 to 20 |
| `nickname` | string | The player's generated nickname |
| `score` | integer | Correct answers out of 10 in their best attempt |
| `seconds` | integer | Time from starting to finishing that attempt |
| `isMe` | boolean | `true` for the request's own player |

**Example**

```bash
curl -s -b cookies.txt http://127.0.0.1:8000/api/leaderboard
```

```json
{
  "leaders": [
    {"rank": 1, "nickname": "Quiet Otter 42", "score": 10, "seconds": 95, "isMe": true},
    {"rank": 2, "nickname": "Brave Lynx 7", "score": 9, "seconds": 80, "isMe": false}
  ]
}
```

**Domain errors:** none.
