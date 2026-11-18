import json
from pathlib import Path

import pytest

from scripts.compare_brief_evaluation import compare
from scripts.evaluate_rag import (
    METRICS,
    extend_metric_results,
    frozen_context_provider,
    reuse_completed,
    summarize,
)


def test_compare_shared_frozen_source_still_requires_identical_contexts(tmp_path):
    identity = {"prompt_version": "guarded", "index_id": "same",
                "frozen_context_source": {"path": "baseline.json", "sha256": "same-source"}}
    row = {"case_id": "case", "evidence": {"risk": "high"}, "brief": {
        "citations": [{"chunk_id": "a", "content": "source"}],
        "retrieval_plan": {"selected_chunk_ids": ["a"]}, "generation_attempts": 1},
        "ragas": {key: {"value": .9} for key in METRICS}}
    before, after = tmp_path / "before.json", tmp_path / "after.json"
    before.write_text(json.dumps({"identity": identity, "cases": [row]}), encoding="utf-8")
    candidate = {"identity": {**identity, "prompt_version": "concise"}, "cases": [row]}
    after.write_text(json.dumps(candidate), encoding="utf-8")
    assert compare(before, after)["metrics"]["faithfulness"]["delta"] == 0
    row["brief"]["citations"][0]["content"] = "changed"
    after.write_text(json.dumps(candidate), encoding="utf-8")
    with pytest.raises(ValueError, match="retrieval changed"):
        compare(before, after)
    candidate["identity"]["frozen_context_source"] = {"sha256": "other-source"}
    after.write_text(json.dumps(candidate), encoding="utf-8")
    with pytest.raises(ValueError, match="source hash differs"):
        compare(before, after)


def test_frozen_dataset_has_unique_cases_without_reference_or_fraud_leakage():
    path = Path(__file__).resolve().parents[2] / "evaluation/datasets/real_test_31.json"
    dataset = json.loads(path.read_text(encoding="utf-8"))
    assert len(dataset["cases"]) == len({c["case_id"] for c in dataset["cases"]}) == 31
    for case in dataset["cases"]:
        assert not {"reference", "relevant_chunk_ids", "expected_topics", "split"}.intersection(case)
        assert "is_fraud" not in json.dumps(case["evidence"])


def test_reuse_requires_identical_pipeline_and_case_inputs(tmp_path):
    path = tmp_path / "previous.json"
    case = {"case_id": "selected", "evidence": {"risk": "high"}, "reference": "check"}
    identity = {"dataset_version": "new", "dataset_sha256": "new-hash", "prompt_version": "v1"}
    old = {**case, "split": "old-split", "brief": {"summary": "completed"}, "retrieval": {}}
    path.write_text(json.dumps({"identity": {**identity, "dataset_version": "old"},
                                "cases": [old, {**old, "case_id": "not-selected"}]}))
    rows = reuse_completed(path, identity, [case])
    assert len(rows) == 1 and rows[0]["brief"] == old["brief"]
    assert "split" not in rows[0]
    with pytest.raises(ValueError, match="evidence differs"):
        reuse_completed(path, identity, [{**case, "evidence": {"risk": "low"}}])
    with pytest.raises(ValueError, match="pipeline identity"):
        reuse_completed(path, {**identity, "prompt_version": "v2"}, [case])


def test_extending_metrics_preserves_existing_scores_but_not_completion(tmp_path):
    case = {"case_id": "case", "evidence": {"risk": "high"}}
    identity = {"dataset_sha256": "same", "topic_version": "v3",
                "metrics": ["faithfulness", "response_relevancy", "context_relevance"]}
    previous = {"identity": {**identity, "metrics": identity["metrics"][:2]},
                "cases": [{**case, "brief": {"summary": "same answer"}, "ragas": {
                    "faithfulness": {"value": .9}, "response_relevancy": {"value": .7}}}]}
    path = tmp_path / "previous.json"
    path.write_text(json.dumps(previous))
    rows = extend_metric_results(path, identity, [case])
    assert "ragas" not in rows[0]
    assert rows[0]["ragas_partial"] == previous["cases"][0]["ragas"]
    assert rows[0]["brief"] == previous["cases"][0]["brief"]
    with pytest.raises(ValueError, match="topic_version"):
        extend_metric_results(path, {**identity, "topic_version": "v4"}, [case])
    with pytest.raises(ValueError, match="different input"):
        extend_metric_results(path, identity, [{**case, "evidence": {"risk": "low"}}])


def test_frozen_contexts_allow_prompt_change_but_reject_changed_evidence(tmp_path):
    case = {"case_id": "case", "evidence": {"risk": "high"}}
    identity = {"index_id": "index", "prompt_version": "v4", "topic_version": "v3"}
    doc = {"chunk_id": "a", "content": "original"}
    path = tmp_path / "baseline.json"
    path.write_text(json.dumps({"identity": {**identity, "prompt_version": "v3"}, "cases": [
        {**case, "brief": {"index_id": "index", "citations": [doc],
                          "retrieval_plan": {"selected_chunk_ids": ["a"]}}}]}))
    provide = frozen_context_provider(path, identity, [case])
    first = provide(None, case["evidence"])
    first[1][0]["content"] = "mutated"
    assert provide(None, case["evidence"])[1] == [doc]
    with pytest.raises(ValueError, match="evidence differs"):
        frozen_context_provider(path, identity, [{**case, "evidence": {"risk": "low"}}])
    with pytest.raises(ValueError, match="topic_version"):
        frozen_context_provider(path, {**identity, "topic_version": "new"}, [case])


def test_summary_contains_only_requested_metrics():
    report = {"cases": [{"brief": {"generation_latency_ms": 1},
                         "retrieval": {"precision_at_6": .5, "recall_at_6": .6,
                                       "recall_at_6_ceiling": 1.0},
                         "ragas": {"faithfulness": {"value": 1.0},
                                   "response_relevancy": {"value": .8}}}]}
    summarize(report)
    assert report["summary"]["ragas_response_relevancy"] == .8
    assert "checklist_source_coverage_at_6" not in report["summary"]
    assert "ragas_context_recall" not in report["summary"]
    assert "precision_at_6" not in report["summary"]
    assert "recall_at_6" not in report["summary"]
    assert report["summary"]["ragas_context_precision_without_reference"] is None
    assert report["summary"]["ragas_context_relevance"] is None
    assert report["summary"]["ragas_completed"] == 0


def test_question_regeneration_embedding_adapter_uses_configured_provider(monkeypatch):
    import asyncio

    from evaluation import vertex_judge

    monkeypatch.setattr(vertex_judge, "embed", lambda texts: [[1., float(len(t))] for t in texts])
    adapter = vertex_judge.VertexEmbeddings()
    assert asyncio.run(adapter.aembed_text("abc")) == [1., 3.]
    assert asyncio.run(adapter.aembed_texts(["a", "ab"])) == [[1., 1.], [1., 2.]]
    assert adapter.text_count == 3
