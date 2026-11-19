import pytest
from app.auth.dependencies import Principal, principal
from app.cases.models import Audit, Case
from app.cases.service import Action, act, event_handler
from app.core.broker import consume_once
from app.core.config import Settings
from app.core.db import Base, Outbox
from app.core.events import Event
from app.main import create_app
from fastapi import HTTPException
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, func, select
from sqlalchemy.orm import sessionmaker


@pytest.fixture
def factory(tmp_path):
    engine = create_engine(f"sqlite:///{tmp_path / 'cases.db'}")
    Base.metadata.create_all(engine)
    return sessionmaker(engine, expire_on_commit=False)


def create_case(factory, risk="high", transaction_id="tx-case"):
    result = {"processing": "scored" if risk else "unscored", "risk": risk, "score": 0.9,
              "transaction": {"amt": 900, "category": "shopping_net",
                              "trans_date_trans_time": "2020-06-22T02:00:00",
                              "lat": 10, "is_fraud": 1}}
    event = Event(event_type="scoring.completed" if risk else "scoring.failed",
                  transaction_id=transaction_id, correlation_id="correlation", payload=result)
    consume_once(factory, event, event_handler)
    consume_once(factory, event.model_copy(update={"event_id": "repeat-" + transaction_id}), event_handler)
    return event


def test_case_creation_idempotent_and_minimizes_llm_evidence(factory):
    create_case(factory)
    with factory() as session:
        assert session.scalar(select(func.count()).select_from(Case)) == 1
        assert session.scalar(select(func.count()).select_from(Audit)) == 1
        payload = session.scalar(select(Outbox)).event["payload"]["evidence"]
        assert set(payload["transaction"]) == {"amt", "category", "trans_date_trans_time"}
        assert "is_fraud" not in str(payload)


def test_low_skips_case_and_unscored_enters_exception_queue(factory):
    create_case(factory, "low", "low")
    create_case(factory, None, "failed")
    with factory() as session:
        assert session.get(Case, "low") is None
        assert session.get(Case, "failed").data["priority"] == "exception"


def test_retry_brief_api_reuses_evidence_and_rejects_duplicate_or_unauthorized_requests(factory):
    create_case(factory)
    with factory.begin() as session:
        row = session.get(Case, "tx-case")
        row.data = {**row.data, "brief_status": "failed", "brief": {"error": "ValueError"}}
        original = session.scalar(select(Outbox)).event
    app = create_app(Settings(service="cases"), factory)
    app.dependency_overrides[principal] = lambda: Principal("worker", "internal")
    with TestClient(app) as client:
        path = "/cases/tx-case/brief/retry"
        assert client.post(path, json={"expected_version": 1}).status_code == 403
        app.dependency_overrides[principal] = lambda: Principal("alice", "analyst")
        assert client.post(path, json={"expected_version": 99}).status_code == 409
        response = client.post(path, json={"expected_version": 1})
        assert response.status_code == 202
        assert response.json()["brief_status"] == "pending"
        assert response.json()["brief"] is None
        assert response.json()["audit"][-1]["action"] == "brief_retry"
        assert client.post(path, json={"expected_version": 1}).status_code == 409
        assert client.post(path, json={"expected_version": 2}).status_code == 409
        assert client.post("/cases/missing/brief/retry", json={"expected_version": 1}).status_code == 404
    with factory() as session:
        events = [r.event for r in session.scalars(select(Outbox).order_by(Outbox.created_at))]
        assert len(events) == 2
        assert events[-1]["payload"] == original["payload"]
        assert events[-1]["event_id"] != original["event_id"]
        assert session.get(Case, "tx-case").data["result"]["score"] == .9


def test_workflow_stale_writes_permissions_and_audit(factory):
    create_case(factory)
    analyst, lead = Principal("analyst", "analyst"), Principal("lead", "lead")
    claim = Action(action="claim", expected_version=1, reason="Review transaction")
    assert act(factory, "tx-case", claim, analyst)["version"] == 2
    with pytest.raises(HTTPException) as stale:
        act(factory, "tx-case", claim, analyst)
    assert stale.value.status_code == 409
    act(factory, "tx-case", Action(action="escalate", expected_version=2,
                                  reason="Need lead verification"), analyst)
    close = Action(action="close", expected_version=3, reason="Insufficient evidence to conclude",
                   outcome="inconclusive")
    with pytest.raises(HTTPException) as forbidden:
        act(factory, "tx-case", close, analyst)
    assert forbidden.value.status_code == 403
    assert act(factory, "tx-case", close, lead)["outcome"] == "inconclusive"
    with factory() as session:
        assert session.scalar(select(func.count()).select_from(Audit)) == 5


def test_case_api_pagination_role_enforcement_and_detail(factory):
    create_case(factory)
    app = create_app(Settings(service="cases"), factory)
    app.dependency_overrides[principal] = lambda: Principal("analyst", "analyst")
    with TestClient(app) as client:
        page = client.get("/cases?page_size=1").json()
        assert page["total"] == 1 and len(page["items"]) == 1
        assert client.get("/cases/tx-case").json()["audit"][0]["action"] == "created"
        assert client.get("/cases?page_size=101").status_code == 422
        app.dependency_overrides[principal] = lambda: Principal("source", "ingest")
        assert client.get("/cases").status_code == 403


def test_case_time_sorting_applies_before_pagination_and_preserves_filters(factory):
    from datetime import datetime, timezone

    for transaction_id, priority, day in [
        ("old-high", "high", 1), ("new-medium", "medium", 3),
        ("middle-high", "high", 2), ("same-time-high", "high", 2),
    ]:
        create_case(factory, priority, transaction_id)
        with factory.begin() as session:
            session.get(Case, transaction_id).created_at = datetime(2026, 1, day, tzinfo=timezone.utc)
    app = create_app(Settings(service="cases"), factory)
    app.dependency_overrides[principal] = lambda: Principal("analyst", "analyst")
    with TestClient(app) as client:
        def ids(query):
            response = client.get(f"/cases?{query}")
            assert response.status_code == 200
            return [item["id"] for item in response.json()["items"]]

        assert ids("sort=newest&page_size=1") == ["new-medium"]
        assert ids("sort=oldest&page_size=1") == ["old-high"]
        assert ids("sort=newest&priority=high&page_size=1&page=2") == ["middle-high"]
        assert ids("sort=oldest&priority=high") == ["old-high", "middle-high", "same-time-high"]
        assert ids("") == ["old-high", "middle-high", "same-time-high", "new-medium"]
        assert client.get("/cases?sort=unknown").status_code == 422


def test_brief_event_updates_read_model_without_changing_analyst_decision(factory):
    event = create_case(factory)
    act(factory, "tx-case", Action(action="close", expected_version=1,
        reason="No additional evidence", outcome="inconclusive"), Principal("lead", "lead"))
    brief = Event(event_type="brief.completed", transaction_id="tx-case", correlation_id="corr",
                  causation_id=event.event_id, payload={"summary": "Review evidence", "citations": []})
    consume_once(factory, brief, event_handler)
    with factory() as session:
        data = session.get(Case, "tx-case").data
        assert data["status"] == "closed" and data["outcome"] == "inconclusive"
        assert data["brief_status"] == "completed"
