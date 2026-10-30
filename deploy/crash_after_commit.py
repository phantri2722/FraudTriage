"""Fault-test helper: commit one targeted scoring job, exit before acknowledging delivery."""

import os
import sys
import time

from app.core.broker import connect, consume_once
from app.core.config import settings
from app.core.db import database
from app.core.events import Event
from app.scoring.service import handler
from fraud_ml.predictor import Predictor

config = settings()
_, factory = database(config.database_url)
predictor = Predictor(config.model_path, verify_checksum=True)
connection, channel = connect()
deadline = time.monotonic() + 20
while time.monotonic() < deadline:
    method, properties, body = channel.basic_get("scoring", auto_ack=False)
    if method:
        event = Event.model_validate_json(body)
        if event.transaction_id == sys.argv[1]:
            consume_once(factory, event, handler(predictor))
            os._exit(86)  # Deliberately lose the ACK after a durable business commit.
        channel.basic_nack(method.delivery_tag, requeue=True)
    connection.process_data_events(time_limit=.1)
raise SystemExit("Targeted scoring job did not arrive")
