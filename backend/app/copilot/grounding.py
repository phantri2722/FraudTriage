"""Case-specific interpretation hints and guards for observed factual failures.

These guards cover named failure modes, not arbitrary semantic correctness.
They do not change model features, scores, routing or retrieval topic thresholds.
"""

import math
import re
import unicodedata
from datetime import datetime
from typing import Any

from app.copilot.topics import SUPPORTED_FEATURE_VERSION


class GroundingError(ValueError):
    def __init__(self, code: str):
        self.code = code
        super().__init__(code)


FEEDBACK = {
    "category_first_use_contradiction": "Không được gọi danh mục lần đầu/mới khi category_first_use không xác nhận điều đó. category_switch khác category_first_use.",
    "merchant_first_use_contradiction": "Không được gọi merchant lần đầu/mới khi merchant_first_use không xác nhận điều đó hoặc chưa có lịch sử.",
    "unsupported_timezone": "Không có timezone trong evidence. Chỉ nói giờ nguồn chưa rõ múi giờ; không nói múi giờ đã được cung cấp.",
    "unsupported_customer_movement": "Khoảng cách giữa các tọa độ không chứng minh khách hàng đã di chuyển. Chỉ mô tả khoảng cách merchant và giới hạn của dữ liệu.",
    "unsupported_payment_channel": "Không có phương thức thực hiện được xác minh. Giữ nguyên nhãn category, không biến hậu tố net/pos thành phương thức giao dịch thực tế.",
}


def _flag(value: Any) -> int | None:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    return int(value) if math.isfinite(value) and value in (0, 1) else None


def has_timezone(evidence):
    transaction = evidence.get("transaction", {})
    if any(isinstance(v, str) and v.strip() for v in [
        transaction.get("timezone"), evidence.get("timezone")]):
        return True
    try:
        return datetime.fromisoformat(transaction["trans_date_trans_time"]).tzinfo is not None
    except (KeyError, TypeError, ValueError):
        return False


def _affirmative(pattern, text):
    def normalize(value):
        return "".join(c for c in unicodedata.normalize("NFKD", value.lower().replace("đ", "d"))
                       if not unicodedata.combining(c))

    # Split contrast clauses so an earlier negation does not excuse a later claim.
    clauses = re.split(r"[.!?;,]|\b(?:nhung|tuy nhien|con)\b", normalize(text))
    for clause in clauses:
        for match in re.finditer(normalize(pattern), clause):
            local = clause[max(0, match.start() - 35):match.end()]
            # "Chưa (từng) xuất hiện" asserts first use; other negations can
            # occur between the subject and predicate: "danh mục không phải lần đầu".
            local = re.sub(r"chua (?:tung )?xuat hien", "first_use_assertion", local)
            if not re.search(r"\b(?:khong|chua|chang)\b", local):
                return True
    return False


def validate_grounding(brief, evidence):
    texts = [brief.summary, *[o.text for o in brief.observations]]
    features = evidence.get("features") or {}
    compatible = evidence.get("feature_version") == SUPPORTED_FEATURE_VERSION
    for name, subject in [("category_first_use", "danh mục"),
                          ("merchant_first_use", "merchant")]:
        if compatible and (_flag(features.get(name)) != 1
                           or _flag(features.get("has_history")) != 1):
            other = "merchant" if subject == "danh mục" else "danh mục"
            pattern = subject + r"(?:(?!" + other + r").){0,35}(?:lần đầu|mới|chưa (?:từng )?xuất hiện)"
            if any(_affirmative(pattern, text) for text in texts):
                raise GroundingError(name + "_contradiction")
    if not has_timezone(evidence) and any(_affirmative(
        r"múi giờ\s+(?:được cung cấp|đã (?:cung cấp|xác định)|utc|gmt|việt nam)", text)
            for text in texts):
        raise GroundingError("unsupported_timezone")
    if any(_affirmative(
        r"(?:khách hàng|chủ thẻ).{0,25}(?:đã|đang) di chuyển|mức độ di chuyển|ghi nhận.{0,15}di chuyển", text)
           for text in texts):
        raise GroundingError("unsupported_customer_movement")
    transaction = evidence.get("transaction", {})
    channel = transaction.get("payment_channel") or transaction.get("channel")
    if not channel and any(_affirmative(
        r"giao dịch\s+(?:(?:này\s+)?(?:được thực hiện|diễn ra|thực hiện|là)\s+trực tuyến|thuộc loại trực tuyến)"
        r"|danh mục(?: giao dịch)?(?: thuộc loại)? trực tuyến", text) for text in texts):
        raise GroundingError("unsupported_payment_channel")
