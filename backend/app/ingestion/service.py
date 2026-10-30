import hashlib
import json
from datetime import timedelta
from uuid import uuid4

from fastapi import HTTPException
from sqlalchemy import func, select, text

from app.core.config import settings
from app.core.db import Record, emit, now
from app.core.events import Event


def accept(factory, transaction):
    payload = transaction.model_dump(mode="json")
    fingerprint = hashlib.sha256(json.dumps(payload, sort_keys=True).encode()).hexdigest()
    with factory.begin() as session:
        if session.bind.dialect.name == "postgresql":
            session.execute(text("SELECT pg_advisory_xact_lock(hashtextextended(:key, 0))"),
                            {"key": transaction.transaction_id})
        existing = session.get(Record, transaction.transaction_id)
        if existing:
            if existing.data["fingerprint"] != fingerprint:
                raise HTTPException(409, "Transaction ID already has a different payload")
            return existing.data
        if session.bind.dialect.name == "postgresql":
            session.execute(text("SELECT pg_advisory_xact_lock(928419)"))
        backlog = session.scalar(select(func.count()).select_from(Record)
                                 .where(Record.data["processing"].as_string() == "accepted"))
        if backlog >= settings().max_backlog:
            raise HTTPException(503, "Accepted scoring backlog limit reached",
                                headers={"Retry-After": "5"})
        recent = session.scalar(select(func.count()).select_from(Record)
                                .where(Record.created_at >= now() - timedelta(seconds=1)))
        if recent >= settings().max_ingest_per_second:
            raise HTTPException(429, "Ingestion rate limit reached", headers={"Retry-After": "1"})
        data = {"id": transaction.transaction_id, "processing": "accepted", "score": None,
                "risk": None, "fingerprint": fingerprint, "transaction": payload,
                "accepted_at": now().isoformat(),
                "status_url": f"/transactions/{transaction.transaction_id}"}
        session.add(Record(id=transaction.transaction_id, data=data))
        emit(session, Event(event_type="transaction.accepted",
                            transaction_id=transaction.transaction_id,
                            correlation_id=str(uuid4()), payload={"transaction": payload,
                            "accepted_at": data["accepted_at"]}))
    return data


def project_result(session, event):
    row = session.get(Record, event.transaction_id, with_for_update=True)
    if row is None:
        raise ValueError("Scoring result refers to an unknown ingestion record")
    if row.data["processing"] in {"scored", "unscored", "invalid"}:
        return
    allowed = {k: v for k, v in event.payload.items()
               if k not in {"transaction", "fingerprint", "accepted_at", "status_url"}}
    if allowed.get("processing") not in {"scored", "unscored", "invalid"}:
        raise ValueError("Result projection requires a terminal scoring state")
    row.data = {**row.data, **allowed}
    row.version += 1
