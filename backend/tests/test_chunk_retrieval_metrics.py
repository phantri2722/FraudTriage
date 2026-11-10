from copy import deepcopy

import pytest

from scripts.score_chunk_retrieval import add_judgments, digest, score


@pytest.fixture
def inputs():
    review = {"source_binding": {"reference_index_id": "index"},
              "chunk_catalog": [{"key": str(i), "chunk_id": str(i)} for i in range(8)],
              "cases": [{"case_id": "case", "evidence_sha256": digest({"amt": 10}),
                         "explicit_judgments": [
                             {"chunk_key": "0", "chunk_id": "0", "grade": 2},
                             {"chunk_key": "6", "chunk_id": "6", "grade": 2},
                             {"chunk_key": "1", "chunk_id": "1", "grade": 0}],
                         "checks": [{"topic": "amount", "need": "Check amount",
                                     "acceptable_chunks": ["0", "7"]},
                                    {"topic": "time", "need": "Check time",
                                     "acceptable_chunks": ["6"]}]}]}
    report = {"identity": {"index_id": "index"}, "cases": [
        {"case_id": "case", "evidence": {"amt": 10},
         "retrieval_plan": {"selected_chunk_ids": [str(i) for i in range(6)],
                            "reranker": {"candidate_chunk_ids": [str(i) for i in range(8)]}},
         "retrieved_documents": [{"chunk_id": str(i)} for i in range(6)]}]}
    return review, report


def test_unknown_is_not_negative_and_alternatives_do_not_inflate_need_denominator(inputs):
    result = score(*inputs)
    row = result["cases"][0]
    assert row["precision_lower"] == 1 / 6
    assert row["precision_upper"] == 5 / 6
    assert row["negative_hits"] == 1 and row["unjudged_hits"] == 4
    assert row["recall_on_annotated_positives"] == .5
    assert row["need_coverage"] == .5 and not row["all_needs_covered"]
    assert result["counts"]["total_needs"] == 2


def test_metrics_reject_different_evidence_or_duplicate_selections(inputs):
    review, report = inputs
    changed = deepcopy(report)
    changed["cases"][0]["evidence"]["amt"] = 20
    with pytest.raises(ValueError, match="evidence differs"):
        score(review, changed)
    changed = deepcopy(report)
    changed["cases"][0]["retrieval_plan"]["selected_chunk_ids"][1] = "0"
    with pytest.raises(ValueError, match="six unique"):
        score(review, changed)


def test_additional_review_preserves_base_and_requires_source_supported_direct_alternatives(inputs):
    review, report = inputs
    review["chunk_catalog"][7]["content"] = "Verify the amount against the source receipt."
    extra = {"cases": [{"case_id": "case", "evidence_sha256": digest({"amt": 10}),
                       "judgments": [{"chunk_key": "7", "grade": 2, "topics": ["amount"],
                                      "reason": "An alternative amount verification source",
                                      "support_quotes": ["Verify the amount"]}]}]}
    original = deepcopy(review)
    merged = add_judgments(review, extra)
    assert review == original
    assert len(merged["cases"][0]["explicit_judgments"]) == 4
    changed = deepcopy(extra)
    changed["cases"][0]["judgments"][0]["support_quotes"] = ["Fabricated excerpt"]
    with pytest.raises(ValueError, match="real excerpt"):
        add_judgments(review, changed)
    changed = deepcopy(extra)
    changed["cases"][0]["judgments"][0]["chunk_key"] = "0"
    with pytest.raises(ValueError, match="overwrites"):
        add_judgments(review, changed)


def test_pooled_review_judges_all_returned_chunks_in_both_runs_without_changing_original_needs():
    import json
    from pathlib import Path

    base = json.loads(Path("evaluation/annotations/real_test_31_chunk_review_v1.json").read_text(encoding="utf-8"))
    extra = json.loads(Path("evaluation/annotations/real_test_31_pooled_returned_review_v1.json").read_text(encoding="utf-8"))
    review = add_judgments(base, extra)
    for before, after in zip(base["cases"], review["cases"], strict=True):
        assert [(c["topic"], c["need"]) for c in before["checks"]] == [
            (c["topic"], c["need"]) for c in after["checks"]]
    for name in ("rag_bm25_retrieval_validation", "rag_evidence_reranker_validation"):
        path = Path("reports") / (name + ".json")
        # Reports are local experiment artifacts and may be excluded from a clean checkout.
        if not path.exists():
            continue
        result = score(review, json.loads(path.read_text(encoding="utf-8")))
        assert result["counts"]["unjudged_hits"] == 0
