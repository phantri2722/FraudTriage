"""Password hashing and revocable, expiring browser sessions owned by the case service."""

import hashlib
import secrets
from collections.abc import Iterable
from datetime import UTC, datetime, timedelta

from fastapi import HTTPException
from sqlalchemy import delete, text
from sqlalchemy.orm import Session as DatabaseSession
from sqlalchemy.orm import sessionmaker

from app.auth.models import LoginAttempt, Session, User
from app.core.db import now

# Firebase Hosting forwards only this cookie name to Cloud Run rewrites.
COOKIE = "__session"
ITERATIONS = 600_000
DUMMY_HASH = f"pbkdf2_sha256${ITERATIONS}${'0' * 32}${'0' * 64}"


def aware(value: datetime) -> datetime:
    return value.replace(tzinfo=UTC) if value.tzinfo is None else value


def hash_password(password: str) -> str:
    salt = secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), bytes.fromhex(salt), ITERATIONS)
    return f"pbkdf2_sha256${ITERATIONS}${salt}${digest.hex()}"


def verify_password(password: str, encoded: str) -> bool:
    try:
        algorithm, iterations, salt, expected = encoded.split("$")
        if algorithm != "pbkdf2_sha256" or int(iterations) != ITERATIONS:
            return False
        actual = hashlib.pbkdf2_hmac("sha256", password.encode(), bytes.fromhex(salt), ITERATIONS)
        return secrets.compare_digest(actual.hex(), expected)
    except (ValueError, TypeError):
        return False


def digest_token(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def seed_users(
    factory: sessionmaker[DatabaseSession], credentials: Iterable[tuple[str, str, str]],
) -> None:
    with factory.begin() as session:
        for username, password, role in credentials:
            if not password:
                raise ValueError("Bootstrap user password is required")
            user = session.get(User, username)
            if user is None:
                session.add(User(username=username, password_hash=hash_password(password), role=role))
            elif not verify_password(password, user.password_hash) or user.role != role:
                user.password_hash = hash_password(password)
                user.role = role
                session.execute(delete(Session).where(Session.username == username))


def login(
    factory: sessionmaker[DatabaseSession], username: str, password: str, hours: int = 8,
) -> tuple[str, dict[str, str]]:
    denied = False
    token, csrf = secrets.token_urlsafe(32), secrets.token_hex(32)
    with factory.begin() as session:
        if session.bind.dialect.name == "postgresql":
            session.execute(text("SELECT pg_advisory_xact_lock(hashtextextended(:key,0))"),
                            {"key": f"login:{username}"})
        attempt = session.get(LoginAttempt, username, with_for_update=True)
        if attempt is None:
            attempt = LoginAttempt(username=username, failures=0, window_start=now())
            session.add(attempt)
        if now() - aware(attempt.window_start) >= timedelta(minutes=15):
            attempt.failures, attempt.window_start = 0, now()
        if attempt.failures >= 5:
            raise HTTPException(429, "Thử đăng nhập quá nhiều lần. Vui lòng thử lại sau.",
                                headers={"Retry-After": "900"})
        user = session.get(User, username)
        valid = verify_password(password, user.password_hash if user else DUMMY_HASH)
        if not valid or user is None or user.disabled:
            attempt.failures += 1
            denied = True
        else:
            attempt.failures = 0
            session.execute(delete(Session).where(Session.expires_at <= now()))
            session.add(Session(token_hash=digest_token(token), username=user.username,
                                csrf_token=csrf, expires_at=now() + timedelta(hours=hours)))
            identity = {"name": user.username, "role": user.role, "csrf_token": csrf}
    if denied:
        raise HTTPException(401, "Tên đăng nhập hoặc mật khẩu không đúng.")
    return token, identity


def session_identity(factory: sessionmaker[DatabaseSession], token: str) -> dict[str, str]:
    with factory() as session:
        record = session.get(Session, digest_token(token))
        if record is None or aware(record.expires_at) <= now():
            raise HTTPException(401, "Phiên đăng nhập đã hết hạn. Vui lòng đăng nhập lại.")
        user = session.get(User, record.username)
        if user is None or user.disabled:
            raise HTTPException(401, "Tài khoản không còn hoạt động.")
        return {"name": user.username, "role": user.role, "csrf_token": record.csrf_token}


def logout(factory: sessionmaker[DatabaseSession], token: str) -> None:
    with factory.begin() as session:
        session.execute(delete(Session).where(Session.token_hash == digest_token(token)))
