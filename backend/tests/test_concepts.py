"""One success test and one invalid-input test per concept endpoint, plus the
regression tests for the bugs fixed in task 5."""


# ---------------------------------------------------------------- hash
def test_hash_ok(client):
    r = client.post("/api/hash", json={"text": "abc", "compare": "abd"})
    assert r.status_code == 200
    d = r.json()
    assert d["a"]["sha256"].startswith("ba7816bf")
    assert len(d["bitsA"]) == 256 and 0 < d["changedBits"] <= 256
    assert len(d["salted"]) == 2


def test_hash_too_long(client):
    assert client.post("/api/hash", json={"text": "x" * 2001}).status_code == 422


# ---------------------------------------------------------------- caesar
def test_caesar_ok(client):
    d = client.post("/api/caesar", json={"text": "Hello, World", "shift": 3}).json()
    assert d["result"] == "Khoor, Zruog"
    assert d["frequency"]["O"] == 3


def test_caesar_shift_out_of_range(client):
    assert client.post("/api/caesar", json={"text": "a", "shift": 26}).status_code == 422


# ---------------------------------------------------------------- xor
def test_xor_ascii_unchanged(client):
    d = client.post("/api/xor", json={"text": "Hi!", "key": "K"}).json()
    assert d["cipherHex"] == "03226a"
    first = d["rows"][0]
    assert first == {
        "char": "H", "keyChar": "K", "charBits": "01001000", "keyBits": "01001011",
        "xorBits": "00000011", "hex": "03", "back": "H",
    }


def test_xor_emoji_uses_utf8_bytes(client):
    d = client.post("/api/xor", json={"text": "😀", "key": "k"}).json()
    rows = d["rows"]
    assert len(rows) == 4  # U+1F600 is 4 bytes in UTF-8
    assert [r["char"] for r in rows] == ["\\xF0", "\\x9F", "\\x98", "\\x80"]
    for r in rows:
        assert len(r["hex"]) == 2
        assert int(r["xorBits"], 2) == int(r["hex"], 16)
        assert r["back"] == r["char"]
    assert d["cipherHex"] == "".join(r["hex"] for r in rows)


def test_xor_empty_key(client):
    assert client.post("/api/xor", json={"text": "a", "key": ""}).status_code == 422


# ---------------------------------------------------------------- rsa
def test_rsa_ok(client):
    d = client.post("/api/rsa", json={"p": 61, "q": 53, "message": 42}).json()
    assert d["n"] == 3233 and d["decrypted"] == 42 and d["signatureCheck"] == 42


def test_rsa_not_prime(client):
    r = client.post("/api/rsa", json={"p": 4, "q": 3, "message": 1})
    assert r.status_code == 400 and r.json()["detail"] == "p and q must both be prime"


def test_rsa_message_too_big(client):
    r = client.post("/api/rsa", json={"p": 61, "q": 53, "message": 3233})
    assert r.status_code == 400


def test_rsa_p_too_small_type(client):
    assert client.post("/api/rsa", json={"p": 1, "q": 3, "message": 1}).status_code == 422


def test_rsa_two_and_three_either_order(client):
    for p, q in ((2, 3), (3, 2)):
        r = client.post("/api/rsa", json={"p": p, "q": q, "message": 1})
        assert r.status_code == 400
        assert r.json()["detail"] == "These primes are too small: no valid public exponent exists"


# ---------------------------------------------------------------- dh
def test_dh_ok(client):
    d = client.post("/api/dh", json={"p": 23, "g": 5, "a": 6, "b": 15}).json()
    assert d["A"] == 8 and d["B"] == 19 and d["aliceSecret"] == d["bobSecret"] == 2


def test_dh_not_prime(client):
    assert client.post("/api/dh", json={"p": 24, "g": 5, "a": 6, "b": 15}).status_code == 400


# ---------------------------------------------------------------- password
def test_password_ok(client):
    d = client.post("/api/password", json={"password": "correct horse battery staple"}).json()
    assert d["entropy"] > 60 and d["isCommon"] is False


def test_password_common(client):
    d = client.post("/api/password", json={"password": "password"}).json()
    assert d["isCommon"] is True and d["score"] == 0


def test_password_too_long(client):
    assert client.post("/api/password", json={"password": "x" * 129}).status_code == 422


# ---------------------------------------------------------------- sqli
def test_sqli_tautology(client):
    d = client.post("/api/sqli", json={"username": "' OR '1'='1", "password": "x", "mode": "vulnerable"}).json()
    assert d["injected"] is True and len(d["rows"]) == 3


def test_sqli_safe_mode(client):
    d = client.post("/api/sqli", json={"username": "' OR '1'='1", "password": "x", "mode": "safe"}).json()
    assert d["injected"] is False and d["rows"] == []


def test_sqli_bad_mode(client):
    assert client.post("/api/sqli", json={"username": "a", "password": "b", "mode": "run"}).status_code == 422


# ---------------------------------------------------------------- xss
def test_xss_ok(client):
    d = client.post("/api/xss", json={"comment": "<script>alert(1)</script>"}).json()
    assert "&lt;script&gt;" in d["escapedHtml"] and d["findings"]


def test_xss_too_long(client):
    assert client.post("/api/xss", json={"comment": "x" * 501}).status_code == 422


# ---------------------------------------------------------------- jwt
def _token(client, secret="s3cret"):
    return client.post("/api/jwt/sign", json={"payload": {"sub": "alice"}, "secret": secret}).json()["token"]


def test_jwt_sign_and_verify(client):
    d = client.post("/api/jwt/verify", json={"token": _token(client), "secret": "s3cret"}).json()
    assert d["valid"] is True and d["payload"] == {"sub": "alice"}


def test_jwt_sign_empty_secret(client):
    assert client.post("/api/jwt/sign", json={"payload": {}, "secret": ""}).status_code == 422


def test_jwt_verify_wrong_secret(client):
    d = client.post("/api/jwt/verify", json={"token": _token(client), "secret": "nope"}).json()
    assert d["valid"] is False


def test_jwt_verify_two_parts(client):
    assert client.post("/api/jwt/verify", json={"token": "a.b", "secret": "s"}).status_code == 400


def test_jwt_verify_non_ascii_signature(client):
    h, p, _ = _token(client).split(".")
    r = client.post("/api/jwt/verify", json={"token": f"{h}.{p}.é", "secret": "s3cret"})
    assert r.status_code == 200 and r.json()["valid"] is False


# ---------------------------------------------------------------- static
def test_tls(client):
    d = client.get("/api/tls").json()
    assert d["steps"][0]["label"] == "ClientHello"


def test_health(client):
    assert client.get("/api/health").json() == {"ok": True}
