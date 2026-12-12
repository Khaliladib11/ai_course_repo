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
