import json

import pytest
from app.cases.models import Case
from app.copilot import service
from app.copilot.knowledge import chunks
from app.copilot.models import BriefJob
from app.core.broker import consume_once
from app.core.db import Base, Inbox, Outbox
from app.core.events import Event
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker

from deploy.retry_failed_briefs import retry

EVIDENCE = {"transaction": {"amt": 950, "category": "shopping_net",
                          "trans_date_trans_time": "2020-06-22T02:00:00"},
            "score": .9, "risk": "high", "limitations": ["No history or customer confirmation"]}
DOCS = [{"chunk_id": "chunk-a", "document_id": "04_verification", "source": "playbook.md",
         "heading": "Xác minh", "content": "Yêu cầu xác minh, không tự xác nhận gian lận."}]


def valid_brief():
    return service.Brief(summary="Giao dịch cần chuyên viên xem xét.",
        observations=[{"text": "Mức ưu tiên cao theo kết quả scoring.", "evidence_paths": ["risk"]}],
        checklist=[{"action": "Đối chiếu dữ liệu nguồn.", "chunk_ids": ["chunk-a"]},
                   {"action": "Yêu cầu xác minh khách hàng.", "chunk_ids": ["chunk-a"]}],
        limitations=["Chưa có lịch sử tài khoản hoặc xác minh khách hàng."])


@pytest.mark.parametrize("change", ["citation", "field"])
def test_reject_unsupported_brief(change):
    brief = valid_brief()
    if change == "citation":
        brief.checklist[0].chunk_ids = ["fabricated"]
    else:
        brief.observations[0].evidence_paths = ["customer.history"]
    with pytest.raises(ValueError):
        service.validate_brief(brief, EVIDENCE, DOCS)


def test_playbook_chunks_are_deterministic_and_cover_all_documents():
    first = chunks("knowledge/playbook")
    assert first == chunks("knowledge/playbook")
    assert len({x["document_id"] for x in first}) == 6
    assert all(len(x["text"]) <= 1200 for x in first)
    assert sum(len(x["text"]) for x in first) > 15000


def test_brief_schema_limits_model_citations_to_retrieved_evidence():
    schema = service.schema_for(EVIDENCE, DOCS)
    observation = schema["properties"]["observations"]["items"]["properties"]
    checklist = schema["properties"]["checklist"]["items"]["properties"]
    assert observation["evidence_paths"]["items"]["enum"] == [
        "limitations", "risk", "score", "transaction.amt", "transaction.category",
        "transaction.trans_date_trans_time"]
    assert checklist["chunk_ids"]["items"]["enum"] == ["chunk-a"]
    assert "pattern" not in schema["properties"]["summary"]
    assert "pattern" not in observation["text"]
    assert "enum" not in service.BRIEF_SCHEMA["properties"]["checklist"]["items"][
        "properties"]["chunk_ids"]["items"]


def test_completed_brief_is_atomic_and_idempotent(tmp_path, monkeypatch):
    engine = create_engine(f"sqlite:///{tmp_path / 'briefs.db'}")
    Base.metadata.create_all(engine)
    factory = sessionmaker(engine, expire_on_commit=False)
    with factory.begin() as session:
        session.add(Case(id="tx", data={"brief_status": "pending"}))
    monkeypatch.setattr(service, "retrieve", lambda s, q, limit=6: ("index-version", DOCS))
    calls = []

    def provider(model, instructions, prompt, schema):
        calls.append(prompt)
        assert model == "gemini-3.5-flash-lite"
        assert "transaction_id" not in prompt
        assert schema["required"] == ["summary", "observations", "checklist", "limitations"]
        assert schema["properties"]["checklist"]["items"]["properties"]["chunk_ids"][
            "items"]["enum"] == ["chunk-a"]
        return valid_brief().model_dump_json(), {"input_tokens": 20, "output_tokens": 30}

    monkeypatch.setattr(service, "generate", provider)
    event = Event(event_type="brief.requested", transaction_id="tx", correlation_id="corr",
                  payload={"evidence": EVIDENCE})
    consume_once(factory, event, service.event_handler)
    consume_once(factory, event, service.event_handler)
    with factory() as session:
        result = session.get(BriefJob, event.event_id).data
        assert result["index_id"] == "index-version" and result["evidence_snapshot"] == EVIDENCE
        assert session.scalar(select(Outbox)).event["event_type"] == "brief.completed"
        assert session.get(Case, "tx").data["brief_status"] == "pending"
        assert session.get(Inbox, event.event_id) is not None
        assert json.loads(result["prompt"])["DOCUMENTS"] == DOCS
        from evaluation.inputs import generation_sample

        sample = generation_sample({"evidence": EVIDENCE, "brief": result})
        task = json.loads(sample["user_input"])
        assert task["SYSTEM"] == service.SYSTEM
        assert task["EVIDENCE"] == json.loads(calls[0])["EVIDENCE"]
        assert task["TOPIC_QUERIES"] == [{key: item[key] for key in (
            "topic", "query", "evidence_paths")} for item in json.loads(calls[0])[
                "RETRIEVAL_PLAN"]["queries"]]
        assert sample["response"] == valid_brief().model_dump_json()
        assert sample["retrieved_contexts"] == [DOCS[0]["content"]]
    assert len(calls) == 1


