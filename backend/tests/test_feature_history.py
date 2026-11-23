"""History is committed exactly once with the scoring result and outgoing event."""

from copy import deepcopy
from functools import partial

import fraud_ml.lightgbm_features as features
import pytest
from app.core.broker import consume_once
from app.core.db import Base, Inbox, Outbox
from app.core.events import Event
from app.scoring import service
from app.scoring.models import FeatureHistory, ScoringResult
from fraud_ml.features import pseudonym
from sqlalchemy import create_engine, func, select
from sqlalchemy.orm import sessionmaker

TRANSACTION = {
    "transaction_id": "tx-first", "trans_date_trans_time": "2020-06-22T12:00:00",
    "account_token": "acct_test", "merchant_token": "merchant_test", "city_token": "city_test",
    "gender": "F", "state": "CA", "job": "Engineer", "dob": "1980-01-02", "city_pop": 1000,
    "amt": 100, "category": "shopping_net", "lat": 10, "long": 106,
    "merch_lat": 11, "merch_long": 107,
}


def event_for(transaction_id="tx-first", timestamp="2020-06-22T12:00:00", **changes):
    return Event(
        event_type="transaction.accepted", transaction_id=transaction_id, correlation_id="corr",
        payload={"accepted_at": "2026-10-30T00:00:00+00:00", "transaction": {
            **TRANSACTION, "transaction_id": transaction_id,
            "trans_date_trans_time": timestamp, **changes,
        }},
    )


def update_history(history, transaction):
    check_order(history, transaction)
    return {**deepcopy(history), "count": history.get("count", 0) + 1,
            "last_time": transaction["trans_date_trans_time"], "last_id": transaction["transaction_id"]}


def check_order(history, transaction):
    if history.get("last_time") and (
        transaction["trans_date_trans_time"], transaction["transaction_id"],
    ) <= (history["last_time"], history["last_id"]):
        raise ValueError("Account transaction is late or has a duplicate ordering key")


class HistoryPredictor:
    supports_history = True
    thresholds = [0.2, 0.8]
    version = "history-model"
    routing_version = "routing"

    def __init__(self):
        self.seen = []

    def predict(self, transaction, history=None):
        check_order(history, transaction)
        self.seen.append(deepcopy(history))
        return 0.9, {"prior_count": history.get("count", 0)}


@pytest.fixture
def factory(tmp_path, monkeypatch):
    # Isolate backend transaction guarantees from the ML implementation being developed.
    monkeypatch.setattr(features, "update_history", update_history, raising=False)
    engine = create_engine(f"sqlite:///{tmp_path / 'history.db'}")
    Base.metadata.create_all(engine)
    try:
        yield sessionmaker(engine, expire_on_commit=False)
    finally:
        engine.dispose()


def test_duplicate_delivery_never_updates_history(factory):
    model = HistoryPredictor()
    event = event_for()
    consume_once(factory, event, service.handler(model))
    consume_once(factory, event, service.handler(model))
    consume_once(factory, event.model_copy(update={"event_id": "redelivery"}), service.handler(model))
    assert model.seen == [{}]
    with factory() as session:
        row = session.get(FeatureHistory, "acct_test")
        assert row.version == 1 and row.state["count"] == 1
        assert session.scalar(select(func.count()).select_from(ScoringResult)) == 1
        assert session.scalar(select(func.count()).select_from(Outbox)) == 1


def test_restart_uses_committed_history_and_accounts_are_isolated(factory):
    consume_once(factory, event_for(), service.handler(HistoryPredictor()))
    # New engine/session pool and predictor, with no process-local history retained.
    factory.kw["bind"].dispose()
    engine = create_engine(factory.kw["bind"].url)
    restarted = sessionmaker(engine, expire_on_commit=False)
    model = HistoryPredictor()
    model.version = "replacement-model"
    try:
        consume_once(restarted, event_for("tx-second", "2020-06-22T12:01:00"), service.handler(model))
        consume_once(restarted, event_for("tx-other", account_token="acct_other"), service.handler(model))
        assert model.seen == [{
            "count": 1, "last_time": "2020-06-22T12:00:00", "last_id": "tx-first",
        }, {}]
        with restarted() as session:
            row = session.get(FeatureHistory, "acct_test")
            assert row.version == 2 and row.state["count"] == 2
            assert session.get(ScoringResult, "tx-second").data["features"] == {"prior_count": 1}
            assert session.get(FeatureHistory, "acct_other").version == 1
    finally:
        engine.dispose()


@pytest.mark.parametrize("timestamp,transaction_id", [
    ("2020-06-22T11:59:59", "tx-late"), ("2020-06-22T12:00:00", "tx-earlier"),
])
def test_reversed_order_is_unscored_without_changing_history(factory, timestamp, transaction_id):
    model = HistoryPredictor()
    consume_once(factory, event_for(), service.handler(model))
    late = event_for(transaction_id, timestamp)
    with pytest.raises(ValueError) as exc:
        consume_once(factory, late, service.handler(model))
    consume_once(factory, late, partial(service.failed, exc=exc.value))
    assert model.seen == [{}]
    with factory() as session:
        row = session.get(FeatureHistory, "acct_test")
        assert row.version == 1 and row.state["count"] == 1
        result = session.get(ScoringResult, transaction_id).data
        assert result["processing"] == "unscored" and result["error"] == "ValueError"
        assert result["risk"] is None and result["score"] is None


def test_equal_time_with_later_id_is_scored_and_committed(factory):
    model = HistoryPredictor()
    consume_once(factory, event_for(), service.handler(model))
    consume_once(factory, event_for("tx-second"), service.handler(model))
    assert model.seen[-1]["last_id"] == "tx-first"
    with factory() as session:
        row = session.get(FeatureHistory, "acct_test")
        assert row.version == 2 and row.state["count"] == 2
        assert row.state["last_id"] == "tx-second"
        assert row.state["last_time"] == "2020-06-22T12:00:00"
        assert session.get(ScoringResult, "tx-second").data["features"] == {"prior_count": 1}


