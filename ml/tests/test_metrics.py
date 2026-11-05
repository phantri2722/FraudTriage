import numpy as np
import pytest

from ml.train import metrics


def test_required_metrics_match_known_predictions():
    labels = np.zeros(100, dtype=int)
    labels[:3] = 1
    scores = np.zeros(100)
    scores[:4] = [0.9, 0.4, 0.1, 0.8]
    result = metrics(labels, scores, medium=0.5, high=0.85)
    assert result["rows"] == 100
    assert result["fraud_count"] == 3
    assert result["fraud_prevalence"] == .03
    assert result["confusion_matrix"] == [[96, 1], [2, 1]]
    assert result["precision"] == 0.5
    assert result["recall"] == pytest.approx(1 / 3)
    assert result["f1"] == pytest.approx(0.4)
    assert result["top1pct_count"] == 1
    assert result["frauds_found_at_top1pct"] == 1
    assert result["precision_at_top1pct"] == 1
    assert result["recall_at_top1pct"] == pytest.approx(1 / 3)
    assert result["false_positives_at_top1pct"] == 0
    routing = result["routing"]
    assert (routing["low"], routing["medium"], routing["high"]) == (98, 1, 1)
    assert routing["low_rate"] + routing["medium_rate"] + routing["high_rate"] == 1
    assert routing["review_count"] == 2 and routing["review_rate"] == 0.02
    assert routing["review_precision"] == result["precision"]
    assert routing["review_recall"] == result["recall"]
    assert routing["frauds_found"] == 1 and routing["frauds_missed"] == 2
    assert routing["false_positives"] == 1
    assert routing["false_positives_per_1000"] == 10
    assert routing["precision_lift_over_prevalence"] == pytest.approx(0.5 / .03)
