SECRET = "GEZDGNBVGY3TQOJQGEZDGNBVGY3TQOJQ"  # b"12345678901234567890", the RFC 6238 SHA-1 key


def totp(client, **body):
    return client.post("/api/totp", json={"secret": SECRET, **body})


def test_totp_rfc6238_vectors(client):
    # RFC 6238 appendix B lists 8-digit codes; the last six digits are the 6-digit code.
    vectors = {
        59: "287082",
        1111111109: "081804",
        1111111111: "050471",
        1234567890: "005924",
        2000000000: "279037",
    }
    for at, code in vectors.items():
        d = totp(client, at=at).json()
        assert d["code"] == code, at


def test_totp_fields(client):
    d = totp(client, at=59).json()
    assert d["counter"] == 1
    assert d["secondsLeft"] == 1
    assert len(d["hmac"]) == 40
    assert d["offset"] == int(d["hmac"][-1], 16)
    assert d["slice"] == d["hmac"][d["offset"] * 2:d["offset"] * 2 + 8]
    code = (int(d["slice"], 16) & 0x7FFFFFFF) % 1_000_000
    assert f"{code:06d}" == d["code"]


def test_totp_window(client):
    d = totp(client, at=59).json()
    assert [w["counter"] for w in d["window"]] == [0, 1, 2]
    assert d["window"][1]["code"] == d["code"]
    assert d["window"][2]["code"] == totp(client, at=60).json()["code"]
    # No negative counter at the start of time.
    d0 = totp(client, at=0).json()
    assert [w["counter"] for w in d0["window"]] == [0, 1]
    assert d0["secondsLeft"] == 30


def test_totp_defaults_to_now(client):
    import time

    d = totp(client).json()
    assert abs(d["counter"] - int(time.time()) // 30) <= 1
    assert 1 <= d["secondsLeft"] <= 30


def test_totp_ignores_spaces_case_and_padding(client):
    want = totp(client, at=59).json()["code"]
    spaced = " ".join(SECRET[i:i + 4] for i in range(0, len(SECRET), 4)).lower()
    assert client.post("/api/totp", json={"secret": spaced, "at": 59}).json()["code"] == want
    # A 16-character secret (10 bytes) also works, with or without padding.
    assert client.post("/api/totp", json={"secret": "JBSWY3DPEHPK3PXP", "at": 59}).status_code == 200
    assert client.post("/api/totp", json={"secret": "JBSWY3DPEHPK3PXP=", "at": 59}).status_code == 200


def test_totp_invalid_base32(client):
    bad = [
        "GEZDGNBVGY3TQOJ1",  # 1 is not Base32
        "GEZDGNBVGY3TQOJQ0",  # 0 is not Base32
        "GEZDGNBVGY3TQOJQG",  # 17 characters: not a valid Base32 length
        "ÉEZDGNBVGY3TQOJQ",  # non-ASCII
        "GEZDGNBVGY3TQOJ",  # 15 characters: too short
        "A" * 72,  # too long after removing spaces
        "    ",
        "GEZD=GNBVGY3TQOJQ",
    ]
    for s in bad:
        r = client.post("/api/totp", json={"secret": s, "at": 59})
        assert r.status_code == 400, s
        assert isinstance(r.json()["detail"], str)


def test_totp_limits(client):
    assert totp(client, at=0).status_code == 200
    assert totp(client, at=4102444800).status_code == 200
    assert totp(client, at=-1).status_code == 422
    assert totp(client, at=4102444801).status_code == 422
    assert totp(client, at=10 ** 30).status_code == 422
    assert totp(client, at="soon").status_code == 422
    assert totp(client, at=1.5).status_code == 422
    assert client.post("/api/totp", json={"secret": "", "at": 59}).status_code == 422
    assert client.post("/api/totp", json={"secret": "A" * 129, "at": 59}).status_code == 422
    assert client.post("/api/totp", json={"at": 59}).status_code == 422
