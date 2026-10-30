import hashlib
import json
from uuid import uuid4

from fastapi import HTTPException
from sqlalchemy import func, select, text

from app.core.config import settings
from app.core.db import Outbox, Record, emit, now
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
        backlog = session.scalar(select(func.count()).select_from(Outbox)
                                 .where(Outbox.published_at.is_(None)))
        if backlog >= settings().max_backlog:
            raise HTTPException(503, "Ingestion outbox backlog limit reached",
                                headers={"Retry-After": "5"})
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
