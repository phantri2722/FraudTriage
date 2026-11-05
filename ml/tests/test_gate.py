import copy

import pytest

from ml.gate import compare, initial


def report(*, ap=.8, top1=.9, found=98, false_positives=402, data="frozen-v1"):
    rows, frauds = 10_000, 100
    review = found + false_positives
    return {"evaluation_dataset_sha256": data, "rows": rows,
            "metrics": {"fraud_count": frauds, "pr_auc_average_precision": ap,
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


def test_new_metric_names_compare_ap_with_legacy_ap_not_pr_auc():
    candidate = report()
    candidate["metrics"]["average_precision"] = candidate["metrics"].pop("pr_auc_average_precision")
    candidate["metrics"]["pr_auc"] = .6
    result = compare(candidate, report(), max_review_rate=.05)
    assert result["passed"]
    assert result["candidate_metrics"]["ap"] == .8


def test_full_test_champion_meets_new_initial_policy():
    rows, frauds, found, false_positives = 555_719, 2_145, 2_104, 23_114
    review = found + false_positives
    champion = {
        "evaluation_dataset_sha256": "12d553ab19440c752d2531ee1af44bb64f12cc3d3839f1649f19e81c230545f0",
        "rows": rows,
        "metrics": {
            "fraud_count": frauds, "pr_auc_average_precision": .7803936009071807,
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


def test_routing_recall_drop_fails_even_when_ap_improves():
    result = compare(report(ap=.81, found=96, false_positives=400),
                     report(), max_review_rate=.05)
    assert not result["passed"]
    assert not result["checks"]["routing_recall_loss"]
    assert result["checks"]["ap_not_worse"]


def test_false_positive_burden_fails_below_review_capacity():
    result = compare(report(ap=.81, false_positives=445), report(),
                     max_review_rate=.055)
    assert not result["passed"]
    assert not result["checks"]["false_positive_burden"]
    assert result["checks"]["review_capacity"]


def test_initial_floor_and_review_capacity():
    result = initial(report(ap=.69, false_positives=403), max_review_rate=.05)
    assert not result["passed"]
    assert not result["checks"]["minimum_ap"]
    assert not result["checks"]["review_capacity"]


def test_different_evaluation_data_cannot_be_compared():
    with pytest.raises(ValueError, match="same evaluation dataset"):
        compare(report(data="new"), report(), max_review_rate=.05)


def test_inconsistent_counts_rejected():
    candidate = copy.deepcopy(report())
    candidate["metrics"]["routing"]["frauds_missed"] = 0
    with pytest.raises(ValueError, match="do not reconcile"):
        compare(candidate, report(), max_review_rate=.05)
