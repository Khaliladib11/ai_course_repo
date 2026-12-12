SALT = "00112233445566778899aabbccddeeff"


def kdf(client, **body):
    return client.post("/api/kdf", json={"password": "hunter2", **body})


def test_kdf_default_salt_is_random(client):
    a = kdf(client, iterations=1000).json()
    b = kdf(client, iterations=1000).json()
    assert len(a["salt"]) == 32 and a["salt"] != b["salt"]


def test_kdf_same_input_same_hash(client):
    a = kdf(client, iterations=1000, salt=SALT).json()
    b = kdf(client, iterations=1000, salt=SALT).json()
    assert a["pbkdf2"]["hash"] == b["pbkdf2"]["hash"]
    assert a["sha256"]["hash"] == b["sha256"]["hash"]


def test_kdf_matches_stdlib(client):
    import hashlib

    d = kdf(client, iterations=1000, salt=SALT).json()
    salt = bytes.fromhex(SALT)
    assert d["pbkdf2"]["hash"] == hashlib.pbkdf2_hmac("sha256", b"hunter2", salt, 1000).hex()
    assert d["sha256"]["hash"] == hashlib.sha256(salt + b"hunter2").hexdigest()


def test_kdf_salt_changes_both_hashes(client):
    a = kdf(client, iterations=1000, salt=SALT).json()
    b = kdf(client, iterations=1000, salt="ff" * 16).json()
    assert a["pbkdf2"]["hash"] != b["pbkdf2"]["hash"]
    assert a["sha256"]["hash"] != b["sha256"]["hash"]


def test_kdf_iteration_limits(client):
    assert kdf(client, iterations=1).status_code == 200
    assert kdf(client, iterations=1_000_000).status_code == 200
    assert kdf(client, iterations=0).status_code == 422
    assert kdf(client, iterations=1_000_001).status_code == 422


def test_kdf_slowdown_grows_with_iterations(client):
    low = kdf(client, iterations=10_000, salt=SALT).json()["slowdown"]
    high = kdf(client, iterations=200_000, salt=SALT).json()["slowdown"]
    assert high > low * 5


def test_kdf_attacker_rates(client):
    d = kdf(client, iterations=1000).json()
    for a in d["attacker"]:
        assert a["guessesPerSecSlow"] == a["guessesPerSecFast"] / 1000


def test_kdf_invalid_salt(client):
    for bad in ("xyz", "abc", ""):
        r = kdf(client, iterations=10, salt=bad)
        assert r.status_code == 400, bad


def test_kdf_password_limits(client):
    assert client.post("/api/kdf", json={"password": "", "iterations": 10}).status_code == 422
    assert client.post("/api/kdf", json={"password": "x" * 65, "iterations": 10}).status_code == 422
