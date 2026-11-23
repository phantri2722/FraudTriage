import json
from datetime import UTC, datetime

import pytest
from app.cases.service import event_handler as case_handler
from app.copilot import service
from app.copilot.models import BriefJob
from app.copilot.topics import (
    QUERIES,
    SUPPORTED_FEATURE_VERSION,
    TOPIC_VERSION,
    merge_documents,
    topic_plan,
)
from app.core.db import Base, Outbox
from app.core.events import Event
from app.scoring.service import handler as scoring_handler
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker


def evidence(**features):
    return {"processing": "scored", "feature_version": SUPPORTED_FEATURE_VERSION,
            "transaction": {"amt": 900, "category": "shopping_net"},
            "risk": "high", "score": .9,
            "features": features}


@pytest.mark.parametrize(("features", "topic"), [
    ({"txn_count_7d": 5, "amt_ratio_to_card_mean": 3, "amt_dev_from_card_mean": 100}, "amount"),
    ({"txn_count_1h": 5}, "frequency"),
    ({"txn_count_1h": 3, "secs_since_prev_txn": 300}, "frequency"),
    ({"dist_from_prev_txn_km": 100, "secs_since_prev_txn": 900}, "geography"),
    ({"dist_from_prev_txn_km": 100, "secs_since_prev_txn": 0}, "geography"),
])
def test_each_topic_can_be_selected(features, topic):
    plan = topic_plan(evidence(**features))
    assert [q["topic"] for q in plan["queries"]] == [topic]
    assert set(plan["queries"][0]["evidence_paths"]) == {f"features.{key}" for key in features}


def all_topics_evidence():
    return evidence(txn_count_7d=5, amt_ratio_to_card_mean=3, amt_dev_from_card_mean=100,
                    txn_count_1h=3, dist_from_prev_txn_km=100, secs_since_prev_txn=300)


def test_all_triggers_keep_all_three_eligible_topics():
    plan = topic_plan(all_topics_evidence())
    assert plan["eligible_topics"] == ["amount", "frequency", "geography"]
    assert [q["topic"] for q in plan["queries"]] == plan["eligible_topics"]
    assert len({q["query"] for q in plan["queries"]}) == 3


@pytest.mark.parametrize("count", [0, 4, None, "6", True, 5.5, float("nan")])
def test_insufficient_or_invalid_history_does_not_trigger_comparisons(count):
    plan = topic_plan(evidence(txn_count_7d=count, amt_ratio_to_card_mean=3,
                               amt_dev_from_card_mean=100))
    assert plan["queries"][0]["topic"] == "general_review"


@pytest.mark.parametrize("version", [SUPPORTED_FEATURE_VERSION, "catboost-causal-account-v2"])
def test_time_and_merchant_flags_do_not_select_topics(version):
    item = evidence(is_night=1, merchant_first_use=1, category_first_use=1,
                    has_history=1, trans_num_per_card=6)
    item["feature_version"] = version
    assert topic_plan(item)["queries"][0]["topic"] == "general_review"


@pytest.mark.parametrize("value", [None, "1", True, float("inf"), float("nan"), -1, 901])
def test_invalid_or_out_of_range_elapsed_does_not_block_other_topics(value):
    plan = topic_plan(evidence(txn_count_1h=5, dist_from_prev_txn_km=100,
                               secs_since_prev_txn=value))
    assert plan["eligible_topics"] == ["frequency"]


@pytest.mark.parametrize("version", [None, "baseline-amt-category-hour-v1", "future-v3"])
def test_unknown_feature_versions_fall_back_without_guessing(version):
    item = evidence(unusual_amount=1)
    item["feature_version"] = version
    assert topic_plan(item)["fallback_reason"] == "unsupported_or_missing_feature_version"


def test_unscored_and_missing_features_use_general_review():
    item = evidence(unusual_amount=1)
    item["processing"] = "unscored"
    assert topic_plan(item)["queries"][0]["topic"] == "general_review"
    assert topic_plan({"features": None})["queries"][0]["topic"] == "general_review"


def document(chunk, source):
    return {"chunk_id": chunk, "document_id": source, "source": f"{source}.md",
            "heading": "Review", "content": "Kiểm tra và xác minh dữ kiện."}


