"""Feedback identity, review permissions, delayed labels and cohort denominators."""

from datetime import timedelta

import pytest
from app.auth.dependencies import Principal, principal
from app.auth.service import seed_users
from app.cases.models import Case
from app.cases.service import Action, act, event_handler
from app.core.broker import consume_once
from app.core.config import Settings
from app.core.db import Base, now
from app.core.events import Event
from app.main import create_app
from app.monitoring import service
from app.monitoring.models import EvaluationRun, Feedback, LabelReview
from app.monitoring.service import build_report, refresh_reports
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, func, select
from sqlalchemy.orm import sessionmaker


@pytest.fixture
def context(tmp_path, monkeypatch):
    config = Settings(service="cases", monitoring_low_sample_rate=1)
    monkeypatch.setattr(service, "settings", lambda: config)
    engine = create_engine(f"sqlite:///{tmp_path / 'monitoring.db'}",
                           connect_args={"check_same_thread": False})
    Base.metadata.create_all(engine)
    factory = sessionmaker(engine, expire_on_commit=False)
    app = create_app(config, factory)
    app.dependency_overrides[principal] = lambda: Principal("alice", "analyst")
    with TestClient(app) as client:
        yield client, factory, app
    engine.dispose()


def score(factory, transaction_id="high", risk="high"):
    event = Event(event_type="scoring.completed", transaction_id=transaction_id,
                  correlation_id="test-correlation", payload={
                      "processing": "scored", "risk": risk, "score": .9 if risk == "high" else .1,
                      "model_version": "model-v1", "routing_version": "route-v1",
                      "scoring_latency_ms": 25, "features": {"has_history": 1},
                      "transaction": {"amt": 100, "category": "shopping_net"}})
    consume_once(factory, event, event_handler)
    consume_once(factory, event.model_copy(update={"event_id": "duplicate-"+transaction_id}), event_handler)
    if risk != "low":
        act(factory, transaction_id, Action(action="claim", reason="Review assigned case",
            expected_version=1), Principal("alice", "analyst"))
    return event


def brief(factory, transaction_id="high", job="job-1"):
    event = Event(event_type="brief.completed", transaction_id=transaction_id,
                  correlation_id="test-correlation", payload={
                      "job_id": job, "index_id": "index-1", "summary": "Check evidence",
                      "checklist": [{"action": "Check customer", "chunk_ids": [42]}],
                      "citations": [{"chunk_id": 42, "content": "Check customer confirmation"},
                                    {"chunk_id": "unused", "content": "Unused retrieved source"}],
                      "retrieval_plan": {}, "brief_latency_ms": 1000})
    consume_once(factory, event, event_handler)


def feedback_body(**updates):
    return {"request_id": "feedback-request-1", "brief_job_id": "job-1", "target": "retrieval",
            "judgments": [{"chunk_id": "42", "grade": 2}], **updates}


def label_body(**updates):
    return {"request_id": "label-request-1", "outcome": "confirmed_fraud",
            "evidence_source": "customer_verification", "evidence_reference": "verification-123",
            "reason": "Verified with independent investigation", **updates}


def as_lead(app, name="bob"):
    app.dependency_overrides[principal] = lambda: Principal(name, "lead")


def test_feedback_is_tied_to_served_snapshot_and_idempotent(context):
    client, factory, _ = context
    score(factory)
    brief(factory)
    body = feedback_body()
    first = client.post("/cases/high/feedback", json=body)
    assert first.status_code == 200
    assert first.json()["actor"] == "alice"
    assert first.json()["index_id"] == "index-1"
    assert client.post("/cases/high/feedback", json=body).json()["id"] == first.json()["id"]
    assert client.post("/cases/high/feedback", json={**body, "comment": "Changed"}).status_code == 409
    with factory() as session:
        assert session.scalar(select(func.count()).select_from(Feedback)) == 1
        assert len(session.get(Feedback, first.json()["id"]).data["chunk_hashes"]) == 1


