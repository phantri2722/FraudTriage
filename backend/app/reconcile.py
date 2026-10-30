"""Repair ingestion read-model lag using the scoring owner's authenticated API."""

import logging
import time
from uuid import NAMESPACE_URL, uuid5

import httpx
from sqlalchemy import select

from app.core.broker import consume_once, heartbeat
from app.core.config import settings
from app.core.db import Record, database
from app.core.events import Event
from app.ingestion.service import project_result


def reconcile(factory, client):
    with factory() as session:
        ids = session.scalars(select(Record.id).where(
            Record.data["processing"].as_string() == "accepted"
        ).order_by(Record.created_at).limit(100)).all()
    repaired = 0
    for transaction_id in ids:
        response = client.get(f"/results/{transaction_id}")
        if response.status_code == 404:
            continue
        response.raise_for_status()
        data = response.json()
        event = Event(event_id=str(uuid5(NAMESPACE_URL, f"{transaction_id}:{data['run_id']}")),
                      event_type="scoring.completed" if data["processing"] == "scored" else "scoring.failed",
                      transaction_id=transaction_id, correlation_id=data["correlation_id"], payload=data)
        consume_once(factory, event, project_result)
        repaired += 1
    return repaired


if __name__ == "__main__":
    config = settings()
    _, factory = database(config.database_url)
    with httpx.Client(base_url=config.scoring_url, timeout=3, headers={
        "Authorization": f"Bearer {config.internal_api_key.get_secret_value()}"
    }) as client:
        while True:
            try:
                reconcile(factory, client)
                heartbeat()
            except Exception:
                logging.exception("Reconciliation unavailable; retrying next cycle")
            time.sleep(10)
