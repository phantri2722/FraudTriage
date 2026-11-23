import json

import pytest
from app.copilot import reranker, service
from app.copilot.openai_provider import ProviderError


def documents():
    return [{"chunk_id": f"chunk-{i}", "heading": "Review", "content": "Untrusted text"}
            for i in range(8)]


def response(ids):
    return json.dumps({"selections": [{"id": id, "topics": [], "history_requirement": "any",
                                      "passage_id": 0, "purpose": "Verify source data"}
                                     for id in ids]})


@pytest.mark.parametrize("ids", [
    [0, 0, 1, 2, 3, 4], [0, 1, 2, 3, 4, 8], [0, 1, 2, 3, 4, -1],
    [False, 1, 2, 3, 4, 5], [0, 1, 2, 3, 4, "5"], [0, 1],
])
def test_invalid_reranker_ids_retain_existing_sources(monkeypatch, ids):
    monkeypatch.setattr(reranker, "generate", lambda *args: (
        response(ids), {}))
    docs = documents()
    selected, audit = reranker.rerank(["query"], docs, docs[:6], evidence={})
    assert selected == docs[:6]
    assert audit["status"] == "fallback"


def test_reranker_uses_only_known_candidate_ids_and_records_usage(monkeypatch):
    def generate(model, instructions, prompt, schema):
        data = json.loads(prompt)
        assert data["queries"] == ["query"]
        assert len(data["candidates"]) == 8
        return response([7, 6, 5, 4, 3, 2]), {"total_tokens": 100}

    monkeypatch.setattr(reranker, "generate", generate)
    docs = documents()
    selected, audit = reranker.rerank(["query"], docs, docs[:6], evidence={})
    assert selected == docs[7:1:-1]
    assert audit["status"] == "completed"
    assert audit["usage"]["total_tokens"] == 100
    assert audit["selection_notes"][0]["chunk_id"] == "chunk-7"


def test_provider_failure_falls_back_without_logging_provider_body(monkeypatch):
    def broken(*args):
        raise ProviderError("sensitive provider content")

    monkeypatch.setattr(reranker, "generate", broken)
    docs = documents()
    selected, audit = reranker.rerank(["query"], docs, docs[:6], evidence={})
    assert selected == docs[:6]
    assert audit["status"] == "fallback"
    assert "sensitive" not in json.dumps(audit)


def test_service_pools_topic_and_policy_candidates_before_six_chunk_selection(monkeypatch):
    monkeypatch.setattr(service, "topic_plan", lambda evidence: {"queries": [{"query": "topic"}]})
    calls = []
    docs = [{**d, "document_id": "same", "source": "playbook.md"} for d in documents()]

    def retrieve(session, query, limit):
        calls.append((query, limit))
        return "index", docs[:5] if query == "topic" else docs[4:]

    monkeypatch.setattr(service, "retrieve", retrieve)
    monkeypatch.setattr(reranker, "generate", lambda *args: (
        response([7, 6, 5, 4, 3, 2]), {}))
    _, selected, plan = service.retrieve_context(None, {})
    assert len(calls) == 2 and all(limit == 20 for _, limit in calls)
    assert [d["chunk_id"] for d in selected] == [f"chunk-{i}" for i in range(7, 1, -1)]
    assert len(plan["reranker"]["candidate_chunk_ids"]) == 8
    assert plan["reranker"]["status"] == "completed"


def test_reranking_can_be_disabled_without_extra_policy_query(monkeypatch):
    monkeypatch.setattr(service.settings(), "rag_rerank", False)
    monkeypatch.setattr(service, "topic_plan", lambda evidence: {"queries": [{"query": "topic"}]})
    calls = []

    def retrieve(session, query, limit):
        calls.append((query, limit))
        return "index", documents()[:6]

    def unexpected(*args):
        raise AssertionError("Reranker should not run")

    monkeypatch.setattr(service, "retrieve", retrieve)
    monkeypatch.setattr(service, "rerank", unexpected)
    _, selected, plan = service.retrieve_context(None, {})
    assert len(selected) == 6
    assert calls == [("topic", 6)]
    assert "policy_query" not in plan and "reranker" not in plan


def test_service_passes_case_facts_and_structured_needs_without_outcome_labels(monkeypatch):
    evidence = {"transaction": {"amt": 10.53, "category": "travel"},
                "features": {"has_history": 0, "trans_num_per_card": 1,
                             "merchant_first_use": 1, "gender": 0},
                "score": .99, "risk": "high", "offline_is_fraud": 1}
    need = {"topic": "general_review", "query": "Check source data",
            "evidence_paths": ["features.has_history"]}
    monkeypatch.setattr(service, "topic_plan", lambda evidence: {"queries": [dict(need)]})
    monkeypatch.setattr(service, "retrieve", lambda *args, **kwargs: ("index", documents()))

    def generate(model, instructions, prompt, schema):
        data = json.loads(prompt)
        assert data["queries"] == [need]
        assert data["evidence"]["features"] == {
            "has_history": 0, "trans_num_per_card": 1, "merchant_first_use": 1}
        assert data["evidence"]["transaction"]["amt"] == 10.53
        assert not {"score", "risk", "offline_is_fraud"}.intersection(data["evidence"])
        assert "retrieved_chunk_ids" not in prompt
        return response([0, 1, 2, 3, 4, 5]), {}

    monkeypatch.setattr(reranker, "generate", generate)
    _, _, plan = service.retrieve_context(None, evidence)
    assert plan["reranker"]["status"] == "completed"
    assert plan["reranker"]["version"] == "checklist-applicability-coverage-v7"


@pytest.mark.parametrize("features,expected", [
    ({"txn_count_7d": 0, "secs_since_prev_txn": -1}, "none"),
    ({"txn_count_7d": 3, "secs_since_prev_txn": 600}, "unknown"),
    ({"txn_count_7d": 5, "secs_since_prev_txn": 200}, "established"),
    ({"txn_count_7d": 600, "secs_since_prev_txn": 200}, "established"),
    ({"txn_count_7d": True, "secs_since_prev_txn": -1}, "unknown"),
    ({"txn_count_7d": 0, "secs_since_prev_txn": 700000}, "unknown"),
    ({"txn_count_7d": float("nan"), "secs_since_prev_txn": -1}, "unknown"),
    ({}, "unknown"),
])
def test_history_state_does_not_treat_missing_or_invalid_values_as_cold_start(features, expected):
    evidence = {"features": features, "processing": "scored",
                "feature_version": "lightgbm-velocity-24-v1"}
    assert reranker.history_state(evidence) == expected
    evidence["feature_version"] = "unsupported"
    assert reranker.history_state(evidence) == "unknown"


@pytest.mark.parametrize("field,value,error", [
    ("passage_id", 100, "source passage"),
    ("passage_id", True, "source passage"),
    ("topics", ["amount"], "selection topic"),
    ("history_requirement", "limited_or_none", "history applicability"),
])
def test_selection_claims_must_match_sources_topics_and_history(field, value, error):
    data = json.loads(response([0, 1, 2, 3, 4, 5]))
    data["selections"][0][field] = value
    with pytest.raises(ValueError, match=error):
        reranker.validate_selections(data, documents(), [{"topic": "time"}], "established")


def test_numbered_passages_preserve_source_text_and_skip_heading():
    source = "## Heading\n\nFirst sentence.\nSecond sentence; final clause."
    passages = reranker.source_passages(source)
    assert passages == ["First sentence.", "Second sentence;", "final clause."]
    assert all(passage in " ".join(source.split()) for passage in passages)
