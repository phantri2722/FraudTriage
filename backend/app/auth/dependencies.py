import secrets
from dataclasses import dataclass

from fastapi import Header, HTTPException

from app.core.config import settings


@dataclass
class Principal:
    name: str
    role: str


def principal(authorization: str = Header(default="")):
    token = authorization.removeprefix("Bearer ")
    config = settings()
    for name, value in [("ingest", config.ingest_api_key), ("analyst", config.analyst_api_key),
                        ("lead", config.lead_api_key), ("internal", config.internal_api_key)]:
        expected = value.get_secret_value()
        if expected and secrets.compare_digest(token, expected):
            return Principal(name, name)
    raise HTTPException(401, "Valid bearer credential required")


def require(user, *roles):
    if user.role not in roles:
        raise HTTPException(403, "Role is not permitted")