def test_provider_schema_requires_minimum_checklist_and_allows_empty_limitations():
    expected = service.Brief.model_json_schema()
    schema = service.schema_for(EVIDENCE, DOCS)
    assert schema["properties"]["checklist"]["minItems"] == (
        expected["properties"]["checklist"]["minItems"])
    assert schema["properties"]["limitations"].get("minItems", 0) == 0


def test_invalid_checklist_length_records_safe_failure_diagnostics(tmp_path, monkeypatch):
    engine = create_engine(f"sqlite:///{tmp_path / 'bounds.db'}")
    Base.metadata.create_all(engine)
    factory = sessionmaker(engine, expire_on_commit=False)
    invalid = valid_brief().model_dump()
    invalid["checklist"] = invalid["checklist"][:1]
    monkeypatch.setattr(service, "generate", lambda *args: (json.dumps(invalid), {}))
    event = Event(event_type="brief.requested", transaction_id="tx", correlation_id="corr",
                  payload={"evidence": EVIDENCE})
    with factory() as session, pytest.raises(ValueError) as error:
        service.event_handler(session, event, context_provider=lambda s, e: (
            "index", DOCS, {"queries": []}))
    with factory.begin() as session:
        service.failed(session, event, error.value)
    with factory() as session:
        failures = session.get(BriefJob, event.event_id).data["generation_validation_failures"]
    assert failures[0]["errors"] == [{"type": "too_short", "loc": ["checklist"]}]
    assert invalid["checklist"][0]["action"] not in json.dumps(failures)


@pytest.mark.parametrize("valid_on", [None, 2, 4])
def test_invalid_draft_repairs_up_to_three_times(tmp_path, monkeypatch, caplog, valid_on):
    engine = create_engine(f"sqlite:///{tmp_path / 'retry-draft.db'}")
    Base.metadata.create_all(engine)
    factory = sessionmaker(engine, expire_on_commit=False)
    monkeypatch.setattr(service, "retrieve", lambda s, q, limit=6: ("index", DOCS))
    calls = []

    def provider(model, instructions, prompt, schema):
        calls.append(json.loads(prompt))
        if len(calls) > 1:
            assert calls[-1]["REPAIR"]["reason"] == (
                "observations.0.evidence_paths: Brief cites a missing evidence field")
        brief = valid_brief()
        if valid_on is None or len(calls) < valid_on:
            brief.observations[0].evidence_paths = ["customer.history"]
        return brief.model_dump_json(), {}

    monkeypatch.setattr(service, "generate", provider)
    event = Event(event_type="brief.requested", transaction_id="tx", correlation_id="corr",
                  payload={"evidence": EVIDENCE})
    if valid_on is not None:
        consume_once(factory, event, service.event_handler)
    else:
        with pytest.raises(ValueError) as error:
            consume_once(factory, event, service.event_handler)
        consume_once(factory, event, lambda s, e: service.failed(s, e, error.value))
    with factory() as session:
        data = session.get(BriefJob, event.event_id).data
        assert len(data["generation_attempt_usage"]) == (valid_on or 4)
        assert data["generation_attempts"] == (valid_on or 4)
        assert len(data["generation_validation_failures"]) == (valid_on - 1 if valid_on else 4)
        if valid_on is None:
            assert data["status"] == "failed"
            assert data["error_reason"] == (
                "observations.0.evidence_paths: Brief cites a missing evidence field")
        else:
            assert data["summary"] == valid_brief().summary
    assert len(calls) == (valid_on or 4)
    assert event.event_id in caplog.text
    assert "Brief cites a missing evidence field" in caplog.text


def test_only_cited_sources_are_served_but_generation_context_is_preserved(tmp_path, monkeypatch):
    engine = create_engine(f"sqlite:///{tmp_path / 'sources.db'}")
    Base.metadata.create_all(engine)
    factory = sessionmaker(engine, expire_on_commit=False)
    documents = [*DOCS, {**DOCS[0], "chunk_id": "unused"}]
    result = valid_brief()
    result.limitations = []
    monkeypatch.setattr(service, "generate", lambda *args: (result.model_dump_json(), {}))
    event = Event(event_type="brief.requested", transaction_id="tx", correlation_id="corr",
                  payload={"evidence": EVIDENCE})
    with factory.begin() as session:
        service.event_handler(session, event, context_provider=lambda s, e: (
            "index", documents, {"queries": []}))
    with factory() as session:
        data = session.get(BriefJob, event.event_id).data
    assert data["citations"] == DOCS
    assert data["generation_documents"] == documents
    assert data["limitations"] == []
    from evaluation.inputs import generation_sample

    assert generation_sample({"evidence": EVIDENCE, "brief": data})["retrieved_contexts"] == [
        d["content"] for d in documents]