@pytest.mark.parametrize("existing", [False, True])
def test_outbox_failure_rolls_back_history_result_and_inbox(factory, monkeypatch, existing):
    if existing:
        consume_once(factory, event_for(), service.handler(HistoryPredictor()))
    event = event_for("tx-failing", "2020-06-22T12:01:00")
    real_emit = service.emit

    def broken_emit(session, event):
        real_emit(session, event)
        session.flush()  # Even flushed history/result/outbox changes must roll back.
        raise RuntimeError("outbox failure")

    monkeypatch.setattr(service, "emit", broken_emit)
    with pytest.raises(RuntimeError, match="outbox failure"):
        consume_once(factory, event, service.handler(HistoryPredictor()))
    with factory() as session:
        row = session.get(FeatureHistory, "acct_test")
        if existing:
            assert row.version == 1 and row.state["count"] == 1
        else:
            assert row is None
        assert session.get(ScoringResult, event.transaction_id) is None
        assert session.get(Inbox, event.event_id) is None
        assert session.scalar(select(func.count()).select_from(Outbox)) == int(existing)


def test_failed_history_update_rolls_back_scoring(factory, monkeypatch):
    def broken_update(history, transaction):
        raise ValueError("bad history")

    monkeypatch.setattr(features, "update_history", broken_update)
    event = event_for()
    with pytest.raises(ValueError, match="bad history"):
        consume_once(factory, event, service.handler(HistoryPredictor()))
    with factory() as session:
        for model in [FeatureHistory, ScoringResult, Outbox, Inbox]:
            assert session.scalar(select(func.count()).select_from(model)) == 0


def test_history_predictor_requires_context_even_for_preexisting_queued_events(factory):
    from pydantic import ValidationError

    event = event_for()
    del event.payload["transaction"]["account_token"]
    model = HistoryPredictor()
    with pytest.raises(ValidationError):
        consume_once(factory, event, service.handler(model))
    assert model.seen == []
    with factory() as session:
        assert session.scalar(select(func.count()).select_from(FeatureHistory)) == 0


def test_explicit_legacy_predictor_keeps_stateless_call_path(factory):
    class Legacy:
        supports_history = False
        thresholds = [0.2, 0.8]
        version = "legacy"
        routing_version = "routing"

        def predict(self, transaction):
            return 0.1, {"amt": transaction["amt"]}

    consume_once(factory, event_for(), service.handler(Legacy()))
    with factory() as session:
        assert session.get(ScoringResult, "tx-first").data["processing"] == "scored"
        assert session.scalar(select(func.count()).select_from(FeatureHistory)) == 0


@pytest.mark.parametrize("second_time", ["2020-06-22T12:00:00", "2020-06-22T12:01:00"])
def test_real_predictor_feature_contract_round_trips_through_database(tmp_path, monkeypatch, second_time):
    import numpy as np
    from fraud_ml import predictor

    class Pipeline:
        def predict_proba(self, frame):
            assert list(frame.columns) == features.FEATURES
            return np.array([[0.1, 0.9]])

    monkeypatch.setattr(predictor.joblib, "load", lambda path: {
        "feature_version": features.FEATURE_VERSION, "model_version": "contract-model",
        "routing_version": "routing", "thresholds": [0.2, 0.8], "pipeline": Pipeline(),
    })
    model = predictor.Predictor("unused-artifact")
    engine = create_engine(f"sqlite:///{tmp_path / 'real-contract.db'}")
    Base.metadata.create_all(engine)
    factory = sessionmaker(engine, expire_on_commit=False)
    # Hex tokens produced by the ML payload helper may start with a digit.
    tokens = {name: "0" + pseudonym(name, "test") for name in [
        "account_token", "merchant_token", "city_token",
    ]}
    try:
        first = event_for(**tokens)
        consume_once(factory, first, service.handler(model))
        with factory() as session:
            before = deepcopy(session.get(FeatureHistory, tokens["account_token"]).state)
            snapshot = session.get(ScoringResult, "tx-first").data["features"]
            assert snapshot["secs_since_prev_txn"] == -1
            assert snapshot["amt_dev_from_card_mean"] == 0
        consume_once(factory, event_for("tx-second", second_time, amt=200, **tokens),
                     service.handler(model))
        with factory() as session:
            row = session.get(FeatureHistory, tokens["account_token"])
            snapshot = session.get(ScoringResult, "tx-second").data["features"]
            assert snapshot["secs_since_prev_txn"] >= 0
            assert snapshot["amt_dev_from_card_mean"] == 100
            assert snapshot["amt_ratio_to_card_mean"] == 2
            assert row.state["count"] == 2 and row.state["lgbm_amount_sum"] == 300
            assert before["count"] == 1 and row.version == 2
            assert row.state["last_id"] == "tx-second"
            assert set(snapshot) == set(features.FEATURES)
            assert "transaction_id" not in snapshot and "last_id" not in snapshot
        reversed_event = event_for("tx-reversed", second_time, **tokens)
        with pytest.raises(ValueError, match="ordering key") as exc:
            consume_once(factory, reversed_event, service.handler(model))
        consume_once(factory, reversed_event, partial(service.failed, exc=exc.value))
        with factory() as session:
            row = session.get(FeatureHistory, tokens["account_token"])
            assert row.version == 2 and row.state["last_id"] == "tx-second"
            assert session.get(ScoringResult, "tx-reversed").data["processing"] == "unscored"
    finally:
        engine.dispose()
