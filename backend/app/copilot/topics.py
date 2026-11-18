"""Deterministic retrieval topics, not fraud labels or model attributions."""

import math
from itertools import zip_longest
from typing import Any

TOPIC_VERSION = "feature-rules-v3-all-eligible"
SUPPORTED_FEATURE_VERSION = "catboost-causal-account-v2"
MAX_TOPICS = 5
MIN_HISTORY = 5
MAX_CHUNKS = 6
QUERIES = {
    "amount": "Đối chiếu số tiền giao dịch với thống kê lịch sử và chứng từ; "
              "kiểm tra chênh lệch, không suy ra thu nhập hoặc gian lận.",
    "frequency": "Đối soát giao dịch liên tiếp và số giao dịch trong ngày; "
                 "phân biệt retry, ghi nhận trùng và các giao dịch riêng biệt.",
    "geography": "Xác minh khoảng cách merchant, vị trí và thứ tự giao dịch; "
                 "kiểm tra giới hạn tọa độ và thời gian, không suy ra vị trí khách hàng.",
    "time": "Kiểm tra thời điểm giao dịch ban đêm, múi giờ nguồn và "
            "lịch sử được quan sát; không tự suy ra thói quen khách hàng.",
    "merchant_category": "Đối chiếu merchant hoặc danh mục chưa xuất hiện trong lịch sử "
                         "được quan sát; xác minh chứng từ, không suy ra phương thức xác thực.",
    "general_review": "Kiểm tra đầu vào giao dịch cần review và thông tin cần bổ sung; "
                      "thiếu lịch sử không chứng minh giao dịch hợp lệ hoặc gian lận.",
}


def _number(value: Any) -> float | None:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    return float(value) if math.isfinite(value) else None


def topic_plan(evidence: dict[str, Any]) -> dict[str, Any]:
    """Fixed priority: amount, frequency, geography, time, merchant/category.

    Five previous transactions is a conservative initial retrieval policy, not
    a trained threshold. Missing/unknown versions use general review only.
    """
    features = evidence.get("features")
    features = features if isinstance(features, dict) else {}
    version = evidence.get("feature_version")
    compatible = version == SUPPORTED_FEATURE_VERSION and evidence.get("processing") == "scored"
    count = _number(features.get("trans_num_per_card"))
    has_history = _number(features.get("has_history")) == 1
    enough = has_history and count is not None and count >= MIN_HISTORY + 1
    candidates = []

    def add(topic: str, names: list[str], history: bool = False) -> None:
        matched = [name for name in names if _number(features.get(name)) == 1]
        if compatible and matched and (not history or enough):
            paths = [f"features.{name}" for name in matched]
            if history:
                paths += ["features.has_history", "features.trans_num_per_card"]
            candidates.append({"topic": topic, "evidence_paths": paths})

    add("amount", ["unusual_amount", "very_unusual_amount"], history=True)
    # A within-day count does not require a mature long-term spending baseline.
    frequency = ["high_daily_activity"]
    if has_history and count is not None and count >= 2:
        frequency.append("is_rapid_succession")
    add("frequency", frequency)
    add("geography", ["unusual_location", "is_impossible_travel"], history=True)
    add("time", ["is_night"])
    add("merchant_category", ["merchant_first_use", "category_first_use"], history=True)
    selected = candidates[:MAX_TOPICS]
    fallback = None
    if not selected:
        fallback = "no_trigger" if compatible else "unsupported_or_missing_feature_version"
        selected = [{"topic": "general_review", "evidence_paths": []}]
    for item in selected:
        item["query"] = QUERIES[item["topic"]]
    return {"version": TOPIC_VERSION, "feature_version": version,
            "min_history": MIN_HISTORY, "max_topics": MAX_TOPICS,
            "eligible_topics": [item["topic"] for item in candidates],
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