def test_failed_brief_can_be_requeued_with_original_evidence(tmp_path):
    engine = create_engine(f"sqlite:///{tmp_path / 'requeue.db'}")
    Base.metadata.create_all(engine)
    factory = sessionmaker(engine, expire_on_commit=False)
    event = Event(event_type="brief.requested", transaction_id="tx", correlation_id="corr",
                  payload={"evidence": EVIDENCE})
    with factory.begin() as session:
        session.add(Case(id="tx", data={"brief_status": "failed", "brief": {"error": "ValueError"}}))
        session.add(Outbox(id=event.event_id, event=event.model_dump(mode="json")))
    assert retry(factory, 10, dry_run=True) == 1
    assert retry(factory, 10) == 1
    with factory() as session:
        case = session.get(Case, "tx")
        requests = session.scalars(select(Outbox)).all()
        assert case.data["brief_status"] == "pending" and case.data["brief"] is None
        assert case.version == 2 and len(requests) == 2
        assert requests[-1].event["payload"] == event.model_dump(mode="json")["payload"]
    assert retry(factory, 10) == 0


@pytest.mark.parametrize("text", [
    "Giao dịch có điểm rủi ro cao ghi nhận sự thay đổi danh mục và lần đầu xuất hiện tại đơn vị chấp nhận thẻ.",
    "Giao dịch ghi nhận điểm rủi ro cao với sự thay đổi danh mục so với giao dịch trước và lần đầu xuất hiện tại đơn vị chấp nhận thẻ.",
])
def test_valid_merchant_first_use_is_not_retried_as_new_category(tmp_path, monkeypatch, text):
    from app.copilot.topics import SUPPORTED_FEATURE_VERSION

    engine = create_engine(f"sqlite:///{tmp_path / 'grounding.db'}")
    Base.metadata.create_all(engine)
    factory = sessionmaker(engine, expire_on_commit=False)
    evidence = {**EVIDENCE, "feature_version": SUPPORTED_FEATURE_VERSION,
                "features": {"has_history": 1, "merchant_first_use": 1,
                             "category_first_use": 0, "category_switch": 1}}
    calls = []

    def provider(model, instructions, prompt, schema):
        calls.append(instructions)
        result = valid_brief()
        result.summary = text
        return result.model_dump_json(), {}

    monkeypatch.setattr(service, "generate", provider)
    event = Event(event_type="brief.requested", transaction_id="tx", correlation_id="corr",
                  payload={"evidence": evidence})
    with factory.begin() as session:
        service.event_handler(session, event, context_provider=lambda s, e: (
            "index", DOCS, {"queries": [{"topic": "merchant_category"}]}))
    with factory() as session:
        data = session.get(BriefJob, event.event_id).data
    assert len(calls) == 1
    assert data["summary"] == text
    assert data["generation_attempts"] == 1
    assert data["generation_validation_failures"] == []


@pytest.mark.parametrize("text", [
    "Số tiền nguồn là 950; cần đối chiếu chứng từ.",
    "Số tiền là 999999.",
    "Đã xác nhận gian lận.",
    "Chưa có bằng chứng cho thấy khách hàng đã xác nhận.",
])
def test_factual_text_has_no_numeric_or_confirmation_filter(text):
    brief = valid_brief()
    brief.summary = text
    service.validate_brief(brief, EVIDENCE, DOCS)


def test_provider_failure_does_not_commit_success(tmp_path, monkeypatch):
    engine = create_engine(f"sqlite:///{tmp_path / 'failed.db'}")
    Base.metadata.create_all(engine)
    factory = sessionmaker(engine, expire_on_commit=False)
    with factory.begin() as session:
        session.add(Case(id="tx", data={"brief_status": "pending"}))
    monkeypatch.setattr(service, "retrieve", lambda s, q, limit=6: ("index", DOCS))

    def broken(*args):
        raise TimeoutError("Injected provider failure")

    monkeypatch.setattr(service, "generate", broken)
    event = Event(event_type="brief.requested", transaction_id="tx", correlation_id="corr",
                  payload={"evidence": EVIDENCE})
    with pytest.raises(TimeoutError):
        consume_once(factory, event, service.event_handler)
    with factory() as session:
        assert session.get(BriefJob, event.event_id) is None
    consume_once(factory, event, lambda s, e: service.failed(s, e, TimeoutError()))
    with factory() as session:
        assert session.scalar(select(Outbox)).event["event_type"] == "brief.failed"
        assert session.get(Case, "tx").data["brief_status"] == "pending"
        assert session.get(BriefJob, event.event_id).data["terminal_failure"]
