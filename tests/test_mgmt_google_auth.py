"""POST /api/auth/google — Lovable Cloud Google session exchange."""

from __future__ import annotations

import importlib
import json
import sys
import time
from types import SimpleNamespace

import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import ec
from fastapi.testclient import TestClient

AUTH_URL = "https://auth.example.test"
ISSUER = f"{AUTH_URL}/auth/v1"
SIGNING_KEY = ec.generate_private_key(ec.SECP256R1())
OTHER_KEY = ec.generate_private_key(ec.SECP256R1())


@pytest.fixture(scope="module")
def api(tmp_path_factory):
    users_file = tmp_path_factory.mktemp("g") / "google_users.json"
    users_file.write_text(json.dumps({"Boss@Example.com": "admin", "viewer@example.com": "viewer"}))
    mp = pytest.MonkeyPatch()
    # Placeholder Nutanix connection so the module imports without a real .env (CI).
    mp.setenv("NUTANIX_HOST", "prism.example.test")
    mp.setenv("NUTANIX_USERNAME", "test")
    mp.setenv("NUTANIX_PASSWORD", "test")
    mp.setenv("MGMT_JWT_SECRET", "test-secret-" + "x" * 32)
    local_users = users_file.with_name("users.json")
    local_users.write_text(json.dumps({"local": {"password_hash": "pbkdf2_sha256$1$00$00", "role": "viewer"}}))
    mp.setenv("MGMT_USERS_FILE", str(local_users))
    mp.setenv("MGMT_LOVABLE_AUTH_URL", AUTH_URL + "/")
    mp.setenv("MGMT_LOVABLE_AUTH_ISSUERS", "")
    mp.setenv("MGMT_GOOGLE_USERS_FILE", str(users_file))
    sys.modules.pop("management_api", None)
    mod = importlib.import_module("management_api")
    # Serve our test public key instead of fetching Lovable Cloud's.
    mp.setattr(
        mod._LOVABLE_JWKS,
        "get_signing_key_from_jwt",
        lambda token: SimpleNamespace(key=SIGNING_KEY.public_key()),
    )
    yield mod
    mp.undo()
    sys.modules.pop("management_api", None)


@pytest.fixture()
def client(api):
    return TestClient(api.app)


def make_token(
    email="boss@example.com",
    provider="google",
    key=SIGNING_KEY,
    exp_in=600,
    aud="authenticated",
    iss=ISSUER,
    **extra,
):
    now = int(time.time())
    claims = {
        "sub": "user-1",
        "email": email,
        "aud": aud,
        "iss": iss,
        "iat": now,
        "exp": now + exp_in,
        "app_metadata": {"provider": provider, "providers": [provider]},
        **extra,
    }
    return jwt.encode(claims, key, algorithm="ES256", headers={"kid": "k1"})


def post(client, token):
    return client.post("/api/auth/google", json={"id_token": token})


def test_allowed_google_user_gets_gateway_session(client, api):
    r = post(client, make_token(email="BOSS@example.com"))
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["username"] == "boss@example.com"
    assert body["role"] == "admin"
    assert body["token_type"] == "bearer"
    me = client.get("/api/me", headers={"Authorization": f"Bearer {body['access_token']}"})
    assert me.json() == {"username": "boss@example.com", "role": "admin"}


def test_role_comes_from_the_allow_list(client):
    assert post(client, make_token(email="viewer@example.com")).json()["role"] == "viewer"


def test_unlisted_email_is_refused(client):
    r = post(client, make_token(email="stranger@example.com"))
    assert r.status_code == 403
    assert "not allowed" in r.json()["detail"]


def test_expired_session_is_refused(client):
    r = post(client, make_token(exp_in=-60))
    assert r.status_code == 401
    assert "expired" in r.json()["detail"]


def test_forged_signature_is_refused(client):
    assert post(client, make_token(key=OTHER_KEY)).status_code == 401


def test_wrong_audience_or_issuer_is_refused(client):
    assert post(client, make_token(aud="anon")).status_code == 401
    assert post(client, make_token(iss="https://evil.test/auth/v1")).status_code == 401


def test_non_google_sign_in_is_refused(client):
    r = post(client, make_token(provider="email"))
    assert r.status_code == 403
    assert "Google" in r.json()["detail"]


def test_anonymous_session_is_refused(client):
    assert post(client, make_token(is_anonymous=True)).status_code == 403


def test_garbage_token_is_refused(client, api, monkeypatch):
    monkeypatch.setattr(
        api._LOVABLE_JWKS,
        "get_signing_key_from_jwt",
        lambda token: (_ for _ in ()).throw(jwt.PyJWKClientError("no kid")),
    )
    assert post(client, "not-a-jwt").status_code == 401


def test_unconfigured_route_answers_503(client, api, monkeypatch):
    monkeypatch.setattr(api, "_GOOGLE_USERS", {})
    assert post(client, make_token()).status_code == 503
