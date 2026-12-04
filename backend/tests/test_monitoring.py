"""Feedback identity, review permissions, delayed labels and cohort denominators."""

from datetime import timedelta

import pytest
from app.auth.dependencies import Principal, principal
from app.auth.service import seed_users
from app.cases.models import Case
from app.cases.service import Action, act, event_handler
from app.core.broker import consume_once
from app.core.config import Settings
from app.core.db import Base, Outbox, now
from app.core.events import Event
from app.main import create_app
from app.monitoring import router, service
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
            "evidence_source": "customer_verification",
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


def test_one_analyst_confirmation_immediately_changes_report(context):
    client, factory, _ = context
    score(factory)
    label = client.post("/reviews/assignments/high/labels", json=label_body()).json()
    assert label["status"] == "approved"
    assert label["actor"] == "alice"
    assert client.post(f"/reviews/labels/{label['id']}/adjudications", json={}).status_code == 404
    with factory() as session:
        report = build_report(session)
        assert report["review_precision"]["value"] == 1
        assert report["confusion"] == {"tp": 1, "fp": 0, "tn": 0, "fn": 0}
        assert report["labels_pending"] == 0


def test_same_analyst_correction_is_effective_immediately_and_preserves_history(context):
    client, factory, _ = context
    score(factory)
    first = client.post("/reviews/assignments/high/labels", json=label_body()).json()
    before_correction = now()
    correction = client.post("/reviews/assignments/high/labels", json=label_body(
        request_id="corrected-label-request", supersedes=first["id"], outcome="legitimate")).json()
    assert correction["status"] == "approved"
    with factory() as session:
        assert build_report(session)["confusion"]["fp"] == 1
        assert build_report(session, at=before_correction)["confusion"]["tp"] == 1
        assert session.scalar(select(func.count()).select_from(LabelReview)) == 2
    assert client.post("/reviews/assignments/high/labels", json=label_body(
        request_id="stale-correction-request", supersedes=first["id"])).status_code == 409


def test_legacy_pending_confirmation_needs_no_second_reviewer(context):
    client, factory, _ = context
    score(factory)
    label = client.post("/reviews/assignments/high/labels", json=label_body()).json()
    with factory.begin() as session:
        row = session.get(LabelReview, label["id"])
        row.data = {**row.data, "status": "pending", "adjudications": []}
    assert client.get("/reviews/labels").json()["items"][0]["status"] == "approved"
    with factory() as session:
        assert build_report(session)["confusion"]["tp"] == 1


def test_inconclusive_and_unscored_are_not_negative_labels(context):
    client, factory, app = context
    score(factory)
    score(factory, "low", "low")
    as_lead(app)
    for identity in ("high", "low"):
        response = client.post(f"/reviews/assignments/{identity}/labels", json=label_body(
            request_id=f"uncertain-label-{identity}", outcome="inconclusive"))
        assert response.status_code == 200
        assert response.json()["status"] == "approved"
    with factory() as session:
        report = build_report(session)
    assert report["verified_scored"] == 0
    assert report["low_fraud_sample"]["value"] is None
    assert report["label_coverage"]["numerator"] == 0


def test_close_without_evidence_reference_confirms_label_immediately(context):
    client, factory, _ = context
    score(factory)
    response = client.post("/cases/high/actions", json={"action": "close", "expected_version": 2,
        "reason": "Closed after investigating", "outcome": "confirmed_fraud"})
    assert response.status_code == 200
    row = client.get("/reviews/labels").json()["items"][0]
    assert row["status"] == "approved"
    assert row["evidence_reference"] is None
    with factory() as session:
        assert build_report(session)["confusion"]["tp"] == 1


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


def test_quality_alerts_follow_weekly_reports_and_unpublished_cases_events(context, monkeypatch):
    client, factory, _ = context
    start = now()
    checked_at = start
    scoring_p95 = 501
    monkeypatch.setattr(router, "now", lambda: checked_at)
    monkeypatch.setattr(service, "build_report", lambda session, days, at: {
        "generated_at": at.isoformat(), "predictions": 100 if days == 7 else 200,
        "scoring_p95_ms": scoring_p95 if days == 7 else 700, "sample_hash": "test",
    })
    with factory.begin() as session:
        session.add(Outbox(id="pending", event={}, created_at=start))
        session.add(Outbox(id="sent", event={}, created_at=start - timedelta(hours=1),
                           published_at=start))

    refresh_reports(factory, at=checked_at)
    assert client.get("/monitoring/quality").json()["alerts"] == []
    checked_at += timedelta(minutes=5)
    refresh_reports(factory, at=checked_at)
    assert client.get("/monitoring/quality").json()["alerts"] == []
    checked_at += timedelta(minutes=5)
    refresh_reports(factory, at=checked_at)
    assert client.get("/monitoring/quality?days=30").json()["alerts"] == [
        "cases_outbox_stalled", "scoring_latency_high",
    ]

    checked_at += timedelta(minutes=15)
    assert client.get("/monitoring/quality").json()["alerts"] == ["cases_outbox_stalled"]
    refresh_reports(factory, at=checked_at)
    assert client.get("/monitoring/quality").json()["alerts"] == ["cases_outbox_stalled"]
    with factory.begin() as session:
        session.get(Outbox, "pending").published_at = checked_at
    scoring_p95 = 500
    checked_at += timedelta(minutes=5)
    refresh_reports(factory, at=checked_at)
    assert client.get("/monitoring/quality?days=90").json()["alerts"] == []


