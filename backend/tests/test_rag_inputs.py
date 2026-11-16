import asyncio
import json
from copy import deepcopy

import pytest

from evaluation.inputs import JUDGE_INPUT_VERSION, generation_sample, validate_cached_scores
from scripts.evaluate_rag import judge_rows, prepare_rejudge


def captured_row():
    evidence = {"transaction": {"amt": 100}, "risk": "high"}
    docs = [{"chunk_id": "a", "content": "Verify source records."}]
    plan = {"queries": [{"topic": "amount", "query": "Check the amount."}]}
    answer = {"summary": "Review needed.", "observations": [{"text": "High priority.",
              "evidence_paths": ["risk"]}], "checklist": [
                  {"action": "Verify source records.", "chunk_ids": ["a"]}],
              "limitations": ["No customer confirmation."]}
    return {"case_id": "case", "evidence": evidence, "brief": {
        **answer, "evidence_snapshot": deepcopy(evidence), "citations": docs,
        "retrieval_plan": plan, "system_instruction": "Write a sourced brief, no fraud conclusion.",
        "prompt": json.dumps({"EVIDENCE": evidence, "DOCUMENTS": docs,
                              "RETRIEVAL_PLAN": plan}),
        "raw_response": json.dumps(answer)}}


def test_sample_preserves_actual_task_response_and_separates_context():
    row = captured_row()
    # These labels must never become instructions to the evaluation judge.
    row["verification_requirements"] = {"hidden": "Demand an extra verification step."}
    row["offline_is_fraud"] = 1
    sample = generation_sample(row)
    task = json.loads(sample["user_input"])
    assert task == {"SYSTEM": row["brief"]["system_instruction"], "EVIDENCE": row["evidence"],
                    "TOPIC_QUERIES": row["brief"]["retrieval_plan"]["queries"]}
    assert sample["response"] == row["brief"]["raw_response"]
    assert "Demand an extra" not in sample["user_input"]
    assert "offline_is_fraud" not in sample["user_input"]
    assert "Verify source records." not in sample["user_input"]
    assert sample["retrieved_contexts"] == ["Verify source records."]


@pytest.mark.parametrize("field", ["evidence", "evidence_snapshot", "citations",
                                  "retrieval_plan", "summary", "raw_response"])
def test_reject_mismatch_between_generation_capture_and_evaluation(field):
    row = captured_row()
    if field == "evidence":
        row[field] = {"risk": "low"}
    elif field == "raw_response":
        del row["brief"][field]
    else:
        row["brief"][field] = "different"
    with pytest.raises(ValueError):
        generation_sample(row)


def test_cached_scores_require_identical_input_response_and_contexts():
    row = captured_row()
    sample = generation_sample(row)
    row.update(ragas={"faithfulness": {"value": 1}}, judge_user_input=sample["user_input"],
               judge_input_sha256=sample["sha256"])
    validate_cached_scores(row, sample)
    # Same task but a different actual answer cannot reuse the previous score.
    row["brief"]["summary"] = "Another summary."
    row["brief"]["raw_response"] = json.dumps({key: row["brief"][key] for key in (
        "summary", "observations", "checklist", "limitations")})
    with pytest.raises(ValueError, match="Cached scores"):
        validate_cached_scores(row, generation_sample(row))


def test_all_selected_topics_are_preserved_but_reranker_notes_are_not_questions():
    row = captured_row()
    plan = row["brief"]["retrieval_plan"]
    plan["queries"].append({"topic": "time", "query": "Verify time zone.", "evidence_paths": []})
    plan["reranker"] = {"selection_notes": "A quote from retrieved content."}
    payload = json.loads(row["brief"]["prompt"])
    payload["RETRIEVAL_PLAN"] = plan
    row["brief"]["prompt"] = json.dumps(payload)
    sample = generation_sample(row)
    assert json.loads(sample["user_input"])["TOPIC_QUERIES"] == plan["queries"]
    assert "A quote from retrieved content." not in sample["user_input"]


