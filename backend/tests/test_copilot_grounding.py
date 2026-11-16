from app.copilot.grounding import first_use_instruction
from app.copilot.topics import SUPPORTED_FEATURE_VERSION


def evidence(**features):
    return {"feature_version": SUPPORTED_FEATURE_VERSION,
            "features": {"has_history": 1, "merchant_first_use": 1,
                         "category_first_use": 0, "category_switch": 1, **features},
            "transaction": {"category": "grocery_net",
                            "trans_date_trans_time": "2020-10-10T22:34:01"}}



def test_first_use_instructions_respect_history_and_feature_version():
    assert "Danh mục đã từng xuất hiện" in first_use_instruction(evidence())
    assert "Danh mục lần đầu xuất hiện" in first_use_instruction(evidence(category_first_use=1))
    cold = first_use_instruction(evidence(has_history=0))
    assert "đã từng xuất hiện" not in cold
    assert "Danh mục chưa đủ dữ kiện" in cold
    assert "Danh mục chưa đủ dữ kiện" in first_use_instruction(evidence(category_first_use=None))
    assert first_use_instruction({"features": {"has_history": 1}}) == ""
