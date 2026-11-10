from types import SimpleNamespace

import pytest
from app.copilot.grounding import GroundingError, validate_grounding
from app.copilot.topics import SUPPORTED_FEATURE_VERSION


def evidence(**features):
    return {"feature_version": SUPPORTED_FEATURE_VERSION,
            "features": {"has_history": 1, "merchant_first_use": 1,
                         "category_first_use": 0, "category_switch": 1, **features},
            "transaction": {"category": "grocery_net",
                            "trans_date_trans_time": "2020-10-10T22:34:01"}}


def brief(text):
    return SimpleNamespace(summary=text, observations=[])


@pytest.mark.parametrize("text,code", [
    ("Đặc trưng danh mục lần đầu xuất hiện cần xem xét.", "category_first_use_contradiction"),
    ("Thời điểm theo múi giờ được cung cấp.", "unsupported_timezone"),
    ("Khoảng cách thể hiện mức độ di chuyển ngắn.", "unsupported_customer_movement"),
    ("Danh mục giao dịch thuộc loại trực tuyến.", "unsupported_payment_channel"),
    ("danh muc lan dau xuat hien.", "category_first_use_contradiction"),
    ("Danh mục chưa từng xuất hiện.", "category_first_use_contradiction"),
    ("Danh mục chưa xuất hiện trong lịch sử.", "category_first_use_contradiction"),
])
def test_reject_observed_factual_failures(text, code):
    with pytest.raises(GroundingError) as error:
        validate_grounding(brief(text), evidence())
    assert error.value.code == code


@pytest.mark.parametrize("text", [
    "Merchant lần đầu xuất hiện trong lịch sử quan sát; danh mục đã từng xuất hiện.",
    "Không có múi giờ được cung cấp; chưa xác nhận khách hàng đã di chuyển.",
    "Nhãn nguồn là grocery_net; cần xác minh phương thức thực hiện.",
    "Không thể kết luận danh mục mới từ việc thay đổi danh mục.",
    "Danh mục đã xuất hiện trong lịch sử và merchant mới cần đối chiếu.",
    "Danh mục thay đổi nhưng danh mục không phải lần đầu xuất hiện.",
])
def test_allow_grounded_or_explicitly_uncertain_statements(text):
    validate_grounding(brief(text), evidence())


def test_cold_start_does_not_establish_first_use():
    with pytest.raises(GroundingError, match="merchant_first_use"):
        validate_grounding(brief("Merchant mới cần đối chiếu."), evidence(has_history=0))


def test_explicit_timezone_and_first_category_are_allowed():
    case = evidence(category_first_use=1)
    case["transaction"]["trans_date_trans_time"] += "+07:00"
    validate_grounding(brief("Danh mục lần đầu xuất hiện; múi giờ đã xác định."), case)
