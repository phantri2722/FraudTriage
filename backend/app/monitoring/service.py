"""Durable projections and human feedback. Never changes scoring or trains models."""

import hashlib
import json
import math
import secrets
from collections import Counter
from datetime import UTC, datetime, timedelta
from typing import Any, Literal

from fastapi import HTTPException
from pydantic import BaseModel, ConfigDict, Field, model_validator
from sqlalchemy import select, text
from sqlalchemy.orm import Session

from app.auth.dependencies import Principal, require
from app.cases.models import Audit, Case
from app.core.config import settings
from app.core.db import now
from app.core.events import Event
from app.monitoring.models import (
    Assignment,
    BriefSnapshot,
    EvaluationRun,
    Feedback,
    LabelReview,
    Prediction,
)

Outcome = Literal["confirmed_fraud", "legitimate", "inconclusive"]
REASONS = {"wrong_topic", "not_applicable", "outdated", "duplicate", "missing_guidance",
           "wrong_facts", "unsupported_claim", "missing_steps", "unclear"}
REPORT_VERSION = "production-feedback-v1"


def digest(value: Any) -> str:
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=False,
                                     default=str).encode()).hexdigest()


def lock(session: Session, key: str) -> None:
    if session.get_bind().dialect.name == "postgresql":
        session.execute(text("SELECT pg_advisory_xact_lock(hashtextextended(:key, 0))"),
                        {"key": f"monitoring:{key}"})


def record(row) -> dict:
    return {**row.data, "id": row.id, "version": row.version,
            "created_at": row.created_at.isoformat()}


def project(session: Session, event: Event) -> None:
    """Called inside the existing Cases Inbox transaction; no cross-schema reads."""
    payload = event.payload
    if event.event_type.startswith("scoring."):
        if session.get(Prediction, event.transaction_id):
            return
        session.add(Prediction(id=event.transaction_id, data={
            "result": payload, "event_id": event.event_id,
            "correlation_id": event.correlation_id, "observed_at": event.occurred_at.isoformat(),
        }))
        rate = settings().monitoring_low_sample_rate
        if (payload.get("processing") == "scored" and payload.get("risk") == "low"
                and secrets.randbelow(10**9) < int(rate * 10**9)):
            session.add(Assignment(id=event.transaction_id, data={
                "transaction_id": event.transaction_id, "result": payload,
                "status": "pending", "assignee": None, "reason": "random_low_audit",
                "sampling_policy": "bernoulli-low-v1", "probability": int(rate * 10**9) / 10**9,
            }))
    elif event.event_type.startswith("brief."):
        job_id = payload.get("job_id") or event.causation_id or event.event_id
        if not session.get(BriefSnapshot, job_id):
            session.add(BriefSnapshot(id=job_id, transaction_id=event.transaction_id, data={
                "transaction_id": event.transaction_id, "status": event.event_type.split(".")[1],
                "brief": payload, "snapshot_hash": digest(payload),
            }))


