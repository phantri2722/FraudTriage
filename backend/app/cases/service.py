from typing import Any, Literal

from fastapi import HTTPException
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select, update
from sqlalchemy.orm import Session, sessionmaker

from app.auth.dependencies import Principal, require
from app.cases.models import Audit, Case
from app.core.db import Outbox, emit, now
from app.core.events import Event, derived
from app.monitoring.models import LabelReview
from app.monitoring.service import (
    LabelInput,
    current_feedback,
    digest,
    project,
    propose_label,
    record,
)


class Action(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    action: Literal["claim", "note", "request_info", "escalate", "close"]
    expected_version: int = Field(ge=1)
    reason: str = Field(min_length=5, max_length=4000)
    outcome: Literal["confirmed_fraud", "legitimate", "inconclusive"] | None = None
    evidence_source: Literal["customer_verification", "investigation", "chargeback", "other"] = "investigation"
    evidence_reference: str | None = Field(default=None, min_length=5, max_length=1000)


def requeue_brief(session: Session, row: Case, actor: str = "system") -> None:
    if row.data.get("brief_status") != "failed":
        raise HTTPException(409, "Only failed Briefs can be retried")
    original = session.scalar(select(Outbox)
        .where(Outbox.event["event_type"].as_string() == "brief.requested")
        .where(Outbox.event["transaction_id"].as_string() == row.id)
        .order_by(Outbox.created_at.desc()).limit(1))
    if original is None:
        raise HTTPException(409, "Missing original Brief request")
    request = Event.model_validate(original.event)
    emit(session, derived(request, "brief.requested", request.payload))
    row.data = {**row.data, "brief_status": "pending", "brief": None,
                "updated_at": now().isoformat()}
    row.version += 1
    session.add(Audit(case_id=row.id, actor=actor, action="brief_retry",
                      reason="Retry failed Brief", version=row.version))


def event_handler(session: Session, event: Event) -> None:
    project(session, event)
    row = session.get(Case, event.transaction_id, with_for_update=True)
    if event.event_type.startswith("brief."):
        if row is None:
            raise ValueError("Brief refers to a missing case")
        data = dict(row.data)
        data["brief_status"] = "completed" if event.event_type == "brief.completed" else "failed"
        data["brief"] = event.payload
        row.data = data
        row.version += 1
        session.add(Audit(case_id=row.id, actor="copilot", action=data["brief_status"],
                          reason="Brief status event", version=row.version))
        return
    result = event.payload
    if result.get("risk") == "low" or row:
        return
    data = {"id": event.transaction_id, "status": "open", "assignee": None,
            "priority": result.get("risk") or "exception", "result": result,
            "brief_status": "pending", "brief": None, "opened_at": now().isoformat(),
            "updated_at": now().isoformat(), "outcome": None}
    session.add(Case(id=event.transaction_id, data=data))
    session.add(Audit(case_id=event.transaction_id, actor="system", action="created",
                      reason="Review required by scoring", version=1))
    # Only known transaction-time inputs reach OpenAI. No identifiers, location or labels.
    tx = result.get("transaction", {})
    evidence = {"transaction": {k: tx[k] for k in
                ["amt", "category", "trans_date_trans_time"] if k in tx},
                "score": result.get("score"), "risk": result.get("risk"),
                "processing": result["processing"], "features": result.get("features"),
                "model_version": result.get("model_version"),
                "feature_version": result.get("feature_version"),
                "routing_version": result.get("routing_version")}
    emit(session, derived(event, "brief.requested", {"evidence": evidence}))


def view(session: Session, row: Case, include_audit: bool = False) -> dict[str, Any]:
    result = {**row.data, "version": row.version}
    if include_audit:
        result["feedback"] = [record(r) for r in current_feedback(session, row.id)]
        latest_label = session.scalar(select(LabelReview).where(
            LabelReview.transaction_id == row.id).order_by(
                LabelReview.created_at.desc(), LabelReview.id.desc()).limit(1))
        result["latest_label"] = record(latest_label) if latest_label else None
        result["audit"] = [
            {"actor": a.actor, "action": a.action, "reason": a.reason,
             "version": a.version, "detail": a.detail, "at": a.created_at.isoformat()}
            for a in session.scalars(select(Audit).where(Audit.case_id == row.id)
                                     .order_by(Audit.id))
        ]
    return result


def act(
    factory: sessionmaker[Session], case_id: str, action: Action, user: Principal,
) -> dict[str, Any]:
    require(user, "analyst", "lead")
    with factory.begin() as session:
        row = session.get(Case, case_id, with_for_update=True)
        if not row:
            raise HTTPException(404, "Case not found")
        if row.version != action.expected_version:
            raise HTTPException(409, "Case changed; reload and retry with current version")
        data = dict(row.data)
        if data["status"] == "closed":
            raise HTTPException(409, "Case is closed")
        if action.action != "claim" and user.role != "lead" and data["assignee"] != user.name:
            raise HTTPException(403, "Claim the case first")
        if action.action == "claim":
            if data["assignee"] and data["assignee"] != user.name and user.role != "lead":
                raise HTTPException(409, "Case already assigned")
            data.update(assignee=user.name, status="investigating" if data["status"] != "escalated"
                        else "escalated")
        elif action.action == "request_info":
            data["status"] = "awaiting_info"
        elif action.action == "escalate":
            data["status"] = "escalated"
        elif action.action == "close":
            if data["status"] == "escalated":
                require(user, "lead")
            if action.outcome is None:
                raise HTTPException(422, "Closing a case requires an analyst outcome")
            data.update(status="closed", outcome=action.outcome)
            propose_label(session, case_id, LabelInput(
                request_id=f"close-{digest([case_id, action.expected_version])}", outcome=action.outcome,
                evidence_source=action.evidence_source,
                evidence_reference=action.evidence_reference or "Legacy close: evidence not supplied",
                reason=action.reason,
            ), user, automatic=True)
        data["updated_at"] = now().isoformat()
        result = session.execute(update(Case).where(
            Case.id == case_id, Case.version == action.expected_version,
        ).values(data=data, version=action.expected_version + 1))
        if result.rowcount != 1:
            raise HTTPException(409, "Concurrent case update")
        session.add(Audit(case_id=case_id, actor=user.name, action=action.action,
                          reason=action.reason, version=action.expected_version + 1,
                          detail={"outcome": action.outcome, "status": data["status"]}))
        # Decisions are audit data, never automatically training labels.
        return {**data, "version": action.expected_version + 1}
