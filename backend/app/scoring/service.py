from collections.abc import Callable, Sequence
from copy import deepcopy
from datetime import datetime
from typing import Literal

from fraud_ml.predictor import Predictor
from sqlalchemy import select, text
from sqlalchemy.orm import Session

from app.core.db import emit, now
from app.core.events import Event, derived
from app.scoring.models import FeatureHistory, ScoringResult
from app.transactions.schemas import TransactionInput


def route(score: float, thresholds: Sequence[float]) -> Literal["low", "medium", "high"]:
    medium, high = thresholds
    if not 0 <= medium <= high <= 1:
        raise ValueError("Invalid versioned routing thresholds")
    return "high" if score >= high else "medium" if score >= medium else "low"


def handler(predictor: Predictor) -> Callable[[Session, Event], None]:
    def score(session: Session, event: Event) -> None:
        if session.get(ScoringResult, event.transaction_id):
            return
        transaction = event.payload["transaction"]
        if getattr(predictor, "supports_history", False):
            # Validate queued input too; older events must not silently invent identity context.
            transaction = TransactionInput.model_validate(transaction).model_dump(mode="json")
            account = transaction["account_token"]
            if session.get_bind().dialect.name == "postgresql":
                # Namespace separately from broker transaction locks; includes first-row creation.
                session.execute(text(
                    "SELECT pg_advisory_xact_lock(hashtextextended(:key, 0))"
                ), {"key": f"scoring.feature_history:{account}"})
            if session.get(ScoringResult, event.transaction_id):
                return
            history_row = session.scalar(
                select(FeatureHistory).where(FeatureHistory.account_token == account)
                .with_for_update().execution_options(populate_existing=True)
            )
            timestamp = datetime.fromisoformat(transaction["trans_date_trans_time"])
            if history_row is not None and timestamp < history_row.last_transaction_time:
                raise ValueError("Account transaction time must not decrease")
            # ML validates (timestamp, transaction_id), using last_id in the JSON state.
            # Equal timestamps are valid when the incoming ID sorts after the previous ID.
            history = deepcopy(history_row.state) if history_row is not None else {}
            score, snapshot = predictor.predict(transaction, history=deepcopy(history))
            # The ML contract owns the JSON format; persist its entire returned state unchanged.
            from fraud_ml.lightgbm_features import update_history

            updated = update_history(history, transaction)
            if history_row is None:
                session.add(FeatureHistory(account_token=account, state=updated, version=1,
                                           last_transaction_time=timestamp))
            else:
                history_row.state = updated
                history_row.version += 1
                history_row.last_transaction_time = timestamp
        else:
            # Explicit compatibility path for old artifacts and stateless predictors.
            score, snapshot = predictor.predict(transaction)
        risk = route(score, predictor.thresholds)
        elapsed = (now() - datetime.fromisoformat(event.payload["accepted_at"])).total_seconds()
        result = {"id": event.transaction_id, "processing": "scored", "score": score,
                  "risk": risk, "features": snapshot, "model_version": predictor.version,
                  "feature_version": getattr(predictor, "feature_version", None),
                  "routing_version": predictor.routing_version, "review_required": risk != "low",
                  "scored_at": now().isoformat(), "scoring_latency_ms": elapsed * 1000,
                  "run_id": event.event_id, "transaction": transaction,
                  "correlation_id": event.correlation_id}
        session.add(ScoringResult(id=event.transaction_id, data=result))
        emit(session, derived(event, "scoring.completed", result))
    return score


def failed(session: Session, event: Event, exc: Exception) -> None:
    if session.get(ScoringResult, event.transaction_id):
        return
    data = {"id": event.transaction_id, "processing": "unscored", "score": None,
            "risk": None, "review_required": True, "error": type(exc).__name__,
            "transaction": event.payload.get("transaction", {}), "run_id": event.event_id,
            "correlation_id": event.correlation_id}
    session.add(ScoringResult(id=event.transaction_id, data=data))
    emit(session, derived(event, "scoring.failed", data))
