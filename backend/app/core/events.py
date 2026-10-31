"""Versioned wire contract. Ground truth and secrets never enter these events."""

from datetime import UTC, datetime
from typing import Any, Literal
from uuid import uuid4

from pydantic import BaseModel, ConfigDict, Field

EventType = Literal[
    "transaction.accepted", "scoring.completed", "scoring.failed",
    "brief.requested", "brief.completed", "brief.failed",
]


class Event(BaseModel):
    model_config = ConfigDict(extra="forbid")

    event_id: str = Field(default_factory=lambda: str(uuid4()))
    event_type: EventType
    schema_version: Literal[1] = 1
    occurred_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    transaction_id: str = Field(min_length=1, max_length=128)
    correlation_id: str
    causation_id: str | None = None
    payload: dict[str, Any]


def derived(event: Event, event_type: EventType, payload: dict[str, Any]) -> Event:
    return Event(
        event_type=event_type, transaction_id=event.transaction_id,
        correlation_id=event.correlation_id, causation_id=event.event_id, payload=payload,
    )
