from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from sqlalchemy import case, func, select

from app.auth.dependencies import principal, require
from app.cases.service import Action, act, view
from app.core.db import Record

router = APIRouter(prefix="/cases", tags=["cases"])


@router.get("")
def listing(request: Request, user=Depends(principal),
            status: Literal["open", "investigating", "awaiting_info", "escalated", "closed"] | None = None,
            priority: Literal["high", "medium", "exception"] | None = None,
            assignee: str | None = None, page: int = Query(1, ge=1),
            page_size: int = Query(25, ge=1, le=100)):
    require(user, "analyst", "lead")
    filters = []
    for key, value in [("status", status), ("priority", priority), ("assignee", assignee)]:
        if value is not None:
            filters.append(Record.data[key].as_string() == value)
    order = case((Record.data["priority"].as_string() == "high", 0),
                 (Record.data["priority"].as_string() == "exception", 1), else_=2)
    with request.app.state.factory() as session:
        total = session.scalar(select(func.count()).select_from(Record).where(*filters))
        rows = session.scalars(select(Record).where(*filters).order_by(order, Record.created_at,
                Record.id).offset((page - 1) * page_size).limit(page_size))
        return {"items": [view(session, r) for r in rows], "total": total,
                "page": page, "page_size": page_size}


@router.get("/{case_id}")
def detail(case_id: str, request: Request, user=Depends(principal)):
    require(user, "analyst", "lead")
    with request.app.state.factory() as session:
        row = session.get(Record, case_id)
        if not row:
            raise HTTPException(404, "Case not found")
        return view(session, row, include_audit=True)


@router.post("/{case_id}/actions")
def action(case_id: str, body: Action, request: Request, user=Depends(principal)):
    return act(request.app.state.factory, case_id, body, user)