def test_merge_covers_topics_deduplicates_and_keeps_distinct_sections_from_same_source():
    rankings = [
        [document("a", "shared"), document("b", "shared"), document("c", "shared")],
        [document("a", "shared"), document("d", "frequency"), document("e", "frequency")],
        [document("f", "geo"), document("g", "geo"), document("h", "geo")],
    ]
    result = merge_documents(rankings)
    assert [d["chunk_id"] for d in result] == ["a", "f", "b", "d", "g", "c"]
    assert merge_documents([[], []]) == []


@pytest.mark.parametrize("switch_index", [False, True])
def test_multi_query_brief_audit_and_index_consistency(tmp_path, monkeypatch, switch_index):
    engine = create_engine(f"sqlite:///{tmp_path / 'topics.db'}")
    Base.metadata.create_all(engine)
    factory = sessionmaker(engine, expire_on_commit=False)
    item = all_topics_evidence()
    calls = []

    def retrieve(session, query, limit=6):
        calls.append(query)
        topic = next((t for t in QUERIES if query.startswith(QUERIES[t])), "policy")
        index = "changed" if switch_index and len(calls) > 1 else "index"
        return index, [document(topic, topic), document("shared", "common")]

    def generate(model, instructions, prompt, schema):
        data = json.loads(prompt)
        assert data["EVIDENCE"] == item
        assert len(data["RETRIEVAL_PLAN"]["queries"]) == 3
        ids = [d["chunk_id"] for d in data["DOCUMENTS"]]
        assert len(ids) == len(set(ids)) == 5
        brief = service.Brief(
            summary="Giao dịch cần kiểm tra.",
            observations=[{"text": "Mức ưu tiên cao.", "evidence_paths": ["risk"]}],
            checklist=[{"action": "Đối chiếu nguồn.", "chunk_ids": [ids[0]]},
                       {"action": "Yêu cầu xác minh.", "chunk_ids": [ids[1]]}],
            limitations=["Chưa có xác minh khách hàng."])
        return brief.model_dump_json(), {}

    monkeypatch.setattr(service, "retrieve", retrieve)
    monkeypatch.setattr(service, "generate", generate)
    event = Event(event_type="brief.requested", transaction_id="tx", correlation_id="corr",
                  payload={"evidence": item})
    if switch_index:
        with pytest.raises(RuntimeError, match="index changed"):
            with factory.begin() as session:
                service.event_handler(session, event)
        with factory() as session:
            assert session.get(BriefJob, event.event_id) is None
    else:
        with factory.begin() as session:
            service.event_handler(session, event)
        with factory() as session:
            result = session.get(BriefJob, event.event_id).data
            assert len(calls) == 4
            assert result["retrieval_plan"]["version"] == TOPIC_VERSION
            assert result["retrieval_plan"]["retrieval_version"] == "hybrid-bm25-vector-reciprocal-rank-v5"
            assert result["retrieval_plan"]["retrieval_config"]["bm25_weight"] == .2
            assert result["retrieval_plan"]["retrieval_config"]["rrf_k"] == 0
            assert result["retrieval_plan"]["reranker"]["status"] == "insufficient_candidates"
            assert result["index_id"] == "index"
            assert result["evidence_snapshot"] == item


def test_feature_version_reaches_topic_selection_through_service_events(tmp_path):
    engine = create_engine(f"sqlite:///{tmp_path / 'events.db'}")
    Base.metadata.create_all(engine)
    factory = sessionmaker(engine, expire_on_commit=False)
    item = evidence(txn_count_7d=5, amt_ratio_to_card_mean=3, amt_dev_from_card_mean=100)

    class Predictor:
        version = "model-test"
        routing_version = "routing-test"
        feature_version = SUPPORTED_FEATURE_VERSION
        thresholds = [.2, .8]

        def predict(self, transaction):
            return .9, item["features"]

    event = Event(event_type="transaction.accepted", transaction_id="tx", correlation_id="corr",
                  payload={"transaction": item["transaction"],
                           "accepted_at": datetime.now(UTC).isoformat()})
    with factory.begin() as session:
        scoring_handler(Predictor())(session, event)
    with factory.begin() as session:
        scored = Event.model_validate(session.scalar(select(Outbox)).event)
        case_handler(session, scored)
    with factory() as session:
        events = [row.event for row in session.scalars(select(Outbox))]
        requested = next(e for e in events if e["event_type"] == "brief.requested")
        snapshot = requested["payload"]["evidence"]
        assert snapshot["feature_version"] == SUPPORTED_FEATURE_VERSION
        assert snapshot["features"] == item["features"]
        assert "limitations" not in snapshot
        assert topic_plan(snapshot)["queries"][0]["topic"] == "amount"
