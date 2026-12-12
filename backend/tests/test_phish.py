import re
from urllib.parse import urlsplit

import pytest

from games import PHISH_ITEMS

FIELDS = {"from", "subject", "body", "link", "context"}
FICTIONAL_PHONE = re.compile(r"^\+1 \d{3}-555-01\d\d$")  # 555-0100..0199 is reserved for fiction
URL_RE = re.compile(r"https?://[^\s\"')]+")
EMAIL_RE = re.compile(r"[\w.+-]+@([\w.-]+)")


def reserved(host):
    host = host.lower().rstrip(".")
    if host == "example" or host.endswith(".example"):
        return True
    return any(host == d or host.endswith("." + d) for d in ("example.com", "example.net", "example.org"))


def check(client, **body):
    return client.post("/api/games/phish/check", json=body)


# ------------------------------------------------------------------ content
def test_item_counts_and_kinds():
    assert len(PHISH_ITEMS) == 12
    assert sum(it["isPhish"] for it in PHISH_ITEMS) == 6
    assert {it["kind"] for it in PHISH_ITEMS} == {"email", "sms", "login"}
    ids = [it["id"] for it in PHISH_ITEMS]
    assert len(set(ids)) == len(ids)
    for i in ids:
        assert re.fullmatch(r"[a-z0-9-]{1,40}", i)


def test_every_url_and_sender_uses_a_reserved_domain():
    for it in PHISH_ITEMS:
        if it["kind"] == "email":
            m = re.search(r"<([^>]+)>$", it["from"])
            assert m, it["id"]
            assert reserved(m.group(1).split("@")[1]), it["id"]
        elif it["kind"] == "sms":
            assert FICTIONAL_PHONE.match(it["from"]), it["id"]
        else:
            assert it["from"] == "", it["id"]
        if "link" in it:
            parts = urlsplit(it["link"]["url"])
            assert parts.scheme in ("http", "https"), it["id"]
            assert reserved(parts.hostname), it["id"]
        # Any URL, email address or bare domain mentioned anywhere must be reserved too.
        text = " ".join(str(v) for v in [it["context"], it["from"], it["subject"], it["body"],
                                          it.get("link", {}).get("text", "")]
                        + [c["why"] for c in it["clues"]])
        for url in URL_RE.findall(text):
            assert reserved(urlsplit(url).hostname), (it["id"], url)
        for host in EMAIL_RE.findall(text):
            assert reserved(host), (it["id"], host)
        for host in re.findall(r"\b(?:[a-z0-9-]+\.)+[a-z]{2,}\b", text.lower()):
            if host.endswith((".xlsx", ".pdf")):
                continue
            assert reserved(host), (it["id"], host)


def test_every_phishing_item_has_at_least_two_clues():
    for it in PHISH_ITEMS:
        assert len(it["clues"]) >= (2 if it["isPhish"] else 1), it["id"]


def test_clues_point_at_real_fields_and_quotes():
    for it in PHISH_ITEMS:
        assert it["summary"]
        for c in it["clues"]:
            assert c["field"] in FIELDS and c["why"], it["id"]
            if c["field"] == "link":
                assert "link" in it, it["id"]
            if c["field"] == "from":
                assert it["from"], it["id"]
            if "quote" in c:
                assert c["field"] == "body" and c["quote"] in it["body"], it["id"]


def test_ids_do_not_hint_at_the_answer():
    for it in PHISH_ITEMS:
        for word in ("phish", "legit", "fake", "real", "scam", "safe"):
            assert word not in it["id"], it["id"]


# ------------------------------------------------------------------ GET
def test_get_has_no_answers(client):
    r = client.get("/api/games/phish")
    assert r.status_code == 200
    items = r.json()["levels"]
    assert len(items) == 10
    assert [it["level"] for it in items] == list(range(1, 11))
    assert len({it["id"] for it in items}) == 10
    assert "isPhish" not in r.text and "clues" not in r.text and "summary" not in r.text
    for it in items:
        assert not set(it) & {"isPhish", "clues", "summary"}


def test_get_is_random():
    from fastapi.testclient import TestClient
    from main import app

    c = TestClient(app)
    orders = {tuple(it["id"] for it in c.get("/api/games/phish").json()["levels"]) for _ in range(10)}
    assert len(orders) > 1


# ------------------------------------------------------------------ check
@pytest.mark.parametrize("item", PHISH_ITEMS, ids=[it["id"] for it in PHISH_ITEMS])
def test_check_right_and_wrong(client, item):
    right = check(client, itemId=item["id"], isPhish=item["isPhish"]).json()
    assert right["correct"] is True
    assert right["isPhish"] is item["isPhish"]
    assert right["clues"] == item["clues"]
    assert right["explanation"].startswith("Right")
    wrong = check(client, itemId=item["id"], isPhish=not item["isPhish"]).json()
    assert wrong["correct"] is False
    assert wrong["isPhish"] is item["isPhish"]
    assert wrong["clues"] == item["clues"]
    assert wrong["explanation"].startswith("Not quite")


def test_check_unknown_item(client):
    r = check(client, itemId="no-such-item", isPhish=True)
    assert r.status_code == 404
    assert r.json()["detail"] == "Unknown item"


@pytest.mark.parametrize("body", [
    {"itemId": "parcel-sms"},
    {"isPhish": True},
    {"itemId": "", "isPhish": True},
    {"itemId": "x" * 41, "isPhish": True},
    {"itemId": "Parcel SMS", "isPhish": True},
    {"itemId": "../etc", "isPhish": True},
    {"itemId": 5, "isPhish": True},
    {"itemId": "parcel-sms", "isPhish": "maybe"},
    {"itemId": "parcel-sms", "isPhish": None},
    {"level": 1, "isPhish": True},
])
def test_check_invalid_input(client, body):
    assert check(client, **body).status_code == 422


def test_check_malformed_json(client):
    r = client.post("/api/games/phish/check", content="{", headers={"Content-Type": "application/json"})
    assert r.status_code == 422
