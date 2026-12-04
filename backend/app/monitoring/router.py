from datetime import UTC, datetime, timedelta
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from pydantic import Field
from sqlalchemy import func, select

from app.auth.dependencies import Principal, principal, require
from app.core.db import Outbox, now
from app.monitoring.models import Assignment, EvaluationRun, Feedback, LabelReview
from app.monitoring.service import (
    FeedbackInput,
    Input,
    LabelInput,
    access,
    current_feedback,
    lock,
    propose_label,
    record,
    refresh_reports,
    submit_feedback,
)

router = APIRouter(tags=["monitoring"])


@router.post("/cases/{case_id}/feedback")
def feedback(case_id: str, body: FeedbackInput, request: Request,
             user: Principal = Depends(principal)) -> dict:
    with request.app.state.factory.begin() as session:
        return submit_feedback(session, case_id, body, user)


@router.get("/cases/{case_id}/feedback")
def feedback_history(case_id: str, request: Request, user: Principal = Depends(principal),
                     page: int = Query(1, ge=1), page_size: int = Query(30, ge=1, le=100)) -> dict:
    with request.app.state.factory() as session:
        access(session, case_id, user)
        filters = [Feedback.transaction_id == case_id]
        total = session.scalar(select(func.count()).select_from(Feedback).where(*filters))
        rows = session.scalars(select(Feedback).where(*filters).order_by(
            Feedback.created_at.desc(), Feedback.id).offset((page-1)*page_size).limit(page_size))
        return {"items": [record(r) for r in rows], "total": total,
                "current": [record(r) for r in current_feedback(session, case_id)]}


@router.get("/reviews/feedback")
def feedback_list(request: Request, user: Principal = Depends(principal),
                  page: int = Query(1, ge=1), page_size: int = Query(20, ge=1, le=100)) -> dict:
    require(user, "analyst", "lead")
    with request.app.state.factory() as session:
        total = session.scalar(select(func.count()).select_from(Feedback))
        rows = session.scalars(select(Feedback).order_by(Feedback.created_at.desc(), Feedback.id)
                               .offset((page-1)*page_size).limit(page_size))
        return {"items": [record(r) for r in rows], "total": total}


@router.get("/reviews/assignments")
def assignments(request: Request, user: Principal = Depends(principal),
                page: int = Query(1, ge=1), page_size: int = Query(20, ge=1, le=100),
                status: Literal["pending", "submitted", "completed"] | None = None) -> dict:
    require(user, "analyst", "lead")
    filters = [Assignment.data["status"].as_string() == status] if status else []
    with request.app.state.factory() as session:
        total = session.scalar(select(func.count()).select_from(Assignment).where(*filters))
        rows = session.scalars(select(Assignment).where(*filters).order_by(
            Assignment.created_at.desc(), Assignment.id).offset((page-1)*page_size).limit(page_size))
        return {"items": [record(r) for r in rows], "total": total}


class Claim(Input):
    expected_version: int = Field(ge=1)


@router.post("/reviews/assignments/{assignment_id}/claim")
def claim(assignment_id: str, body: Claim, request: Request,
          user: Principal = Depends(principal)) -> dict:
    require(user, "analyst", "lead")
    with request.app.state.factory.begin() as session:
        lock(session, assignment_id)
        row = session.get(Assignment, assignment_id, with_for_update=True)
        if not row:
            raise HTTPException(404, "Assignment not found")
        if row.version != body.expected_version or row.data["status"] == "completed":
            raise HTTPException(409, "Assignment changed or completed")
        if row.data["assignee"] not in {None, user.name} and user.role != "lead":
            raise HTTPException(403, "Assignment belongs to another reviewer")
        row.data = {**row.data, "assignee": user.name}
        row.version += 1
        session.flush()
        return record(row)


@router.post("/reviews/assignments/{assignment_id}/labels")
def label(assignment_id: str, body: LabelInput, request: Request,
          user: Principal = Depends(principal)) -> dict:
    # Also accepts an existing case ID for revisions after closing a case.
    with request.app.state.factory.begin() as session:
        return propose_label(session, assignment_id, body, user)


@router.get("/reviews/labels")
def labels(request: Request, user: Principal = Depends(principal),
           status: Literal["pending", "approved", "rejected", "disputed", "superseded"] | None = None,
           transaction_id: str | None = Query(None, max_length=128),
           page: int = Query(1, ge=1), page_size: int = Query(20, ge=1, le=100)) -> dict:
    require(user, "analyst", "lead")
    filters = []
    if status:
        filters.append(LabelReview.data["status"].as_string() == status)
    if transaction_id:
        filters.append(LabelReview.transaction_id == transaction_id)
    with request.app.state.factory() as session:
        total = session.scalar(select(func.count()).select_from(LabelReview).where(*filters))
        rows = session.scalars(select(LabelReview).where(*filters).order_by(
            LabelReview.created_at.desc(), LabelReview.id.desc()).offset((page-1)*page_size)
            .limit(page_size))
        return {"items": [record(r) for r in rows], "total": total}


@router.post("/monitoring/refresh")
def refresh(request: Request, user: Principal = Depends(principal)) -> dict:
    require(user, "lead")
    refresh_reports(request.app.state.factory)
    return {"status": "completed"}


@router.get("/monitoring/quality")
def quality(request: Request, user: Principal = Depends(principal),
            days: int = Query(7, ge=1, le=90)) -> dict:
    require(user, "analyst", "lead")
    if days not in {7, 30, 90}:
        raise HTTPException(422, "Supported windows: 7, 30 or 90 days")
    with request.app.state.factory() as session:
        row = session.get(EvaluationRun, f"latest-{days}")
        pending, oldest = session.execute(
            select(func.count(), func.min(Outbox.created_at)).where(Outbox.published_at.is_(None))
        ).one()
        checked_at = now()
        interval = request.app.state.config.monitoring_interval_seconds
        alerts = []
        # One message past the 60-second threshold for five minutes is sufficient.
        if oldest and checked_at - oldest.replace(tzinfo=oldest.tzinfo or UTC) > timedelta(minutes=6):
            alerts.append("cases_outbox_stalled")
        weekly = row if days == 7 else session.get(EvaluationRun, "latest-7")
        if weekly and (since := weekly.data.get("scoring_high_since")):
            generated_at = datetime.fromisoformat(weekly.data["generated_at"])
            if (checked_at - generated_at <= timedelta(seconds=2 * interval)
                    and generated_at - datetime.fromisoformat(since) >= timedelta(minutes=10)):
                alerts.append("scoring_latency_high")
        judge = session.scalar(select(EvaluationRun).where(
            EvaluationRun.data["kind"].as_string() == "production-rag-judge"
        ).order_by(EvaluationRun.data["generated_at"].as_string().desc()).limit(1))
        return {"report": row.data if row else None, "outbox_pending": pending, "alerts": alerts,
                "judge": {key: judge.data.get(key) for key in (
                    "summary", "generated_at", "identity", "judge_error_count", "capture_error_count")}
                    if judge else None,
                "server_time": checked_at.isoformat(),
                "refresh_interval_seconds": interval}
