import pytest

from ml.gate import compare


def report(ap, recall, review, data="frozen-v1"):
    return {"data_hash": data, "selected_model": "model", "models": {"model": {
        "validation": {"pr_auc_average_precision": ap, "recall_at_top1pct": recall,
                       "routing": {"review_rate": review}}
    }}}


def test_promotion_requires_all_three_conditions():
    baseline = report(.60, .70, .04)
    candidate = report(.62, .69, .06)
    result = compare(candidate, baseline, min_ap_gain=.01, max_recall_loss=.02,
                     max_review_rate=.05)
    assert result["checks"] == {"ap_gain": True, "recall_loss": True,
                                "review_capacity": False}
    assert not result["passed"]


def test_different_evaluation_data_cannot_be_compared():
    with pytest.raises(ValueError, match="same evaluation dataset"):
        compare(report(.62, .7, .04, "new"), report(.6, .7, .04),
                min_ap_gain=0, max_recall_loss=0, max_review_rate=.05)
