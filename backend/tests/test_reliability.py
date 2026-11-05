import pytest
from app.cases.models import Case
from app.core.broker import consume_once
from app.core.config import settings
from app.core.db import Base
from app.core.events import Event
from app.ingestion.models import Transaction
from app.ingestion.service import accept, project_result
from app.scoring.models import ScoringResult
from app.scoring.service import handler
from app.transactions.schemas import TransactionInput
from fastapi import HTTPException
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

PAYLOAD = {"transaction_id": "tx", "trans_date_trans_time": "2020-06-22T12:00:00",
           "account_token": "acct_test", "merchant_token": "merchant_test", "city_token": "city_test",
           "gender": "F", "state": "CA", "job": "Engineer", "dob": "1980-01-02", "city_pop": 1000,
           "amt": 100, "category": "shopping_net", "lat": 10, "long": 106,
           "merch_lat": 11, "merch_long": 107}


@pytest.fixture
def factory(tmp_path):
    engine = create_engine(f"sqlite:///{tmp_path / 'ingestion.db'}")
    Base.metadata.create_all(engine)
    return sessionmaker(engine, expire_on_commit=False)


def test_published_request_still_counts_toward_inflight_limit(factory, monkeypatch):
    config = settings()
    monkeypatch.setattr(config, "max_backlog", 1)
    accept(factory, TransactionInput(**PAYLOAD))
    # Even if a publisher has sent the event, accepted work still counts until scoring completes.
    with pytest.raises(HTTPException) as exc:
        accept(factory, TransactionInput(**{**PAYLOAD, "transaction_id": "tx-other"}))
    assert exc.value.status_code == 503
    assert accept(factory, TransactionInput(**PAYLOAD))["id"] == "tx"
    event = Event(event_type="scoring.completed", transaction_id="tx", correlation_id="corr",
                  payload={"id": "tx", "processing": "scored", "score": .9, "risk": "high"})
    consume_once(factory, event, project_result)
    accept(factory, TransactionInput(**{**PAYLOAD, "transaction_id": "tx-other"}))


def test_scoring_persists_result_and_event_before_case_projection(factory):
    first = accept(factory, TransactionInput(**PAYLOAD))
    event = Event(event_type="transaction.accepted", transaction_id="tx", correlation_id="corr",
                  payload={"transaction": PAYLOAD, "accepted_at": first["accepted_at"]})

    class Model:
        thresholds = [0.2, 0.8]
        version = "test"
        routing_version = "test"

        def predict(self, transaction):
            return 0.9, {"amt": 100}

    consume_once(factory, event, handler(Model()))
    with factory() as session:
        assert session.get(Transaction, "tx").data["processing"] == "accepted"
        assert session.get(ScoringResult, "tx").data["score"] == 0.9
        assert session.get(Case, "tx") is None


def test_rate_limit_is_shared_durable_and_does_not_reject_safe_retry(factory, monkeypatch):
    monkeypatch.setattr(settings(), "max_ingest_per_second", 1)
    accept(factory, TransactionInput(**PAYLOAD))
    assert accept(factory, TransactionInput(**PAYLOAD))["id"] == "tx"
    with pytest.raises(HTTPException) as exc:
        accept(factory, TransactionInput(**{**PAYLOAD, "transaction_id": "second"}))
    assert exc.value.status_code == 429
