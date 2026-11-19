"""Production evaluation consumes the served snapshot and rejects missing capture."""

from datetime import timedelta

from app.core.db import now
from app.monitoring.models import BriefSnapshot
from app.monitoring.service import digest
from test_monitoring import context as context
from test_rag_inputs import captured_row

from scripts.evaluate_production import capture


def test_capture_uses_original_inputs_keeps_failures_and_does_not_leak_labels(context):
    _, factory, _ = context
    row = captured_row()
    with factory.begin() as session:
        session.add(BriefSnapshot(id="valid", transaction_id="tx", data={
            "brief": row["brief"], "status": "completed", "snapshot_hash": digest(row["brief"])}))
        session.add(BriefSnapshot(id="legacy", transaction_id="tx-legacy", data={
            "brief": {"summary": "No captured response"}, "status": "completed",
            "snapshot_hash": "legacy-hash"}))
    with factory() as session:
        end = now() + timedelta(seconds=1)
        report = capture(session, end-timedelta(days=1), end, 20)
        again = capture(session, end-timedelta(days=1), end, 20)
    assert report == again
    assert report["identity"]["eligible"] == 2
    valid = next(r for r in report["cases"] if r["case_id"] == "valid")
    assert valid["brief"]["raw_response"] == row["brief"]["raw_response"]
    assert "captured_input_sha256" in valid
    assert "outcome" not in valid and "verified_label" not in valid
    missing = next(r for r in report["cases"] if r["case_id"] == "legacy")
    assert "capture_error" in missing and "brief" not in missing


def test_backfill_does_not_replace_existing_proposals(context, monkeypatch):
    from app.auth.dependencies import Principal
    from app.cases.service import Action, act
    from app.monitoring.models import LabelReview
    from sqlalchemy import func, select
    from test_monitoring import score

    from scripts import backfill_monitoring

    _, factory, _ = context
    score(factory)
    act(factory, "high", Action(action="close", expected_version=2, reason="Review completed",
                                outcome="inconclusive"), Principal("alice", "analyst"))
    monkeypatch.setattr(backfill_monitoring, "database", lambda _: (factory.kw["bind"], factory))
    backfill_monitoring.main()
    backfill_monitoring.main()
    with factory() as session:
        assert session.scalar(select(func.count()).select_from(LabelReview)) == 1
        assert session.scalar(select(LabelReview)).data["status"] == "approved"
