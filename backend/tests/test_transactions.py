"""Validate transaction admission through the deployed asynchronous API."""

import pytest
from app.core.config import Settings
from app.core.db import Base, Outbox
from app.ingestion.models import Transaction
from app.main import create_app
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, func, select
from sqlalchemy.orm import sessionmaker

PAYLOAD = {
    "transaction_id": "tx-validation",
    "account_token": "acct_test", "merchant_token": "merchant_test", "city_token": "city_test",
    "gender": "F", "state": "CA", "job": "Engineer", "dob": "1980-01-02", "city_pop": 1000,
    "trans_date_trans_time": "2020-06-22T12:00:00",
    "amt": 100.0,
    "category": "shopping_net",
    "lat": 10,
    "long": 106,
    "merch_lat": 11,
    "merch_long": 107,
}


@pytest.fixture
def admission(tmp_path):
    engine = create_engine(
        f"sqlite:///{tmp_path / 'admission.db'}", connect_args={"check_same_thread": False},
    )
    Base.metadata.create_all(engine)
    factory = sessionmaker(engine, expire_on_commit=False)
    config = Settings(ingest_api_key="test-ingest", lead_api_key="test-lead")
    try:
        with TestClient(create_app(config, factory)) as client:
            client.headers["Authorization"] = "Bearer test-ingest"
            yield client, factory
    finally:
        engine.dispose()


@pytest.mark.parametrize("changes", [
    {"is_fraud": 1},
    {"cc_num": "4111111111111111"},
    {"account_token": "4111111111111111"},
    {"merchant_token": "raw merchant name"},
    {"city_token": "city/invalid"},
    {"gender": "unknown"},
    {"state": "California"},
    {"job": " "},
    {"dob": "invalid"},
    {"city_pop": -1},
    {"city_pop": 1.5},
    {"amt": -1},
    {"lat": 91},
    {"category": " "},
    {"trans_date_trans_time": "invalid"},
    {"trans_date_trans_time": "2020-06-22T12:00:00+07:00"},
])
def test_invalid_input_is_not_persisted_or_queued(admission, changes):
    client, factory = admission
    assert client.post("/transactions", json={**PAYLOAD, **changes}).status_code == 422
    with factory() as session:
        assert session.scalar(select(func.count()).select_from(Transaction)) == 0
        assert session.scalar(select(func.count()).select_from(Outbox)) == 0


def test_accept_returns_location_and_pending_state(admission):
    client, factory = admission
    response = client.post("/transactions", json=PAYLOAD)
    assert response.status_code == 202
    assert response.headers["Location"] == f"/transactions/{PAYLOAD['transaction_id']}"
    assert response.json()["processing"] == "accepted"
    with factory() as session:
        assert session.get(Transaction, PAYLOAD["transaction_id"]) is not None
        assert session.scalar(select(func.count()).select_from(Outbox)) == 1


@pytest.mark.parametrize("field", [
    "account_token", "merchant_token", "city_token", "gender", "state", "job", "dob", "city_pop",
])
def test_account_context_is_required(admission, field):
    client, factory = admission
    payload = {key: value for key, value in PAYLOAD.items() if key != field}
    assert client.post("/transactions", json=payload).status_code == 422
    with factory() as session:
        assert session.scalar(select(func.count()).select_from(Outbox)) == 0


def test_ingestion_api_only_exposes_its_own_routes(admission):
    client, _ = admission
    routes = client.get("/openapi.json").json()["paths"]
    assert "/transactions" in routes
    assert "/cases" not in routes and "/auth/login" not in routes
