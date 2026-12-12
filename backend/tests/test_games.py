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
# ---------------------------------------------------------------- SQL Injection Escape Room
from games import SQLI_NOT_UNDERSTOOD, sqli_filter_blocks  # noqa: E402
from sqli_sim import FAKE_USERS  # noqa: E402


def sqli(client, **body):
    return client.post("/api/games/sqli/check", json=body)


def test_sqli_get_has_no_answers(client):
    r = client.get("/api/games/sqli")
    assert r.status_code == 200
    levels = r.json()["levels"]
    assert [lv["level"] for lv in levels] == [1, 2, 3, 4, 5]
    assert [lv["filter"] for lv in levels] == [False, False, False, True, False]
    for lv in levels:
        assert "win" not in lv and "answer" not in lv
    assert [c["id"] for c in levels[4]["choices"]] == ["block_or", "hide_errors", "limit_length", "parameterized"]
    for u in FAKE_USERS:
        assert u["password"] not in r.text


@pytest.mark.parametrize("level,username,password", [
    (1, "O'Brien", "x"),
    (2, "admin'--", "x"),
    (3, "anyone", "' OR '1'='1"),
    (4, "anyone", "' OR 'a'='a"),
])
def test_sqli_example_solutions(client, level, username, password):
    d = sqli(client, level=level, username=username, password=password).json()
    assert d["correct"] is True
    assert d["explanation"]
    assert d["segments"] and any(s["type"] == "injected" for s in d["segments"])
    assert d["blocked"] is False


def test_sqli_level2_returns_only_admin(client):
    d = sqli(client, level=2, username="admin'--", password="x").json()
    assert d["users"] == ["admin"]


def test_sqli_level3_returns_usernames_not_passwords(client):
    r = sqli(client, level=3, username="anyone", password="' OR '1'='1")
    assert r.json()["users"] == ["admin", "alice", "bob"]
    for u in FAKE_USERS:
        assert u["password"] not in r.text
    assert "rows" not in r.json()


@pytest.mark.parametrize("level,username,password", [
    (1, "alice", "wonderland"),
    (2, "alice'--", "x"),
    (3, "admin'--", "x"),
    (4, "alice", "guess"),
])
def test_sqli_wrong_answers(client, level, username, password):
    d = sqli(client, level=level, username=username, password=password).json()
    assert d["correct"] is False
    assert d["explanation"]
    # A hint, never the example solution.
    for payload in ("O'Brien", "admin'--", "' OR '1'='1", "' OR 'a'='a"):
        assert payload not in d["explanation"]


def test_sqli_level2_real_password_does_not_win(client):
    d = sqli(client, level=2, username="admin", password="S3cure!Admin").json()
    assert d["correct"] is False
    assert d["injected"] is False and d["users"] == ["admin"]
    assert "real password" in d["explanation"]


def test_sqli_level2_tautology_does_not_win(client):
    d = sqli(client, level=2, username="anyone", password="' OR '1'='1").json()
    assert d["correct"] is False and len(d["users"]) == 3


@pytest.mark.parametrize("username,password", [
    ("anyone", "' OR '1'='1"),       # digit
    ("admin'--", "x"),               # --
    ("bob42", "x"),                  # digit in the username
    ("anyone", "' OR 'a'='a' --"),   # --
])
def test_sqli_level4_filter_blocks(client, username, password):
    d = sqli(client, level=4, username=username, password=password).json()
    assert d["correct"] is False and d["blocked"] is True
    assert d["segments"] == [] and d["users"] == []


def test_sqli_filter_function():
    assert sqli_filter_blocks("1") and sqli_filter_blocks("a--b")
    assert not sqli_filter_blocks("' OR 'a'='a") and not sqli_filter_blocks("a-b")


def test_sqli_level3_same_payload_passes_without_filter(client):
    assert sqli(client, level=3, username="x", password="' OR '1'='1").json()["correct"] is True


@pytest.mark.parametrize("level,username,password", [
    (3, "x", "' OR 2>1 --"),
    (2, "admin", "x' OR 2>1 --"),   # the simulator would return only admin here
    (4, "x", "' OR 'b'>'a"),
])
def test_sqli_not_understood(client, level, username, password):
    d = sqli(client, level=level, username=username, password=password).json()
    assert d["correct"] is False
    assert d["explanation"] == SQLI_NOT_UNDERSTOOD


def test_sqli_level5_correct(client):
    d = sqli(client, level=5, choice="parameterized").json()
    assert d["correct"] is True and d["explanation"]


@pytest.mark.parametrize("choice", ["block_or", "hide_errors", "limit_length"])
def test_sqli_level5_wrong(client, choice):
    d = sqli(client, level=5, choice=choice).json()
    assert d["correct"] is False
    assert d["explanation"] and "parameterized" not in d["explanation"].lower()
    # Players can jump to level 5, so it must not spoil the earlier levels.
    for payload in ("O'Brien", "admin'--", "' OR '1'='1", "' OR 'a'='a"):
        assert payload not in d["explanation"]


def test_sqli_level5_explanations_differ(client):
    texts = {sqli(client, level=5, choice=c).json()["explanation"] for c in ["block_or", "hide_errors", "limit_length"]}
    assert len(texts) == 3


@pytest.mark.parametrize("body", [
    {"level": 1, "username": "a"},
    {"level": 1, "password": "a"},
    {"level": 1, "choice": "parameterized"},
    {"level": 5},
    {"level": 5, "username": "a", "password": "b"},
])
def test_sqli_missing_fields_are_400(client, body):
    r = client.post("/api/games/sqli/check", json=body)
    assert r.status_code == 400 and isinstance(r.json()["detail"], str)


@pytest.mark.parametrize("body", [
    {"level": 1, "username": "a" * 201, "password": "x"},
    {"level": 1, "username": "a", "password": "x" * 201},
    {"level": 5, "choice": "nope"},
    {"level": 0, "username": "a", "password": "b"},
    {"level": 101, "choice": "parameterized"},
    {"level": 1, "username": 5, "password": "b"},
    {"level": 1, "username": ["a"], "password": "b"},
    {"username": "a", "password": "b"},
])
def test_sqli_invalid_input(client, body):
    assert client.post("/api/games/sqli/check", json=body).status_code == 422


def test_sqli_unknown_level(client):
    assert sqli(client, level=6, choice="parameterized").status_code == 404


@pytest.mark.parametrize("u,p", [
    ("", ""), ("'", "'"), ("--", "--"), ("'" * 200, "-" * 200), ("\u0000'‮", "é' OR 'é'='é"),
    ("' OR ''='", "x"), ("admin'/*", "*/--"),
])
def test_sqli_odd_input_never_500(client, u, p):
    for level in (1, 2, 3, 4):
        assert sqli(client, level=level, username=u, password=p).status_code == 200


def test_sqli_max_length_input_accepted(client):
    assert sqli(client, level=1, username="a" * 200, password="b" * 200).status_code == 200
