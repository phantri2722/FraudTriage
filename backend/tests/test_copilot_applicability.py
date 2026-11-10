import json

from app.copilot import reranker
from app.copilot.applicability import COLD_START, TOPIC_SCOPES, exclusion_reason

from scripts.render_chunk_review import catalog_snapshot


def test_scope_metadata_matches_real_playbook_sections():
    _, catalog = catalog_snapshot("knowledge/playbook")
    actual = {(c["source"].rsplit("/", 1)[-1], c["heading"]) for c in catalog}
    assert set(TOPIC_SCOPES) <= actual and COLD_START in actual


def test_specific_sections_need_a_matching_topic_but_general_verification_stays_available():
    doc = {"source": "knowledge/playbook/04_verification.md",
           "heading": "Lập yêu cầu xác minh thời điểm và vị trí"}
    assert exclusion_reason(doc, {"time"}, "established") is None
    assert exclusion_reason(doc, {"geography"}, "established") is None
    assert exclusion_reason(doc, {"frequency"}, "established") == "outside_requested_topics"
    doc["heading"] = "Đối chiếu thông tin giao dịch"
    assert exclusion_reason(doc, {"general_review"}, "established") is None


def test_cold_start_and_generation_instructions_are_filtered_by_explicit_scope():
    doc = {"source": COLD_START[0], "heading": COLD_START[1]}
    assert exclusion_reason(doc, {"general_review"}, "none") is None
    assert exclusion_reason(doc, {"general_review"}, "limited") is None
    for state in ("unknown", "established"):
        assert exclusion_reason(doc, {"general_review"}, state) == "history_condition_not_supported"
    assert exclusion_reason({"source": "06_brief.md"}, {"time"}, "none") == "generation_instructions"


def test_model_cannot_restore_a_blocked_chunk_by_claiming_it_applies_and_fallback_is_filtered(monkeypatch):
    docs = [{"chunk_id": f"chunk-{i}", "heading": "Review", "content": "Check source facts."}
            for i in range(8)]
    docs[0].update(source=COLD_START[0], heading=COLD_START[1])

    def generate(model, instructions, prompt, schema):
        candidates = json.loads(prompt)["candidates"]
        assert [c["id"] for c in candidates] == list(range(1, 8))
        return json.dumps({"selections": [
            {"id": i, "topics": [], "history_requirement": "any", "passage_id": 0,
             "purpose": "Check the source"} for i in range(6)]}), {}

    monkeypatch.setattr(reranker, "generate", generate)
    selected, audit = reranker.rerank([{"topic": "general_review"}], docs, docs[:6], evidence={})
    assert [d["chunk_id"] for d in selected] == [f"chunk-{i}" for i in range(1, 7)]
    assert audit["status"] == "fallback"
    assert audit["validation_error"] == "Invalid candidate IDs"
    assert audit["excluded_candidates"] == [
        {"chunk_id": "chunk-0", "reason": "history_condition_not_supported"}]


def test_fewer_than_six_applicable_sources_are_not_padded_with_inapplicable_chunks():
    docs = [{"chunk_id": "business", "heading": "Review", "content": "Check source facts."},
            {"chunk_id": "format", "source": "06_brief.md", "content": "Write a brief."}]
    selected, audit = reranker.rerank([], docs, docs, evidence={})
    assert [d["chunk_id"] for d in selected] == ["business"]
    assert audit["selected_chunk_ids"] == ["business"]


def test_coverage_repair_preserves_existing_needs_and_unique_six_chunk_budget():
    docs = [{"chunk_id": f"generic-{i}", "content": "General verification."} for i in range(6)]
    docs[0].update(source="02_signals.md", heading="Kiểm tra thời điểm")
    frequency = {"chunk_id": "frequency", "source": "04_verification.md",
                 "heading": "Lập yêu cầu đối soát giao dịch liên tiếp", "content": "Verify references."}
    merchant = {"chunk_id": "merchant", "source": "04_verification.md",
                "heading": "Lập yêu cầu xác minh merchant và danh mục", "content": "Verify merchant."}
    audit = {}
    queries = [{"topic": topic} for topic in ("time", "frequency", "merchant_category")]
    selected = reranker.repair_coverage(queries, [*docs, frequency, merchant], docs, audit, "established")
    ids = [d["chunk_id"] for d in selected]
    assert len(ids) == len(set(ids)) == 6
    assert {"generic-0", "frequency", "merchant"} <= set(ids)
    assert audit["uncovered_scope_topics"] == []
    assert len(audit["coverage_repairs"]) == 2


def test_cold_start_does_not_replace_source_reconciliation_for_general_review():
    cold = {"chunk_id": "cold", "source": COLD_START[0], "heading": COLD_START[1],
            "content": "Check observed history and defaults."}
    source = {"chunk_id": "source", "source": "04_verification.md",
              "heading": "Đối chiếu thông tin giao dịch", "content": "Check source documents."}
    selected = [cold, *[{"chunk_id": f"generic-{i}", "content": "General limits."} for i in range(5)]]
    audit = {}
    result = reranker.repair_coverage([{"topic": "general_review"}],
                                      [*selected, source], selected, audit, "none")
    assert {"cold", "source"} <= {d["chunk_id"] for d in result}
    assert audit["uncovered_scope_topics"] == []


def test_missing_source_is_audited_instead_of_inventing_coverage():
    docs = [{"chunk_id": "generic", "content": "General limits."}]
    audit = {}
    assert reranker.repair_coverage([{"topic": "amount"}], docs, docs, audit, "established") == docs
    assert audit["uncovered_scope_topics"] == ["amount"]
