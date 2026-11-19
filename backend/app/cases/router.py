from typing import Any, Literal

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from pydantic import BaseModel, Field
from sqlalchemy import case, func, select

from app.auth.dependencies import Principal, principal, require
from app.cases.models import Case
from app.cases.service import Action, act, requeue_brief, view

router = APIRouter(prefix="/cases", tags=["cases"])


class BriefRetry(BaseModel):
    expected_version: int = Field(ge=1)


@router.post("/{case_id}/brief/retry", status_code=202)
def retry_brief(case_id: str, body: BriefRetry, request: Request,
                user: Principal = Depends(principal)) -> dict[str, Any]:
    require(user, "analyst", "lead")
    with request.app.state.factory.begin() as session:
        row = session.get(Case, case_id, with_for_update=True)
        if row is None:
            raise HTTPException(404, "Case not found")
        if row.version != body.expected_version:
            raise HTTPException(409, "Case changed; reload and retry with current version")
        requeue_brief(session, row, user.name)
        return view(session, row, include_audit=True)


@router.get("")
def listing(request: Request, user: Principal = Depends(principal),
            status: Literal["open", "investigating", "awaiting_info", "escalated", "closed"] | None = None,
            priority: Literal["high", "medium", "exception"] | None = None,
            assignee: str | None = None, page: int = Query(1, ge=1),
            sort: Literal["priority", "newest", "oldest"] = "priority",
            page_size: int = Query(25, ge=1, le=100)) -> dict[str, Any]:
    require(user, "analyst", "lead")
    filters = []
    for key, value in [("status", status), ("priority", priority), ("assignee", assignee)]:
        if value is not None:
            filters.append(Case.data[key].as_string() == value)
    order = case((Case.data["priority"].as_string() == "high", 0),
                 (Case.data["priority"].as_string() == "exception", 1), else_=2)
    ordering = {
        "priority": (order, Case.created_at, Case.id),
        "newest": (Case.created_at.desc(), Case.id.desc()),
        "oldest": (Case.created_at.asc(), Case.id.asc()),
    }[sort]
    with request.app.state.factory() as session:
        total = session.scalar(select(func.count()).select_from(Case).where(*filters))
        rows = session.scalars(select(Case).where(*filters).order_by(*ordering)
                .offset((page - 1) * page_size).limit(page_size))
        return {"items": [view(session, r) for r in rows], "total": total,
                "page": page, "page_size": page_size}


@router.get("/{case_id}")
def detail(case_id: str, request: Request, user: Principal = Depends(principal)) -> dict[str, Any]:
    require(user, "analyst", "lead")
    with request.app.state.factory() as session:
        row = session.get(Case, case_id)
        if not row:
            raise HTTPException(404, "Case not found")
        return view(session, row, include_audit=True)


@router.post("/{case_id}/actions")
def action(
    case_id: str, body: Action, request: Request, user: Principal = Depends(principal),
) -> dict[str, Any]:
    return act(request.app.state.factory, case_id, body, user)
