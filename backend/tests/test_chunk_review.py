import json
from copy import deepcopy

import pytest

from scripts.render_chunk_review import (
    DEFAULT_DATASET,
    DEFAULT_REVIEW,
    catalog_snapshot,
    materialize,
    validate,
)


@pytest.fixture
def review_inputs():
    review = json.loads(DEFAULT_REVIEW.read_text(encoding="utf-8"))
    raw = DEFAULT_DATASET.read_bytes()
    identity, catalog = catalog_snapshot("knowledge/playbook")
    return review, json.loads(raw), raw, identity, catalog


def test_authored_review_covers_frozen_cases_and_required_needs_with_real_chunks(review_inputs):
    review, dataset, raw, identity, catalog = review_inputs
    summary = validate(review, dataset, raw, identity, catalog)
    assert summary["cases"] == 31 and summary["catalog_chunks"] == 64
    assert summary["conditional_topic_cases"] == 5
    assert review["status"] == "assistant_review_pending_domain_expert"
    assert len({chunk["chunk_id"] for chunk in catalog}) == 64
    materialize(review)
    for case in review["cases"]:
        judged = {row["chunk_key"] for row in case["explicit_judgments"]}
        assert not judged.intersection(case["unjudged_chunk_keys"])
        assert len(judged) + len(case["unjudged_chunk_keys"]) == 64
        assert len(case["reference_chunk_ids"]) == len(case["reference_chunks"])
    assert "offline_is_fraud" not in json.dumps(review)


@pytest.mark.parametrize("newline", [b"\n", b"\r\n"])
def test_review_binding_accepts_linux_and_windows_checkouts(review_inputs, newline):
    review, dataset, raw, identity, catalog = review_inputs
    raw = raw.replace(b"\r\n", b"\n").replace(b"\n", newline)
    assert validate(review, dataset, raw, identity, catalog)["cases"] == 31


def test_review_rejects_changed_evidence_and_changed_playbook(review_inputs):
    review, dataset, raw, identity, catalog = review_inputs
    changed = deepcopy(dataset)
    changed["cases"][0]["evidence"]["transaction"]["amt"] += 1
    with pytest.raises(ValueError, match="Dataset changed"):
        validate(review, changed, json.dumps(changed).encode(), identity, catalog)
    changed_catalog = deepcopy(catalog)
    changed_catalog[0]["content"] = "New playbook text"
    with pytest.raises(ValueError, match="Playbook/chunks changed"):
        validate(review, dataset, raw, identity, changed_catalog)


def test_positive_labels_require_actual_source_excerpts(review_inputs):
    review, dataset, raw, identity, catalog = review_inputs
    changed = deepcopy(review)
    changed["chunk_support_quotes"]["C31"] = ["Fabricated source excerpt"]
    with pytest.raises(ValueError, match="does not occur"):
        validate(changed, dataset, raw, identity, catalog)


def test_review_rejects_excluded_reference_and_missing_topic_coverage(review_inputs):
    review, dataset, raw, identity, catalog = review_inputs
    changed = deepcopy(review)
    changed["cases"][0]["reference_chunks"][0] = "C41"  # explicitly excluded for case 1
    with pytest.raises(ValueError, match="unjudged/excluded"):
        validate(changed, dataset, raw, identity, catalog)
    changed = deepcopy(review)
    changed["cases"][0]["reference_chunks"] = ["C36", "C38", "C40"]
    with pytest.raises(ValueError, match="misses a required"):
        validate(changed, dataset, raw, identity, catalog)


def test_cold_start_and_category_only_questions_are_not_fabricated_anomaly_labels(review_inputs):
    review = review_inputs[0]
    cases = {case["case_id"]: case for case in review["cases"]}
    cold = cases["mltest-0dcbff12f59039f1"]
    assert cold["required_topics"] == ["general_review"]
    assert "C30" in cold["reference_chunks"] and "C44" in cold["excluded_examples"]
    category_only = cases["mltest-a6e0c279077b24f1"]
    assert category_only["required_topics"] == ["general_review"]
    assert [row["topic"] for row in category_only["conditional_topics"]] == ["amount"]
