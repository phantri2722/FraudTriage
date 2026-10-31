"""Durable routing, confirms, manual ACK and bounded delayed retries."""

import json
import logging
import os
import time
from collections.abc import Callable
from functools import partial
from pathlib import Path
from typing import Any, Protocol

import pika
from pika.adapters.blocking_connection import BlockingChannel
from pika.spec import Basic
from pydantic import ValidationError
from sqlalchemy import select, text
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import settings
from app.core.db import Inbox, Outbox, now
from app.core.events import Event

EventHandler = Callable[[Session, Event], None]


class FailureHandler(Protocol):
    def __call__(self, session: Session, event: Event, exc: Exception) -> None: ...


log = logging.getLogger(__name__)
ROUTES = {
    "ingestion": ["scoring.completed", "scoring.failed"],
    "cases": ["scoring.completed", "scoring.failed", "brief.completed", "brief.failed"],
    "scoring": ["transaction.accepted"],
    "copilot": ["brief.requested"],
}
DELAYS = [1000, 5000, 15000]


def heartbeat() -> None:
    Path(f"/tmp/fraud-heartbeat-{os.getenv('WORKER_ROLE', 'worker')}").touch()


def connect() -> tuple[pika.BlockingConnection, BlockingChannel]:
    params = pika.URLParameters(settings().rabbitmq_url.get_secret_value())
    params.heartbeat = 60
    params.blocked_connection_timeout = 30
    connection = pika.BlockingConnection(params)
    channel = connection.channel()
    channel.exchange_declare("fraud", "topic", durable=True)
    for queue, routes in ROUTES.items():
        channel.queue_declare(queue, durable=True, arguments={"x-queue-type": "quorum"})
        channel.queue_declare(f"{queue}.dead", durable=True,
                              arguments={"x-queue-type": "quorum"})
        for delay in DELAYS:
            channel.queue_declare(
                f"{queue}.retry.{delay}", durable=True,
                arguments={"x-queue-type": "quorum", "x-message-ttl": delay,
                           "x-dead-letter-exchange": "", "x-dead-letter-routing-key": queue,
                           "x-dead-letter-strategy": "at-least-once", "x-overflow": "reject-publish"},
            )
        for route in routes:
            channel.queue_bind(queue, "fraud", route)
    channel.confirm_delivery()
    return connection, channel


def publish(
    channel: BlockingChannel, body: bytes, exchange: str, key: str,
    headers: dict[str, Any] | None = None,
) -> None:
    channel.basic_publish(
        exchange, key, body, mandatory=True,
        properties=pika.BasicProperties(
            delivery_mode=2, content_type="application/json", headers=headers or {},
        ),
    )


def publish_once(factory: sessionmaker[Session], channel: BlockingChannel) -> bool:
    with factory.begin() as session:
        row = session.scalar(select(Outbox).where(Outbox.published_at.is_(None))
                             .order_by(Outbox.created_at).with_for_update(skip_locked=True).limit(1))
        if row is None:
            return False
        publish(channel, json.dumps(row.event).encode(), "fraud", row.event["event_type"])
        row.published_at = now()  # Only after broker confirms. Crash here may duplicate delivery.
    return True


def consume_once(factory: sessionmaker[Session], event: Event, handler: EventHandler) -> None:
    with factory.begin() as session:
        if session.bind.dialect.name == "postgresql":
            # Serialize by transaction across event types and replicas; also prevents missing-row races.
            session.execute(text("SELECT pg_advisory_xact_lock(hashtextextended(:key, 0))"),
                            {"key": event.transaction_id})
        if session.get(Inbox, event.event_id):
            return
        handler(session, event)
        session.add(Inbox(id=event.event_id))


def run_publisher(factory: sessionmaker[Session]) -> None:
    while True:
        connection = None
        try:
            connection, channel = connect()
            while True:
                heartbeat()
                if not publish_once(factory, channel):
                    connection.process_data_events(time_limit=0.05)
        except Exception:
            log.exception("Publisher reconnecting; unpublished rows remain durable")
            time.sleep(2)
        finally:
            if connection and connection.is_open:
                connection.close()


def run_consumer(
    factory: sessionmaker[Session], queue: str, handler: EventHandler,
    failure_handler: FailureHandler | None = None,
) -> None:
    while True:
        connection = None
        try:
            connection, channel = connect()
            channel.basic_qos(prefetch_count=1)
            heartbeat()

            def pulse() -> None:
                heartbeat()
                connection.call_later(5, pulse)

            connection.call_later(5, pulse)

            def callback(
                ch: BlockingChannel, method: Basic.Deliver, properties: pika.BasicProperties,
                body: bytes,
            ) -> None:
                attempts = int((properties.headers or {}).get("attempts", 0))
                event = None
                supported = False
                try:
                    event = Event.model_validate_json(body)
                    if event.event_type not in ROUTES[queue]:
                        raise ValueError("Unexpected event type for consumer")
                    supported = True
                    consume_once(factory, event, handler)
                except Exception as exc:
                    permanent = isinstance(exc, (ValidationError, ValueError))
                    exhausted = attempts + 1 >= settings().max_attempts
                    if permanent or exhausted:
                        if supported and failure_handler:
                            consume_once(factory, event, partial(failure_handler, exc=exc))
                        target = f"{queue}.dead"
                    else:
                        target = f"{queue}.retry.{DELAYS[min(attempts, len(DELAYS) - 1)]}"
                    # Failure to confirm this copy leaves the original unacked for redelivery.
                    publish(ch, body, "", target, {"attempts": attempts + 1,
                                                  "error_type": type(exc).__name__})
                    log.warning("Delivery moved to %s; error=%s", target, type(exc).__name__)
                ch.basic_ack(method.delivery_tag)

            channel.basic_consume(queue, callback, auto_ack=False)
            channel.start_consuming()
        except Exception:
            log.exception("Consumer reconnecting; unacked delivery will return")
            time.sleep(2)
        finally:
            if connection and connection.is_open:
                connection.close()
