"""Inputs that used to crash the server with a 500 (found in review)."""
import base64

import pytest

SURROGATE = '"ab\\ud800cd"'  # a lone surrogate: valid JSON, not encodable as UTF-8


def post_raw(client, path, raw):
    return client.post(path, content=raw, headers={"content-type": "application/json"})


@pytest.mark.parametrize("path,body", [
    ("/api/hash", '{"text":%s}'),
    ("/api/password", '{"password":%s}'),
    ("/api/kdf", '{"password":%s,"iterations":10}'),
    ("/api/xor", '{"text":%s,"key":"k"}'),
    ("/api/jwt/sign", '{"payload":{},"secret":%s}'),
    ("/api/totp", '{"secret":%s}'),
])
def test_lone_surrogate_is_400(client, path, body):
    r = post_raw(client, path, body % SURROGATE)
    assert r.status_code in (400, 422), r.text


def b64(s):
    return base64.urlsafe_b64encode(s.encode()).rstrip(b"=").decode()


def test_jwt_verify_nan_payload_is_400(client):
    token = "%s.%s.sig" % (b64('{"alg":"HS256"}'), b64('{"a":NaN}'))
    r = client.post("/api/jwt/verify", json={"token": token, "secret": "s"})
    assert r.status_code == 400


def test_jwt_sign_nan_payload_is_400(client):
    r = post_raw(client, "/api/jwt/sign", '{"payload":{"a":NaN},"secret":"s"}')
    assert r.status_code == 400