class Input(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class Judgment(Input):
    chunk_id: str = Field(min_length=1, max_length=256)
    grade: int = Field(strict=True, ge=0, le=2)


class FeedbackInput(Input):
    request_id: str = Field(min_length=8, max_length=128)
    brief_job_id: str = Field(min_length=1, max_length=128)
    target: Literal["brief", "retrieval"]
    helpful: bool | None = None
    judgments: list[Judgment] = Field(default_factory=list, max_length=30)
    missing_guidance: Literal["yes", "no", "unknown"] = "unknown"
    reasons: list[str] = Field(default_factory=list, max_length=9)
    comment: str = Field(default="", max_length=4000)
    supersedes: str | None = Field(default=None, max_length=128)

    @model_validator(mode="after")
    def check(self):
        if set(self.reasons) - REASONS:
            raise ValueError("Unknown feedback reason")
        if self.target == "brief" and (self.helpful is None or self.judgments):
            raise ValueError("Brief feedback needs helpful and no chunk judgments")
        if self.target == "retrieval" and (self.helpful is not None or not (
                self.judgments or self.missing_guidance == "yes")):
            raise ValueError("Retrieval feedback needs judgments or missing guidance")
        ids = [j.chunk_id for j in self.judgments]
        if len(ids) != len(set(ids)):
            raise ValueError("Duplicate chunk judgments")
        if (self.missing_guidance == "yes" or self.helpful is False) and not (
                self.comment or self.reasons):
            raise ValueError("Please explain negative feedback")
        return self


class LabelInput(Input):
    request_id: str = Field(min_length=8, max_length=128)
    outcome: Outcome
    evidence_source: Literal["customer_verification", "investigation", "chargeback", "other"]
    evidence_reference: str = Field(min_length=5, max_length=1000)
    reason: str = Field(min_length=5, max_length=4000)
    supersedes: str | None = Field(default=None, max_length=128)


class Adjudication(Input):
    expected_version: int = Field(ge=1)
    decision: Literal["approved", "rejected", "disputed"]
    reason: str = Field(min_length=5, max_length=4000)


def access(session: Session, transaction_id: str, user: Principal, *, write=False) -> None:
    require(user, "analyst", "lead")
    case = session.get(Case, transaction_id)
    assignment = session.get(Assignment, transaction_id)
    if not case and not assignment:
        raise HTTPException(404, "Review target not found")
    if write and user.role != "lead":
        owner = case.data.get("assignee") if case else assignment.data.get("assignee")
        if owner != user.name:
            raise HTTPException(403, "Claim the case or assignment first")


def current_feedback(session: Session, transaction_id: str | None = None) -> list[Feedback]:
    query = select(Feedback).order_by(Feedback.created_at, Feedback.id)
    if transaction_id:
        query = query.where(Feedback.transaction_id == transaction_id)
    rows = list(session.scalars(query))
    replaced = {r.data.get("supersedes") for r in rows}
    return [r for r in rows if r.id not in replaced]


def submit_feedback(session: Session, transaction_id: str, body: FeedbackInput,
                    user: Principal) -> dict:
    lock(session, f"feedback-request:{user.name}:{body.request_id}")
    lock(session, transaction_id)
    access(session, transaction_id, user, write=True)
    identity = digest([user.name, body.request_id])
    payload = body.model_dump()
    fingerprint = digest([transaction_id, payload])
    existing = session.get(Feedback, identity)
    if existing:
        if existing.data["request_hash"] != fingerprint:
            raise HTTPException(409, "Request ID reused with different feedback")
        return record(existing)
    snapshot = session.get(BriefSnapshot, body.brief_job_id)
    if not snapshot or snapshot.transaction_id != transaction_id:
        raise HTTPException(422, "Brief job does not belong to this case")
    if snapshot.data["status"] != "completed":
        raise HTTPException(422, "Only completed briefs can be rated")
    brief = snapshot.data["brief"]
    cited_ids = {str(chunk_id) for step in brief.get("checklist", [])
                 for chunk_id in step.get("chunk_ids", [])}
    citations = {str(d["chunk_id"]): d for d in brief.get("citations", [])
                 if str(d["chunk_id"]) in cited_ids}
    if any(j.chunk_id not in citations for j in body.judgments):
        raise HTTPException(422, "Chunk was not cited in this checklist")
    previous = [r for r in current_feedback(session, transaction_id)
                if r.data["actor"] == user.name and r.data["target"] == body.target
                and r.data["brief_job_id"] == body.brief_job_id]
    if (previous and body.supersedes != previous[-1].id) or (not previous and body.supersedes):
        raise HTTPException(409, "Feedback changed; reload before submitting a revision")
    row = Feedback(id=identity, transaction_id=transaction_id, data={
        **payload, "actor": user.name, "transaction_id": transaction_id,
        "index_id": brief.get("index_id"), "snapshot_hash": snapshot.data["snapshot_hash"],
        "request_hash": fingerprint,
        "chunk_hashes": {j.chunk_id: digest(citations[j.chunk_id]) for j in body.judgments},
    })
    session.add(row)
    session.add(Audit(case_id=transaction_id, actor=user.name, action="feedback",
                      reason=body.comment or ", ".join(body.reasons) or "Feedback submitted",
                      version=1, detail={"feedback_id": identity, "brief_job_id": body.brief_job_id}))
    session.flush()
    return record(row)


def propose_label(session: Session, transaction_id: str, body: LabelInput,
                  user: Principal, *, automatic=False) -> dict:
    lock(session, f"label-request:{user.name}:{body.request_id}")
    lock(session, transaction_id)
    if not automatic:
        access(session, transaction_id, user, write=True)
    identity = digest(["label", user.name, body.request_id])
    fingerprint = digest([transaction_id, body.model_dump()])
    existing = session.get(LabelReview, identity)
    if existing:
        if existing.data["request_hash"] != fingerprint:
            raise HTTPException(409, "Request ID reused with different label")
        return record(existing)
    previous = session.scalar(select(LabelReview).where(
        LabelReview.transaction_id == transaction_id).order_by(
            LabelReview.created_at.desc(), LabelReview.id.desc()).limit(1))
    if not automatic and (body.supersedes != (previous.id if previous else None)):
        raise HTTPException(409, "A newer label exists; reload before correcting it")
    if previous and previous.data["status"] in {"pending", "disputed"}:
        previous.data = {**previous.data, "status": "superseded"}
        previous.version += 1
    row = LabelReview(id=identity, transaction_id=transaction_id, data={
        **body.model_dump(), "supersedes": previous.id if previous else None,
        "actor": user.name, "transaction_id": transaction_id, "status": "pending",
        "request_hash": fingerprint, "adjudications": [], "automatic": automatic,
    })
    session.add(row)
    assignment = session.get(Assignment, transaction_id)
    if assignment:
        assignment.data = {**assignment.data, "status": "submitted"}
        assignment.version += 1
    session.add(Audit(case_id=transaction_id, actor=user.name, action="label_proposed",
                      reason=body.reason, version=1, detail={"label_id": identity}))
    session.flush()
    return record(row)


def adjudicate(session: Session, label_id: str, body: Adjudication, user: Principal) -> dict:
    require(user, "lead")
    row = session.get(LabelReview, label_id)
    if not row:
        raise HTTPException(404, "Label not found")
    lock(session, row.transaction_id)
    session.refresh(row, with_for_update=True)
    if row.data["actor"] == user.name:
        raise HTTPException(403, "A different reviewer must verify this label")
    if body.decision == "approved" and row.data["evidence_reference"].startswith("Legacy close:"):
        raise HTTPException(422, "Add an evidence reference in a new label proposal first")
    if row.version != body.expected_version or row.data["status"] not in {"pending", "disputed"}:
        raise HTTPException(409, "Label already reviewed or changed")
    # An older proposal cannot override a more recent decision by arriving late.
    newer = session.scalar(select(LabelReview).where(
        LabelReview.transaction_id == row.transaction_id,
        LabelReview.created_at > row.created_at).limit(1))
    if newer:
        raise HTTPException(409, "Review the latest label proposal instead")
    decision = {"actor": user.name, "decision": body.decision, "reason": body.reason,
                "at": now().isoformat()}
    row.data = {**row.data, "status": body.decision,
                "adjudications": [*row.data["adjudications"], decision]}
    row.version += 1
    assignment = session.get(Assignment, row.transaction_id)
    if assignment:
        assignment.data = {**assignment.data, "status": (
            "completed" if body.decision == "approved" else "pending")}
        assignment.version += 1
    session.add(Audit(case_id=row.transaction_id, actor=user.name, action="label_reviewed",
                      reason=body.reason, version=row.version, detail={
                          "label_id": row.id, "decision": body.decision}))
    session.flush()
    return record(row)


def proportion(numerator: int, denominator: int) -> dict:
    """Wilson interval, with unknown represented by null rather than zero."""
    if not denominator:
        return {"numerator": numerator, "denominator": 0, "value": None, "ci95": None}
    p, z = numerator / denominator, 1.96
    center = (p + z*z / (2*denominator)) / (1 + z*z / denominator)
    half = z * math.sqrt(p*(1-p)/denominator + z*z/(4*denominator**2)) / (
        1 + z*z/denominator)
    return {"numerator": numerator, "denominator": denominator, "value": p,
            "ci95": [max(0, center-half), min(1, center+half)]}


def p95(values: list[float]) -> float | None:
    return sorted(values)[max(0, math.ceil(len(values)*.95)-1)] if values else None


def usage_summary(snapshots: list[BriefSnapshot]) -> dict:
    config = settings()
    input_tokens = output_tokens = known_calls = priced_calls = 0
    cost = 0.0
    for snapshot in snapshots:
        brief = snapshot.data["brief"]
        calls = list(brief.get("generation_attempt_usage", [brief["usage"]] if "usage" in brief else []))
        reranker = brief.get("retrieval_plan", {}).get("reranker", {})
        if reranker.get("usage"):
            calls.append(reranker["usage"])
        for usage in calls:
            incoming = usage.get("input_tokens", 0)
            outgoing = usage.get("output_tokens", 0) + usage.get("thought_tokens", 0)
            input_tokens += incoming
            output_tokens += outgoing
            known_calls += 1
            price = config.monitoring_token_prices.get(brief.get("model"))
            if price:
                cost += (incoming*price[0]+outgoing*price[1])/1e6
                priced_calls += 1
    return {"captured_calls": known_calls, "input_tokens": input_tokens,
            "output_and_thought_tokens": output_tokens, "priced_calls": priced_calls,
            "estimated_usd": cost if priced_calls else None,
            "price_version": config.monitoring_price_version,
            "scope": "Captured generation/rerank calls only; excludes embeddings, judge, "
                     "provider failures without usage, cache discounts and lost retry attempts"}


def build_report(session: Session, days: int = 7, model_version: str | None = None,
                 *, at: datetime | None = None) -> dict:
    at = at or now()
    start = at - timedelta(days=days)
    predictions = list(session.scalars(select(Prediction).where(
        Prediction.created_at >= start, Prediction.created_at <= at)))
    if model_version:
        predictions = [p for p in predictions if p.data["result"].get("model_version") == model_version]
    ids = {p.id for p in predictions}
    # Use a subquery instead of a large IN list (SQLite bind limits and production scale).
    prediction_ids = select(Prediction.id).where(
        Prediction.created_at >= start, Prediction.created_at <= at)
    if model_version:
        prediction_ids = prediction_ids.where(
            Prediction.data["result"]["model_version"].as_string() == model_version)
    labels = list(session.scalars(select(LabelReview).where(
        LabelReview.transaction_id.in_(prediction_ids), LabelReview.created_at <= at)
        .order_by(LabelReview.created_at, LabelReview.id)))
    approved = {}
    for label in labels:
        decisions = [d for d in label.data.get("adjudications", [])
                     if datetime.fromisoformat(d["at"]) <= at]
        if decisions and decisions[-1]["decision"] == "approved":
            approved[label.transaction_id] = label
    confusion = Counter({"tp": 0, "fp": 0, "tn": 0, "fn": 0})
    scoring_latencies, risks, models, routings = [], Counter(), Counter(), Counter()
    low_total = low_verified = unscored = 0
    cohort_members = {}
    for row in predictions:
        result = row.data["result"]
        models[result.get("model_version") or "unknown"] += 1
        routings[result.get("routing_version") or "unknown"] += 1
        label = approved.get(row.id)
        key = (result.get("model_version") or "unknown", result.get("routing_version") or "unknown")
        cohort = cohort_members.setdefault(key, {"predictions": 0, "verified": 0,
                                                "tp": 0, "fp": 0, "tn": 0, "fn": 0})
        cohort["predictions"] += 1
        if result.get("processing") != "scored":
            unscored += 1
            continue
        risk = result.get("risk")
        risks[risk] += 1
        if isinstance(result.get("scoring_latency_ms"), (int, float)):
            scoring_latencies.append(result["scoring_latency_ms"])
        low_total += risk == "low"
        if not label or label.data["outcome"] == "inconclusive":
            continue
        fraud = label.data["outcome"] == "confirmed_fraud"
        cell = ("tp" if fraud else "fp") if risk in {"medium", "high"} else (
            "fn" if fraud else "tn")
        confusion[cell] += 1
        cohort[cell] += 1
        cohort["verified"] += 1
        low_verified += risk == "low"
    snapshots = list(session.scalars(select(BriefSnapshot).where(
        BriefSnapshot.transaction_id.in_(prediction_ids), BriefSnapshot.created_at <= at)))
    snapshot_ids = {b.id for b in snapshots}
    # Current revisions as of this run, rather than today's revisions for a historical run.
    feedback_rows = list(session.scalars(select(Feedback).where(
        Feedback.transaction_id.in_(prediction_ids), Feedback.created_at <= at)))
    replaced = {f.data.get("supersedes") for f in feedback_rows}
    feedback = [r for r in feedback_rows if r.id not in replaced
                and r.data["brief_job_id"] in snapshot_ids]
    brief_feedback = [f for f in feedback if f.data["target"] == "brief"]
    judgments = [j for f in feedback for j in f.data["judgments"]]
    reasons = Counter(reason for f in feedback for reason in set(f.data["reasons"]))
    reasons_by_target = {target: dict(Counter(reason for f in feedback
        if f.data["target"] == target for reason in set(f.data["reasons"])))
        for target in ("brief", "retrieval")}
    assignments = list(session.scalars(select(Assignment).where(Assignment.id.in_(prediction_ids))))
    completed_briefs = [b for b in snapshots if b.data["status"] == "completed"]
    brief_latencies = [b.data["brief"]["brief_latency_ms"] for b in completed_briefs
                       if isinstance(b.data["brief"].get("brief_latency_ms"), (int, float))]
    verified = sum(confusion.values())
    summary = {
        "report_version": REPORT_VERSION, "generated_at": at.isoformat(),
        "window_start": start.isoformat(), "days": days, "model_version": model_version,
        "cohort_basis": "scoring event first observed by Cases; labels known at report time",
        "predictions": len(predictions), "models": dict(models), "routings": dict(routings),
        "cohorts": [{"model_version": key[0], "routing_version": key[1], **value}
                    for key, value in sorted(cohort_members.items())],
        "risks": dict(risks), "unscored": unscored, "verified_scored": verified,
        "label_coverage": proportion(verified, len(predictions)-unscored),
        "labels_pending": sum(label.data["status"] in {"pending", "disputed"} for label in labels),
        "confusion": dict(confusion),
        "review_precision": proportion(confusion["tp"], confusion["tp"]+confusion["fp"]),
        "false_alert_share": proportion(confusion["fp"], confusion["tp"]+confusion["fp"]),
        "low_fraud_sample": proportion(confusion["fn"], low_verified),
        "low_total": low_total, "low_verified": low_verified,
        "low_assignments": len(assignments),
        "assignments_pending": sum(a.data["status"] != "completed" for a in assignments),
        "recall": None,
        "recall_note": "Chưa ước lượng recall toàn hệ thống: mẫu và nhãn chưa bảo đảm đại diện.",
        "briefs_completed": len(completed_briefs), "briefs_failed": len(snapshots)-len(completed_briefs),
        "brief_feedback_count": len(brief_feedback),
        "briefs_rated": len({f.data["brief_job_id"] for f in brief_feedback}),
        "helpful": proportion(sum(f.data["helpful"] is True for f in brief_feedback),
                              len(brief_feedback)),
        "chunks_rated": len(judgments),
        "relevant_sources": proportion(sum(j["grade"] >= 1 for j in judgments), len(judgments)),
        "direct_sources": proportion(sum(j["grade"] == 2 for j in judgments), len(judgments)),
        "source_rating_note": "Tỷ lệ trên các lượt chấm; chưa phải Precision@6 nếu thiếu nhãn.",
        "missing_guidance_reports": sum(f.data["target"] == "retrieval"
                                        and f.data["missing_guidance"] == "yes" for f in feedback),
        "reasons": dict(reasons), "reasons_by_target": reasons_by_target,
        "scoring_p95_ms": p95(scoring_latencies), "brief_p95_ms": p95(brief_latencies),
        "rerank_fallbacks": sum(b.data["brief"].get("retrieval_plan", {}).get(
            "reranker", {}).get("status") == "fallback" for b in completed_briefs),
        "usage": usage_summary(snapshots),
        "sample_hash": digest({"predictions": sorted(ids),
                               "feedback": sorted(f.id for f in feedback),
                               "labels": [(label.id, label.version, label.data) for label in labels],
                               "briefs": sorted(b.data["snapshot_hash"] for b in snapshots)}),
        "status": "provisional", "sampling_policy": "bernoulli-low-v1",
    }
    return summary


def refresh_reports(factory, *, at: datetime | None = None) -> None:
    at = at or now()
    with factory.begin() as session:
        lock(session, "quality-reports")
        for days in (7, 30, 90):
            data = build_report(session, days, at=at)
            key = f"latest-{days}"
            row = session.get(EvaluationRun, key)
            if row:
                row.data = data
                row.version += 1
            else:
                session.add(EvaluationRun(id=key, data=data))
            # Deterministic interval key; retry of an identical snapshot is idempotent.
            run_id = digest([REPORT_VERSION, days, at.replace(second=0, microsecond=0).isoformat(),
                             data["sample_hash"]])
            if not session.get(EvaluationRun, run_id):
                session.add(EvaluationRun(id=run_id, data=data))


def metrics_text(session: Session) -> str:
    row = session.get(EvaluationRun, "latest-7")
    if not row:
        return "fraud_quality_report_ready 0\n"
    data = row.data
    timestamp = datetime.fromisoformat(data["generated_at"]).replace(tzinfo=UTC).timestamp()
    lines = ["fraud_quality_report_ready 1", f"fraud_quality_report_timestamp_seconds {timestamp}"]
    for key in ("predictions", "unscored", "verified_scored", "labels_pending", "briefs_failed",
                "briefs_completed", "assignments_pending", "brief_feedback_count", "chunks_rated"):
        lines.append(f"fraud_quality_{key} {data[key]}")
    for key in ("scoring_p95_ms", "brief_p95_ms"):
        if data[key] is not None:
            lines.append(f"fraud_quality_{key.removesuffix('_ms')}_seconds {data[key]/1000}")
    return "\n".join(lines) + "\n"
