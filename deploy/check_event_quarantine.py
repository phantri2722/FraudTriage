"""Inject an unsupported envelope version and verify quarantine creates no scoring result."""

import json
import time
from uuid import uuid4

from app.core.broker import connect, publish
from app.core.config import settings
from app.core.db import database
from app.scoring.models import ScoringResult

connection, channel = connect()
transaction_id = f"contract-check-{uuid4().hex}"
body = json.dumps({"event_id": str(uuid4()), "event_type": "transaction.accepted",
                   "schema_version": 999, "transaction_id": transaction_id,
                   "correlation_id": "contract-check", "payload": {}}).encode()
try:
    before = channel.queue_declare("scoring.dead", passive=True).method.message_count
    publish(channel, body, "", "scoring")
    deadline = time.monotonic() + 15
    while time.monotonic() < deadline:
        count = channel.queue_declare("scoring.dead", passive=True).method.message_count
        if count > before:
            break
        connection.process_data_events(time_limit=.1)
    else:
        raise AssertionError("Unsupported schema was not quarantined")
    _, factory = database(settings().database_url)
    with factory() as session:
        assert session.get(ScoringResult, transaction_id) is None
    print("Unsupported schema quarantined; no false scoring result was created.")
finally:
    connection.close()
