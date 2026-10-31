from typing import Any

from fastapi import APIRouter, Depends, Request, Response
from pydantic import BaseModel, Field, SecretStr, field_validator

from app.auth.dependencies import Principal, principal
from app.auth.service import COOKIE, login, logout, session_identity

router = APIRouter(prefix="/auth", tags=["authentication"])


class Credentials(BaseModel):
    username: str = Field(min_length=1, max_length=64, pattern=r"^[A-Za-z0-9_.-]+$")
    password: SecretStr = Field(min_length=1, max_length=256)

    @field_validator("username", mode="before")
    @classmethod
    def normalize(cls, value: Any) -> Any:
        return value.strip().lower() if isinstance(value, str) else value


@router.post("/login")
def sign_in(body: Credentials, request: Request, response: Response) -> dict[str, str]:
    from app.auth.dependencies import check_origin
    check_origin(request)
    config = request.app.state.config
    token, user = login(request.app.state.factory, body.username, body.password.get_secret_value(),
                        config.session_hours)
    response.set_cookie(COOKIE, token, httponly=True, samesite="lax",
                        secure=config.session_cookie_secure, max_age=config.session_hours * 3600,
                        path="/")
    response.headers["Cache-Control"] = "no-store"
    return user


@router.get("/me")
def current(
    request: Request, response: Response, user: Principal = Depends(principal),
) -> dict[str, str]:
    response.headers["Cache-Control"] = "no-store"
    token = request.cookies.get(COOKIE)
    return session_identity(request.app.state.factory, token) if token else {
        "name": user.name, "role": user.role,
    }


@router.post("/logout", status_code=204)
def sign_out(
    request: Request, response: Response, user: Principal = Depends(principal),
) -> None:
    token = request.cookies.get(COOKIE)
    if token:
        logout(request.app.state.factory, token)
    response.delete_cookie(COOKIE, path="/")
    response.headers["Cache-Control"] = "no-store"