@pytest.mark.parametrize("updates", [
    {"brief_job_id": "other-job"}, {"judgments": [{"chunk_id": "999", "grade": 2}]},
    {"judgments": [{"chunk_id": "unused", "grade": 2}]},
    {"judgments": [{"chunk_id": "42", "grade": True}]},
    {"judgments": [{"chunk_id": "42", "grade": 0}, {"chunk_id": "42", "grade": 2}]},
    {"actor": "lead"}, {"reasons": ["made_up_reason"]},
])
def test_invalid_feedback_cannot_poison_ratings(context, updates):
    client, factory, _ = context
    score(factory)
    brief(factory)
    assert client.post("/cases/high/feedback", json=feedback_body(**updates)).status_code == 422


def test_revisions_do_not_double_count_and_old_brief_keeps_its_feedback(context):
    client, factory, _ = context
    score(factory)
    brief(factory)
    old = client.post("/cases/high/feedback", json=feedback_body()).json()
    replacement = feedback_body(request_id="revision-request-2", supersedes=old["id"],
                                judgments=[{"chunk_id": "42", "grade": 0}])
    assert client.post("/cases/high/feedback", json=replacement).status_code == 200
    assert client.post("/cases/high/feedback", json=feedback_body(
        request_id="another-request-3", supersedes=old["id"])).status_code == 409
    brief(factory, job="job-2")
    assert client.get("/cases/high").json()["brief"]["job_id"] == "job-2"
    assert client.post("/cases/high/feedback", json=feedback_body(
        request_id="new-job-request-4", brief_job_id="job-2")).status_code == 200
    with factory() as session:
        report = build_report(session)
    assert report["chunks_rated"] == 2
    assert report["relevant_sources"]["numerator"] == 1
    assert client.get("/cases/high/feedback").json()["total"] == 3


def test_other_case_job_and_unclaimed_case_are_rejected(context):
    client, factory, app = context
    score(factory)
    brief(factory)
    score(factory, "other")
    assert client.post("/cases/other/feedback", json=feedback_body()).status_code == 422
    app.dependency_overrides[principal] = lambda: Principal("charlie", "analyst")
    assert client.post("/cases/high/feedback", json=feedback_body()).status_code == 403


def test_low_sample_is_durable_without_opening_case_and_requires_claim(context):
    client, factory, _ = context
    score(factory, "low", "low")
    assignments = client.get("/reviews/assignments").json()
    assert assignments["total"] == 1
    assert assignments["items"][0]["probability"] == 1
    with factory() as session:
        assert session.get(Case, "low") is None
    assert client.post("/reviews/assignments/low/labels", json=label_body()).status_code == 403
    assert client.post("/reviews/assignments/low/claim", json={"expected_version": 1}).status_code == 200
    assert client.post("/reviews/assignments/low/claim", json={"expected_version": 1}).status_code == 409
    assert client.post("/reviews/assignments/low/labels", json=label_body()).status_code == 200


def test_label_requires_other_lead_and_approved_label_changes_denominators(context):
    client, factory, app = context
    score(factory)
    label = client.post("/reviews/assignments/high/labels", json=label_body()).json()
    decision = {"expected_version": 1, "decision": "approved", "reason": "Evidence reviewed independently"}
    assert client.post(f"/reviews/labels/{label['id']}/adjudications", json=decision).status_code == 403
    as_lead(app, "alice")
    assert client.post(f"/reviews/labels/{label['id']}/adjudications", json=decision).status_code == 403
    with factory() as session:
        assert build_report(session)["review_precision"]["value"] is None
    as_lead(app)
    assert client.post(f"/reviews/labels/{label['id']}/adjudications", json=decision).status_code == 200
    assert client.post(f"/reviews/labels/{label['id']}/adjudications", json=decision).status_code == 409
    with factory() as session:
        report = build_report(session)
        assert report["review_precision"]["value"] == 1
        assert report["confusion"] == {"tp": 1, "fp": 0, "tn": 0, "fn": 0}
        assert report["recall"] is None


