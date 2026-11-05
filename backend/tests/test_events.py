import pytest
from app.cases.models import Case
from app.core.broker import consume_once, publish_once
from app.core.db import Base, Inbox, Outbox
from app.core.events import Event
from app.ingestion.models import Transaction
from app.ingestion.service import accept
from app.scoring.models import ScoringResult
from app.scoring.service import failed, handler
from app.transactions.schemas import TransactionInput
from fastapi import HTTPException
from sqlalchemy import create_engine, func, select
from sqlalchemy.orm import sessionmaker

PAYLOAD = {"transaction_id": "tx-event", "trans_date_trans_time": "2020-06-22T12:00:00",
           "account_token": "acct_test", "merchant_token": "merchant_test", "city_token": "city_test",
           "gender": "F", "state": "CA", "job": "Engineer", "dob": "1980-01-02", "city_pop": 1000,
           "amt": 100, "category": "shopping_net", "lat": 10, "long": 106,
           "merch_lat": 11, "merch_long": 107}


@pytest.fixture
def factory(tmp_path):
    engine = create_engine(f"sqlite:///{tmp_path / 'owner.db'}")
    Base.metadata.create_all(engine)
    return sessionmaker(engine, expire_on_commit=False)


def test_accept_is_durable_idempotent_and_conflict_safe(factory):
    transaction = TransactionInput(**PAYLOAD)
    first = accept(factory, transaction)
    assert first == accept(factory, transaction)
    with pytest.raises(HTTPException) as exc:
        accept(factory, TransactionInput(**{**PAYLOAD, "amt": 101}))
    assert exc.value.status_code == 409
    with factory() as session:
        assert session.scalar(select(func.count()).select_from(Outbox)) == 1
        assert session.get(Transaction, "tx-event").data["processing"] == "accepted"


def test_outbox_not_marked_published_on_failed_confirm(factory):
    accept(factory, TransactionInput(**PAYLOAD))

    class Broker:
        def basic_publish(self, *args, **kwargs):
            raise ConnectionError("Lost confirm")

    with pytest.raises(ConnectionError):
        publish_once(factory, Broker())
    with factory() as session:
        assert session.scalar(select(Outbox)).published_at is None


def test_consumer_business_key_and_inbox_survive_duplicate_delivery(factory):
    event = Event(event_type="transaction.accepted", transaction_id="tx-event",
                  correlation_id="corr", payload={"transaction": PAYLOAD,
                  "accepted_at": "2026-10-30T00:00:00+00:00"})

    class Model:
        thresholds = [0.2, 0.8]
        version = "model"
        routing_version = "routing"

        def predict(self, transaction):
            return 0.9, {"amt": 100, "category": "shopping_net", "trans_time": 12}

    with factory.begin() as session:
        session.add(Transaction(id="tx-event", data={"processing": "accepted", "fingerprint": "kept"}))
    consume_once(factory, event, handler(Model()))
    consume_once(factory, event, handler(Model()))
    duplicate = event.model_copy(update={"event_id": "duplicate"})
    consume_once(factory, duplicate, handler(Model()))
    with factory() as session:
        assert session.get(Transaction, "tx-event").data["processing"] == "accepted"
        assert session.get(ScoringResult, "tx-event").data["risk"] == "high"
        assert session.get(Case, "tx-event") is None
        assert session.scalar(select(func.count()).select_from(Outbox)) == 1
        assert session.scalar(select(func.count()).select_from(Inbox)) == 2


def test_failure_rolls_back_inbox_and_never_becomes_low(factory):
    event = Event(event_type="transaction.accepted", transaction_id="tx-event",
                  correlation_id="corr", payload={"transaction": PAYLOAD})

    def broken(session, event):
        session.add(Transaction(id="bad", data={}))
        raise TimeoutError()

    with pytest.raises(TimeoutError):
        consume_once(factory, event, broken)
    with factory() as session:
        assert session.get(Transaction, "bad") is None
        assert session.get(Inbox, event.event_id) is None
    with factory.begin() as session:
        session.add(Transaction(id="tx-event", data={"processing": "accepted"}))
    consume_once(factory, event, lambda s, e: failed(s, e, TimeoutError()))
    with factory() as session:
        data = session.get(ScoringResult, "tx-event").data
        assert data["processing"] == "unscored" and data["risk"] is None


def test_unknown_event_schema_is_rejected():
    from pydantic import ValidationError
    with pytest.raises(ValidationError):
        Event(event_type="transaction.accepted", schema_version=2,
              transaction_id="tx", correlation_id="corr", payload={})
