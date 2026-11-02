from datetime import timedelta
from types import SimpleNamespace

import pytest
from app.auth.dependencies import check_origin
from app.auth.models import Session, User
from app.auth.service import COOKIE, digest_token, hash_password, seed_users, verify_password
from app.core.config import Settings
from app.core.db import Base, now
from app.main import create_app
from fastapi import HTTPException, Request
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker


@pytest.fixture
def authenticated_app(tmp_path):
    engine = create_engine(f"sqlite:///{tmp_path / 'auth.db'}", connect_args={"check_same_thread": False})
    Base.metadata.create_all(engine)
    factory = sessionmaker(engine, expire_on_commit=False)
    seed_users(factory, [("analyst", "Analyst@123", "analyst"), ("lead", "Lead@123", "lead")])
    config = Settings(service="cases", analyst_api_key="", lead_api_key="", internal_api_key="")
    app = create_app(config, factory)
    with TestClient(app) as client:
        yield client, factory


def test_salted_password_hashes_are_not_plaintext():
    first, second = hash_password("password"), hash_password("password")
    assert first != second and "password" not in first
    assert verify_password("password", first)
    assert not verify_password("wrong", first)


def test_login_persists_cookie_and_enforces_csrf_and_logout(authenticated_app):
    client, factory = authenticated_app
    assert COOKIE == "__session"
    response = client.post("/auth/login", json={"username": "analyst", "password": "Analyst@123", "role": "lead"})
    assert response.status_code == 200
    identity = response.json()
    assert identity["name"] == "analyst" and identity["role"] == "analyst"
    cookie = response.headers["set-cookie"].lower()
    assert "httponly" in cookie and "samesite=lax" in cookie
    token = client.cookies.get(COOKIE)
    with factory() as session:
        record = session.get(Session, digest_token(token))
        assert record and record.token_hash != token
        assert session.get(User, "analyst").password_hash != "Analyst@123"
    assert client.get("/auth/me").json()["name"] == "analyst"
    assert client.get("/cases").status_code == 200
    assert client.post("/auth/logout").status_code == 403
    csrf = {"X-CSRF-Token": identity["csrf_token"]}
    assert client.post("/auth/logout", headers=csrf).status_code == 204
    assert client.get("/cases").status_code == 401
    client.cookies.set(COOKIE, token)
    assert client.get("/auth/me").status_code == 401


def test_failed_login_is_generic_and_rate_limit_is_durable(authenticated_app):
    client, factory = authenticated_app
    for _ in range(5):
        response = client.post("/auth/login", json={"username": "analyst", "password": "wrong"})
        assert response.status_code == 401
    assert client.post("/auth/login", json={"username": "analyst", "password": "Analyst@123"}).status_code == 429
    assert client.get("/cases").status_code == 401


def test_expired_and_disabled_sessions_rejected(authenticated_app):
    client, factory = authenticated_app
    client.post("/auth/login", json={"username": "lead", "password": "Lead@123"})
    with factory.begin() as session:
        session.scalar(select(Session)).expires_at = now() - timedelta(seconds=1)
    assert client.get("/auth/me").status_code == 401
    client.post("/auth/login", json={"username": "lead", "password": "Lead@123"})
    with factory.begin() as session:
        session.get(User, "lead").disabled = True
    assert client.get("/cases").status_code == 401


def test_cross_origin_login_and_authenticated_write_rejected(authenticated_app):
    client, _ = authenticated_app
    login = {"username": "analyst", "password": "Analyst@123"}
    assert client.post("/auth/login", json=login, headers={"Origin": "https://other.example"}).status_code == 403
    user = client.post("/auth/login", json=login).json()
    assert client.post("/auth/logout", headers={"Origin": "https://other.example",
        "X-CSRF-Token": user["csrf_token"]}).status_code == 403


def test_configured_https_origin_works_behind_http_proxy():
    app = SimpleNamespace(state=SimpleNamespace(config=Settings(public_origin="https://fraudtriage.example")))

    def request(origin):
        return Request({"type": "http", "method": "POST", "path": "/auth/login",
            "scheme": "http", "server": ("internal-proxy", 80), "app": app,
            "headers": [(b"host", b"internal-proxy"), (b"origin", origin.encode())]})

    check_origin(request("https://fraudtriage.example"))
    with pytest.raises(HTTPException) as error:
        check_origin(request("https://other.example"))
    assert error.value.status_code == 403


def test_password_change_revokes_sessions(authenticated_app):
    client, factory = authenticated_app
    client.post("/auth/login", json={"username": "lead", "password": "Lead@123"})
    seed_users(factory, [("lead", "NewPassword@123", "lead")])
    assert client.get("/auth/me").status_code == 401
    assert client.post("/auth/login", json={"username": "lead", "password": "Lead@123"}).status_code == 401
    assert client.post("/auth/login", json={"username": "lead", "password": "NewPassword@123"}).status_code == 200
