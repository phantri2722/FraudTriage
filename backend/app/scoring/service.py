from datetime import datetime

from app.core.db import Record, emit, now
from app.core.events import derived


def route(score, thresholds):
    medium, high = thresholds
    if not 0 <= medium <= high <= 1:
        raise ValueError("Invalid versioned routing thresholds")
    return "high" if score >= high else "medium" if score >= medium else "low"


def handler(predictor):
    def score(session, event):
        if session.get(Record, event.transaction_id):
            return
        transaction = event.payload["transaction"]
        score, snapshot = predictor.predict(transaction)
        risk = route(score, predictor.thresholds)
        elapsed = (now() - datetime.fromisoformat(event.payload["accepted_at"])).total_seconds()
        result = {"id": event.transaction_id, "processing": "scored", "score": score,
                  "risk": risk, "features": snapshot, "model_version": predictor.version,
                  "routing_version": predictor.routing_version, "review_required": risk != "low",
                  "scored_at": now().isoformat(), "scoring_latency_ms": elapsed * 1000,
                  "run_id": event.event_id, "transaction": transaction,
                  "correlation_id": event.correlation_id}
        session.add(Record(id=event.transaction_id, data=result))
        emit(session, derived(event, "scoring.completed", result))
    return score


def failed(session, event, exc):
    if session.get(Record, event.transaction_id):
        return
    data = {"id": event.transaction_id, "processing": "unscored", "score": None,
            "risk": None, "review_required": True, "error": type(exc).__name__,
            "transaction": event.payload.get("transaction", {}), "run_id": event.event_id,
            "correlation_id": event.correlation_id}
    session.add(Record(id=event.transaction_id, data=data))
    emit(session, derived(event, "scoring.failed", data))
