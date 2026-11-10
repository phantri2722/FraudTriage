"""Editorial scope metadata for playbook sections, independent of evaluation cases.

Unknown sections remain eligible. Keep these scopes in review when renaming or
adding sections; they are retrieval policy, not fraud labels or relevance gold.
"""

import hashlib
import json

POLICY_VERSION = "playbook-scope-v2"
GENERATION_SOURCE = "06_brief.md"
COLD_START = ("03_history.md", "Cold start và lịch sử ít mẫu")
GENERAL_VERIFICATION = {
    ("01_intake.md", "Đối chiếu dữ liệu gốc"),
    ("04_verification.md", "Đối chiếu thông tin giao dịch"),
}
TOPIC_SCOPES = {
    ("02_signals.md", "Kiểm tra thời điểm"): ["time"],
    ("02_signals.md", "Xác minh địa lý và khoảng cách"): ["geography"],
    ("02_signals.md", "Số tiền: đọc chênh lệch so với lịch sử quan sát"): ["amount"],
    ("02_signals.md", "Số tiền: kiểm tra các giải thích thay thế"): ["amount"],
    ("02_signals.md", "Thời điểm: ban đêm không đồng nghĩa khác thói quen"): ["time"],
    ("02_signals.md", "Địa lý: giới hạn của tọa độ và phép tính tốc độ"): ["geography"],
    ("03_history.md", "Đối soát tần suất và merchant mới"): ["frequency", "merchant_category"],
    ("03_history.md", "Tần suất: khoảng cách thời gian và số đếm trong ngày"): ["frequency"],
    ("03_history.md", "Tần suất: phân biệt retry, trùng dữ liệu và mua nhiều lần"): ["frequency"],
    ("03_history.md", "Merchant và danh mục mới trong lịch sử quan sát"): ["merchant_category"],
    ("04_verification.md", "Lập yêu cầu xác minh số tiền và chứng từ"): ["amount"],
    ("04_verification.md", "Lập yêu cầu đối soát giao dịch liên tiếp"): ["frequency"],
    ("04_verification.md", "Lập yêu cầu xác minh thời điểm và vị trí"): ["time", "geography"],
    ("04_verification.md", "Lập yêu cầu xác minh merchant và danh mục"): ["merchant_category"],
}


def policy_hash():
    data = {"version": POLICY_VERSION, "generation_source": GENERATION_SOURCE,
            "cold_start": COLD_START, "general_verification": sorted(GENERAL_VERIFICATION),
            "topic_scopes": sorted(
                (source, heading, topics) for (source, heading), topics in TOPIC_SCOPES.items())}
    return hashlib.sha256(json.dumps(data, ensure_ascii=False, sort_keys=True).encode()).hexdigest()


def exclusion_reason(document, requested_topics, history_state):
    source = document.get("source", "").replace("\\", "/").rsplit("/", 1)[-1]
    heading = document.get("heading", "")
    if source == GENERATION_SOURCE:
        return "generation_instructions"
    if source.endswith(".md") and heading == source[:-3]:
        return "document_introduction"
    if (source, heading) == COLD_START and history_state not in ("none", "limited"):
        return "history_condition_not_supported"
    scope = TOPIC_SCOPES.get((source, heading))
    if scope and not set(scope).intersection(requested_topics):
        return "outside_requested_topics"
    return None


def covered_topics(document):
    source = document.get("source", "").replace("\\", "/").rsplit("/", 1)[-1]
    key = (source, document.get("heading", ""))
    if key == COLD_START:
        return {"history_baseline"}
    return {"general_review"} if key in GENERAL_VERIFICATION else set(TOPIC_SCOPES.get(key, []))
