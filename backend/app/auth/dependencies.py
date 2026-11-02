import secrets
from dataclasses import dataclass

import httpx
from fastapi import Header, HTTPException, Request

from app.auth.service import COOKIE, session_identity


@dataclass
class Principal:
    name: str
    role: str


def check_origin(request: Request) -> None:
    origin = request.headers.get("origin")
    expected = request.app.state.config.public_origin or f"{request.url.scheme}://{request.headers.get('host')}"
    if origin and origin != expected:
        raise HTTPException(403, "Cross-origin request rejected")


def principal(request: Request, authorization: str = Header(default="")) -> Principal:
    token = authorization.removeprefix("Bearer ")
    config = request.app.state.config
    for name, value in [("ingest", config.ingest_api_key), ("analyst", config.analyst_api_key),
                        ("lead", config.lead_api_key), ("internal", config.internal_api_key)]:
        expected = value.get_secret_value()
        if expected and secrets.compare_digest(token.encode(), expected.encode()):
            return Principal(name, name)
    session_token = request.cookies.get(COOKIE)
    if session_token:
        if config.service == "cases":
            identity = session_identity(request.app.state.factory, session_token)
        else:
            try:
                response = httpx.get(f"{config.case_url}/auth/me", cookies={COOKIE: session_token}, timeout=3)
            except httpx.RequestError:
                raise HTTPException(503, "Authentication service unavailable") from None
            if response.status_code == 401:
                raise HTTPException(401, "Session expired")
            if response.status_code != 200:
                raise HTTPException(503, "Authentication service unavailable")
            identity = response.json()
        if request.method not in {"GET", "HEAD", "OPTIONS"}:
            check_origin(request)
            csrf = request.headers.get("x-csrf-token", "")
            if not csrf or not secrets.compare_digest(csrf.encode(), identity["csrf_token"].encode()):
                raise HTTPException(403, "Invalid CSRF token")
        return Principal(identity["name"], identity["role"])
    raise HTTPException(401, "Valid bearer credential required")


def require(user: Principal, *roles: str) -> None:
    if user.role not in roles:
        raise HTTPException(403, "Role is not permitted")