def test_compact_capture_keeps_queries_and_validates_against_full_audit():
    from app.copilot.prompt_context import GENERATION_PLAN_VERSION, generation_plan

    row = captured_row()
    plan = row["brief"]["retrieval_plan"]
    plan["queries"].append({"topic": "time", "query": "Check time zone.",
                            "evidence_paths": ["transaction.time"]})
    plan["queries"][0]["retrieved_chunk_ids"] = ["unused-candidate"]
    plan["reranker"] = {"selection_notes": "Internal audit"}
    plan["policy_query"] = {"retrieved_chunk_ids": ["policy-candidate"]}
    payload = json.loads(row["brief"]["prompt"])
    payload["RETRIEVAL_PLAN"] = generation_plan(plan)
    row["brief"]["prompt"] = json.dumps(payload)
    row["brief"]["generation_plan_version"] = GENERATION_PLAN_VERSION
    task = json.loads(generation_sample(row)["user_input"])
    assert len(task["TOPIC_QUERIES"]) == 2
    assert task["TOPIC_QUERIES"][1] == plan["queries"][1]
    assert "unused-candidate" not in row["brief"]["prompt"]
    assert "Internal audit" not in row["brief"]["prompt"]
    assert "policy-candidate" not in row["brief"]["prompt"]
    assert plan["queries"][0]["retrieved_chunk_ids"] == ["unused-candidate"]
    plan["queries"][1]["query"] = "Changed after capture"
    with pytest.raises(ValueError, match="differs"):
        generation_sample(row)


def test_metrics_receive_captured_task_answer_and_separate_contexts(tmp_path, monkeypatch):
    from types import SimpleNamespace

    from ragas.metrics import collections

    from evaluation import vertex_judge

    calls = {}

    def metric_class(name):
        class Metric:
            def __init__(self, **kwargs):
                if name == "response_relevancy":
                    assert kwargs["strictness"] == 3

            async def ascore(self, **kwargs):
                calls[name] = kwargs
                return SimpleNamespace(value=.5, reason="stubbed judge")

        return Metric

    for name, cls in (("faithfulness", "Faithfulness"), ("response_relevancy", "AnswerRelevancy"),
                      ("context_precision_without_reference", "ContextPrecisionWithoutReference"),
                      ("context_relevance", "ContextRelevance")):
        monkeypatch.setattr(collections, cls, metric_class(name))
    monkeypatch.setattr(vertex_judge, "VertexJudge", lambda *args: SimpleNamespace(usage=[]))
    monkeypatch.setattr(vertex_judge, "VertexEmbeddings", lambda: SimpleNamespace(text_count=0))
    row = captured_row()
    row["brief"]["generation_latency_ms"] = 1
    sample = generation_sample(row)
    report = {"identity": {"judge_input_version": JUDGE_INPUT_VERSION}, "cases": [row]}
    asyncio.run(judge_rows(report, tmp_path / "report.json"))
    assert set(calls) == set(row["ragas"])
    for name, kwargs in calls.items():
        assert kwargs["user_input"] == sample["user_input"]
        if name != "context_relevance":
            assert kwargs["response"] == row["brief"]["raw_response"]
        if name.startswith("context_"):
            assert kwargs["retrieved_contexts"] == sample["retrieved_contexts"]
    assert calls["faithfulness"]["retrieved_contexts"] == [
        "EVIDENCE: " + sample["evidence_context"], *sample["retrieved_contexts"]]
    assert row["judge_input_sha256"] == sample["sha256"]


def test_all_rows_are_validated_before_judge_is_created(tmp_path, monkeypatch):
    from evaluation import vertex_judge

    def forbidden(*args, **kwargs):
        pytest.fail("Judge must not be created before input validation")

    monkeypatch.setattr(vertex_judge, "VertexJudge", forbidden)
    first, second = captured_row(), captured_row()
    second["case_id"] = "second"
    del second["brief"]["raw_response"]
    report = {"identity": {"judge_input_version": JUDGE_INPUT_VERSION}, "cases": [first, second]}
    with pytest.raises(ValueError, match="regenerate"):
        asyncio.run(judge_rows(report, tmp_path / "out.json"))
    assert not (tmp_path / "out.json").exists()


def test_rejudge_rejects_old_briefs_instead_of_inventing_a_task(tmp_path):
    from app.core.config import settings

    row = captured_row()
    del row["brief"]["raw_response"]
    path = tmp_path / "old.json"
    path.write_text(json.dumps({"identity": {"embedding_model": settings().embedding_model},
                                "cases": [row]}))
    with pytest.raises(ValueError, match="regenerate"):
        prepare_rejudge(path, [{"case_id": "case", "evidence": row["evidence"]}])