def test_correction_keeps_old_verified_label_until_new_approval(context):
    client, factory, app = context
    score(factory)
    first = client.post("/reviews/assignments/high/labels", json=label_body()).json()
    as_lead(app)
    decision = {"expected_version": 1, "decision": "approved", "reason": "Evidence reviewed independently"}
    client.post(f"/reviews/labels/{first['id']}/adjudications", json=decision)
    before_correction = now()
    # Bob creates a correction; Carol, a different lead, verifies it.
    correction = client.post("/reviews/assignments/high/labels", json=label_body(
        request_id="corrected-label-request", supersedes=first["id"], outcome="legitimate")).json()
    with factory() as session:
        assert build_report(session)["confusion"]["tp"] == 1
    as_lead(app, "carol")
    client.post(f"/reviews/labels/{correction['id']}/adjudications", json=decision)
    with factory() as session:
        assert build_report(session)["confusion"]["fp"] == 1
        assert build_report(session, at=before_correction)["confusion"]["tp"] == 1
        assert session.scalar(select(func.count()).select_from(LabelReview)) == 2


def test_inconclusive_and_unscored_are_not_negative_labels(context):
    client, factory, app = context
    score(factory)
    score(factory, "low", "low")
    as_lead(app)
    rows = []
    for identity in ("high", "low"):
        rows.append(client.post(f"/reviews/assignments/{identity}/labels", json=label_body(
            request_id=f"uncertain-label-{identity}", outcome="inconclusive")).json())
    as_lead(app, "carol")
    for row in rows:
        assert client.post(f"/reviews/labels/{row['id']}/adjudications", json={
            "expected_version": 1, "decision": "approved", "reason": "Still insufficient information",
        }).status_code == 200
    with factory() as session:
        report = build_report(session)
    assert report["verified_scored"] == 0
    assert report["low_fraud_sample"]["value"] is None
    assert report["label_coverage"]["numerator"] == 0


def test_close_creates_pending_label_atomically_and_legacy_evidence_cannot_be_approved(context):
    client, factory, app = context
    score(factory)
    response = client.post("/cases/high/actions", json={"action": "close", "expected_version": 2,
        "reason": "Closed after investigating", "outcome": "confirmed_fraud"})
    assert response.status_code == 200
    row = client.get("/reviews/labels").json()["items"][0]
    assert row["status"] == "pending"
    as_lead(app)
    assert client.post(f"/reviews/labels/{row['id']}/adjudications", json={
        "expected_version": 1, "decision": "approved", "reason": "Evidence reviewed independently",
    }).status_code == 422


def test_close_accepts_maximum_length_transaction_id(context):
    client, factory, _ = context
    transaction_id = "x" * 128
    score(factory, transaction_id)
    response = client.post(f"/cases/{transaction_id}/actions", json={
        "action": "close", "expected_version": 2, "reason": "Investigated with evidence",
        "outcome": "legitimate", "evidence_reference": "customer-verification-123"})
    assert response.status_code == 200


def test_expired_cohorts_empty_values_and_cached_metrics(context):
    client, factory, app = context
    score(factory)
    brief(factory)
    as_lead(app)
    refresh_reports(factory, at=now())
    report = client.get("/monitoring/quality?days=7").json()["report"]
    assert report["predictions"] == 1 and report["helpful"]["value"] is None
    assert "fraud_quality_report_ready 1" in client.get("/metrics").text
    assert client.get("/monitoring/quality?days=8").status_code == 422
    at = now() + timedelta(days=10)
    refresh_reports(factory, at=at)
    refresh_reports(factory, at=at)
    with factory() as session:
        runs = list(session.scalars(select(EvaluationRun)))
        assert len(runs) == 9  # three latest + three runs for each distinct timestamp
        assert session.get(EvaluationRun, "latest-7").data["predictions"] == 0


def test_bearer_roles_and_session_csrf_cover_monitoring(context):
    client, factory, app = context
    score(factory)
    brief(factory)
    app.dependency_overrides.clear()
    assert client.get("/monitoring/quality").status_code == 401
    seed_users(factory, [("alice", "a-test-password", "analyst")])
    login = client.post("/auth/login", json={"username": "alice", "password": "a-test-password"}).json()
    assert client.post("/cases/high/feedback", json=feedback_body()).status_code == 403
    assert client.post("/cases/high/feedback", json=feedback_body(), headers={
        "X-CSRF-Token": login["csrf_token"], "Origin": "https://untrusted.example",
    }).status_code == 403
    assert client.post("/cases/high/feedback", json=feedback_body(), headers={
        "X-CSRF-Token": login["csrf_token"],
    }).status_code == 200
    assert client.post("/monitoring/refresh", headers={"X-CSRF-Token": login["csrf_token"]}).status_code == 403


