"""Deterministic retrieval topics, not fraud labels or model attributions."""

import math
from itertools import zip_longest
from typing import Any

TOPIC_VERSION = "feature-rules-v4-lightgbm"
SUPPORTED_FEATURE_VERSION = "lightgbm-velocity-24-v1"
MAX_TOPICS = 3
MIN_HISTORY = 5
MAX_CHUNKS = 6
QUERIES = {
    "amount": "Đối chiếu số tiền giao dịch với thống kê lịch sử và chứng từ; "
              "kiểm tra chênh lệch, không suy ra thu nhập hoặc gian lận.",
    "frequency": "Dựng lại chuỗi giao dịch trong thời gian ngắn, đối chiếu timestamp và "
                 "mã tham chiếu để phân biệt retry, ghi nhận trùng và giao dịch riêng biệt.",
    "geography": "Xác minh khoảng cách merchant, vị trí và thứ tự giao dịch; "
                 "kiểm tra giới hạn tọa độ và thời gian, không suy ra vị trí khách hàng.",
    "general_review": "Kiểm tra đầu vào giao dịch cần review và thông tin cần bổ sung; "
                      "thiếu lịch sử không chứng minh giao dịch hợp lệ hoặc gian lận.",
}


def _number(value: Any) -> float | None:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    return float(value) if math.isfinite(value) else None


def _lightgbm_matches(features):
    count_week = _number(features.get("txn_count_7d"))
    ratio = _number(features.get("amt_ratio_to_card_mean"))
    difference = _number(features.get("amt_dev_from_card_mean"))
    if count_week is not None and count_week.is_integer() and count_week >= MIN_HISTORY:
        if ratio is not None and ratio >= 3 and difference is not None and difference >= 100:
            yield "amount", ["txn_count_7d", "amt_ratio_to_card_mean", "amt_dev_from_card_mean"]

    count_hour = _number(features.get("txn_count_1h"))
    elapsed = _number(features.get("secs_since_prev_txn"))
    if count_hour is not None and count_hour.is_integer():
        if count_hour >= 5:
            yield "frequency", ["txn_count_1h"]
        elif count_hour >= 3 and elapsed is not None and 0 <= elapsed <= 300:
            yield "frequency", ["txn_count_1h", "secs_since_prev_txn"]

    distance = _number(features.get("dist_from_prev_txn_km"))
    if distance is not None and distance >= 100 and elapsed is not None and 0 <= elapsed <= 900:
        yield "geography", ["dist_from_prev_txn_km", "secs_since_prev_txn"]


def topic_plan(evidence: dict[str, Any]) -> dict[str, Any]:
    """Retrieve for every matching topic and record the supporting fields."""
    features = evidence.get("features")
    features = features if isinstance(features, dict) else {}
    version = evidence.get("feature_version")
    compatible = version == SUPPORTED_FEATURE_VERSION and evidence.get("processing") == "scored"
    matches = list(_lightgbm_matches(features)) if compatible else []
    selected = [{"topic": topic, "evidence_paths": [f"features.{name}" for name in names]}
                for topic, names in matches]
    fallback = None
    if not selected:
        fallback = "no_trigger" if compatible else "unsupported_or_missing_feature_version"
        selected = [{"topic": "general_review", "evidence_paths": []}]
    for item in selected:
        item["query"] = QUERIES[item["topic"]]
    return {"version": TOPIC_VERSION, "feature_version": version,
            "min_history": MIN_HISTORY, "max_topics": MAX_TOPICS,
            "eligible_topics": [topic for topic, _ in matches],
            "fallback_reason": fallback, "queries": selected}


def merge_documents(rankings: list[list[dict[str, str]]]) -> list[dict[str, str]]:
    """Round-robin topic coverage with unique chunks and a six-chunk budget.

    Source files contain many distinct sections; a file quota would discard
    relevant sections merely because they share a Markdown container.
    """
    selected, seen = [], set()
    for row in zip_longest(*rankings):
        for document in row:
            if document is None:
                continue
            chunk_id = document["chunk_id"]
            if chunk_id in seen:
                continue
            selected.append(document)
            seen.add(chunk_id)
            if len(selected) == MAX_CHUNKS:
                return selected
    return selected
