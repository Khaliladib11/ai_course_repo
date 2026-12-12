import itertools

import pytest


def csrf(client, method="POST", sameSite="none", csrfToken=False):
    return client.post("/api/csrf", json={"method": method, "sameSite": sameSite, "csrfToken": csrfToken})


WORKS = {("GET", "none"), ("POST", "none"), ("GET", "lax")}


@pytest.mark.parametrize(
    "method,same_site,token",
    list(itertools.product(["GET", "POST"], ["none", "lax", "strict"], [False, True])),
)
def test_csrf_all_combinations(client, method, same_site, token):
    r = csrf(client, method, same_site, token)
    assert r.status_code == 200
    d = r.json()
    cookie = same_site == "none" or (same_site == "lax" and method == "GET")
    assert d["cookieSent"] is cookie
    assert d["attackWorked"] is ((method, same_site) in WORKS and not token)
    assert d["status"] == (401 if not cookie else 403 if token else 200)
    assert ("Cookie: session=" in d["request"]) is cookie
    assert d["request"].startswith(method + " ")
    assert d["steps"] and all(set(s) == {"title", "detail"} for s in d["steps"])
    assert d["explanation"]


def test_csrf_attack_works_in_exactly_three(client):
    worked = [
        (m, s, t)
        for m, s, t in itertools.product(["GET", "POST"], ["none", "lax", "strict"], [False, True])
        if csrf(client, m, s, t).json()["attackWorked"]
    ]
    assert sorted(worked) == sorted([("GET", "none", False), ("POST", "none", False), ("GET", "lax", False)])


def test_csrf_messages(client):
    assert "doesn't know who you are" in csrf(client, "POST", "strict").json()["explanation"]
    assert "no valid token" in csrf(client, "POST", "none", True).json()["explanation"]


def test_csrf_invalid_input(client):
    for body in (
        {"method": "PUT", "sameSite": "none", "csrfToken": False},
        {"method": "get", "sameSite": "none", "csrfToken": False},
        {"method": "GET", "sameSite": "loose", "csrfToken": False},
        {"method": "GET", "sameSite": "none", "csrfToken": "maybe"},
        {"method": "GET" * 1000, "sameSite": "none", "csrfToken": False},
        {"sameSite": "none", "csrfToken": False},
        {},
    ):
        assert client.post("/api/csrf", json=body).status_code == 422, body
