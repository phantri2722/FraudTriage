"""Evidence-derived interpretation hints for brief generation."""

import math
from typing import Any

from app.copilot.topics import SUPPORTED_FEATURE_VERSION


def _flag(value: Any) -> int | None:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    return int(value) if math.isfinite(value) and value in (0, 1) else None


def first_use_instruction(evidence):
    """Explain supported flags before generation, without changing the evidence."""
    if evidence.get("feature_version") != SUPPORTED_FEATURE_VERSION:
        return ""
    features = evidence.get("features") or {}
    rules = ["category_switch chỉ biểu thị đổi danh mục so với giao dịch trước; "
             "category_switch khác category_first_use. Không suy từ merchant mới sang danh mục mới."]
    for name, subject in [("category_first_use", "Danh mục"),
                          ("merchant_first_use", "Merchant")]:
        value = _flag(features.get(name))
        if _flag(features.get("has_history")) != 1 or value is None:
            meaning = "chưa đủ dữ kiện để xác định lần đầu xuất hiện"
        elif value == 1:
            meaning = "lần đầu xuất hiện trong lịch sử hệ thống quan sát trước giao dịch này"
        else:
            meaning = "đã từng xuất hiện trong lịch sử hệ thống quan sát trước giao dịch này"
        rules.append(f"{name}: {subject} {meaning}.")
    return "\nDiễn giải cờ theo EVIDENCE của ca này:\n" + "\n".join(rules)
