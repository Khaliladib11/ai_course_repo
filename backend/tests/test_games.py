import pytest

from games import CAESAR_LEVELS, caesar_shift

SHIFTS = {1: 3, 2: 11, 3: 19}


def check(client, **body):
    return client.post("/api/games/caesar/check", json=body)


def test_caesar_get_has_no_answers(client):
    r = client.get("/api/games/caesar")
    assert r.status_code == 200
    levels = r.json()["levels"]
    assert [lv["level"] for lv in levels] == [1, 2, 3]
    assert [lv["preview"] for lv in levels] == [True, True, False]
    text = r.text.upper()
    for lv in levels:
        assert set(lv) == {"level", "ciphertext", "preview"}
        assert caesar_shift(lv["ciphertext"], -SHIFTS[lv["level"]]) not in text
    assert "SHIFT" not in text and "PLAIN" not in text


@pytest.mark.parametrize("level,shift", sorted(SHIFTS.items()))
def test_caesar_correct(client, level, shift):
    d = check(client, level=level, shift=shift).json()
    assert d["correct"] is True
    assert d["explanation"]
    assert d["plaintext"] == caesar_shift(CAESAR_LEVELS[level - 1]["ciphertext"], -shift)


def test_caesar_plaintexts_are_english():
    plains = [caesar_shift(lv["ciphertext"], -SHIFTS[lv["level"]]) for lv in CAESAR_LEVELS]
    assert plains == [
        "MEET ME AT THE LIBRARY",
        "NEVER REUSE THE SAME PASSWORD ON TWO SITES",
        "THE ENEMY KNOWS THE SYSTEM SO KEEP ONLY THE KEY SECRET",
    ]


def test_caesar_most_common_letter_is_e():
    for lv in CAESAR_LEVELS:
        letters = [c for c in lv["ciphertext"] if c.isalpha()]
        top = max(set(letters), key=letters.count)
        assert caesar_shift(top, -lv["shift"]) == "E"


def test_caesar_wrong_gives_hint_not_answer(client):
    d = check(client, level=1, shift=4).json()
    assert d["correct"] is False
    assert "plaintext" not in d
    assert "3" not in d["explanation"] and "LIBRARY" not in d["explanation"].upper()


def test_caesar_unknown_level(client):
    assert check(client, level=4, shift=3).status_code == 404
    assert check(client, level=100, shift=3).status_code == 404


@pytest.mark.parametrize("body", [
    {"level": 1, "shift": 26},
    {"level": 1, "shift": -1},
    {"level": 0, "shift": 3},
    {"level": 101, "shift": 3},
    {"level": 1},
    {"shift": 3},
    {"level": 1, "shift": "x"},
    {"level": 10**30, "shift": 3},
])
def test_caesar_invalid_input(client, body):
    assert client.post("/api/games/caesar/check", json=body).status_code == 422


def test_unknown_game(client):
    assert client.get("/api/games/nope").status_code == 404


# ---------------------------------------------------------------- Break the Key
from games import RSA_LEVELS  # noqa: E402

RSA_TABLE = [  # level, p, q, n, e, cipher, message (from tasks/task10.md)
    (1, 3, 11, 33, 17, 28, 7),
    (2, 61, 53, 3233, 257, 1512, 1234),
    (3, 7919, 6841, 54173879, 65537, 51792537, 20251234),
]


def rsa_check(client, **body):
    return client.post("/api/games/rsa/check", json=body)


@pytest.mark.parametrize("level,p,q,n,e,cipher,message", RSA_TABLE)
def test_rsa_table_recomputed(level, p, q, n, e, cipher, message):
    assert p * q == n
    phi = (p - 1) * (q - 1)
    d = pow(e, -1, phi)
    assert (e * d) % phi == 1
    assert pow(message, e, n) == cipher
    assert pow(cipher, d, n) == message
    lv = RSA_LEVELS[level - 1]
    assert (lv["level"], lv["p"], lv["q"], lv["n"], lv["e"], lv["cipher"], lv["message"]) == \
        (level, p, q, n, e, cipher, message)


def test_rsa_get_has_no_secrets(client):
    r = client.get("/api/games/rsa")
    assert r.status_code == 200
    levels = r.json()["levels"]
    assert [lv["level"] for lv in levels] == [1, 2, 3]
    for lv, (level, p, q, n, e, cipher, message) in zip(levels, RSA_TABLE):
        assert lv == {"level": level, "n": n, "e": e, "cipher": cipher}
    text = r.text
    for word in ("\"p\"", "\"q\"", "\"d\"", "phi", "message"):
        assert word not in text
    values = {v for lv in levels for k, v in lv.items() if k != "level"}
    for _, p, q, n, e, _, message in RSA_TABLE:
        d = pow(e, -1, (p - 1) * (q - 1))
        assert not values & {p, q, d, message}


@pytest.mark.parametrize("level,p,q,n,e,cipher,message", RSA_TABLE)
def test_rsa_either_factor_wins(client, level, p, q, n, e, cipher, message):
    phi = (p - 1) * (q - 1)
    for f in (p, q):
        d = rsa_check(client, level=level, factor=f).json()
        assert d["correct"] is True and d["explanation"]
        assert (d["p"], d["q"], d["phi"], d["d"], d["message"]) == (p, q, phi, pow(e, -1, phi), message)


@pytest.mark.parametrize("level,n", [(row[0], row[3]) for row in RSA_TABLE])
def test_rsa_n_is_not_a_factor(client, level, n):
    d = rsa_check(client, level=level, factor=n).json()
    assert d["correct"] is False
    assert "message" not in d and "d" not in d


def test_rsa_one_is_rejected(client):
    assert rsa_check(client, level=1, factor=1).status_code == 422


def test_rsa_wrong_gives_hint_not_answer(client):
    d = rsa_check(client, level=2, factor=7).json()
    assert d["correct"] is False
    assert set(d) == {"correct", "explanation"}
    assert "remainder" in d["explanation"]
    for secret in ("61", "53", "1234"):
        assert secret not in d["explanation"]
    big = rsa_check(client, level=1, factor=100).json()
    assert big["correct"] is False and "smaller" in big["explanation"]


def test_rsa_unknown_level(client):
    assert rsa_check(client, level=4, factor=3).status_code == 404


@pytest.mark.parametrize("body", [
    {"level": 1, "factor": 0},
    {"level": 1, "factor": -3},
    {"level": 1, "factor": 100_000_001},
    {"level": 1, "factor": 10**40},
    {"level": 1, "factor": "x"},
    {"level": 1, "factor": 3.5},
    {"level": 0, "factor": 3},
    {"level": 101, "factor": 3},
    {"level": 1},
    {"factor": 3},
])
def test_rsa_invalid_input(client, body):
    assert client.post("/api/games/rsa/check", json=body).status_code == 422
