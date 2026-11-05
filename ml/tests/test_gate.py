import copy

import pytest

from ml.gate import compare, initial


def report(*, pr_auc=.8, top1=.9, found=98, false_positives=402, data="frozen-v1"):
    rows, frauds = 10_000, 100
    review = found + false_positives
    return {"evaluation_dataset_sha256": data, "rows": rows,
            "metrics": {"fraud_count": frauds, "pr_auc": pr_auc,
                        "top1pct_count": 100, "frauds_found_at_top1pct": round(top1 * frauds),
                        "recall_at_top1pct": top1,
                        "routing": {"frauds_found": found, "frauds_missed": frauds - found,
                                    "false_positives": false_positives,
                                    "false_positives_per_1000": false_positives / 10,
                                    "review_count": review, "review_rate": review / rows,
                                    "review_recall": found / frauds,
                                    "review_precision": found / review}}}


def test_same_candidate_passes_full_promotion_gate():
    baseline = report()
    result = compare(report(), baseline, max_review_rate=.05)
    assert result["passed"] and all(result["checks"].values())


def test_ap_does_not_block_pr_auc_gate():
    candidate = report(pr_auc=.81)
    candidate["metrics"]["average_precision"] = .6
    assert compare(candidate, report(), max_review_rate=.05)["passed"]


def test_high_ap_cannot_rescue_pr_auc_regression():
    candidate = report(pr_auc=.79)
    candidate["metrics"]["average_precision"] = .99
    result = compare(candidate, report(), max_review_rate=.05)
    assert not result["passed"]
    assert not result["checks"]["pr_auc_not_worse"]


@pytest.mark.parametrize("target", ["candidate", "baseline"])
def test_legacy_ap_only_report_requires_reevaluation(target):
    candidate, baseline = report(), report()
    legacy = candidate if target == "candidate" else baseline
    legacy["metrics"]["pr_auc_average_precision"] = legacy["metrics"].pop("pr_auc")
    with pytest.raises(ValueError, match="re-evaluate"):
        compare(candidate, baseline, max_review_rate=.05)


@pytest.mark.parametrize("value", [float("nan"), float("inf"), -.1, 1.1])
def test_invalid_pr_auc_rejected(value):
    with pytest.raises(ValueError, match="finite|fractions"):
        initial(report(pr_auc=value), max_review_rate=.05)


def test_pr_auc_floor_is_inclusive():
    assert initial(report(pr_auc=.70), max_review_rate=.05)["passed"]


def test_full_test_champion_meets_new_initial_policy():
    rows, frauds, found, false_positives = 555_719, 2_145, 2_104, 23_114
    review = found + false_positives
    champion = {
        "evaluation_dataset_sha256": "12d553ab19440c752d2531ee1af44bb64f12cc3d3839f1649f19e81c230545f0",
        "rows": rows,
        "metrics": {
            "fraud_count": frauds, "pr_auc": .7825365880081332,
            "top1pct_count": 5_558, "frauds_found_at_top1pct": 1_899,
            "recall_at_top1pct": .8853146853146853,
            "routing": {
                "frauds_found": found, "frauds_missed": frauds - found,
                "false_positives": false_positives,
                "false_positives_per_1000": false_positives * 1000 / rows,
                "review_count": review, "review_rate": review / rows,
                "review_recall": found / frauds, "review_precision": found / review,
            },
        },
    }
    assert initial(champion, max_review_rate=.05)["passed"]
    assert compare(champion, champion, max_review_rate=.05)["passed"]


def test_routing_recall_drop_fails_even_when_pr_auc_improves():
    result = compare(report(pr_auc=.81, found=96, false_positives=400),
                     report(), max_review_rate=.05)
    assert not result["passed"]
    assert not result["checks"]["routing_recall_loss"]
    assert result["checks"]["pr_auc_not_worse"]


def test_false_positive_burden_fails_below_review_capacity():
    result = compare(report(pr_auc=.81, false_positives=445), report(),
                     max_review_rate=.055)
    assert not result["passed"]
    assert not result["checks"]["false_positive_burden"]
    assert result["checks"]["review_capacity"]


def test_initial_floor_and_review_capacity():
    result = initial(report(pr_auc=.69, false_positives=403), max_review_rate=.05)
    assert not result["passed"]
    assert not result["checks"]["minimum_pr_auc"]
    assert not result["checks"]["review_capacity"]


def test_different_evaluation_data_cannot_be_compared():
    with pytest.raises(ValueError, match="same evaluation dataset"):
        compare(report(data="new"), report(), max_review_rate=.05)


def test_inconsistent_counts_rejected():
    candidate = copy.deepcopy(report())
    candidate["metrics"]["routing"]["frauds_missed"] = 0
    with pytest.raises(ValueError, match="do not reconcile"):
        compare(candidate, report(), max_review_rate=.05)
