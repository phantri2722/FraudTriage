"""Classification, ranking and actual review workload on one labeled split."""

import math

import numpy as np
from sklearn.metrics import (
    auc,
    average_precision_score,
    confusion_matrix,
    precision_recall_curve,
    precision_recall_fscore_support,
)

METRIC_DEFINITIONS = {
    "requirement_source": "CHU DE 5, section 4.2 (requires PR-AUC; integration unspecified)",
    "pr_auc": "Trapezoidal area: auc(recall, precision) from precision_recall_curve",
    "average_precision": "Non-interpolated Average Precision: average_precision_score",
}


def metrics(labels, scores, medium, high):
    labels, scores = np.asarray(labels), np.asarray(scores)
    predicted = scores >= medium
    precision, recall, f1, _ = precision_recall_fscore_support(
        labels, predicted, average="binary", zero_division=0,
    )
    k = max(1, math.ceil(len(labels) * .01))
    top = np.argsort(-scores, kind="stable")[:k]
    found = int(labels[top].sum())
    confusion = confusion_matrix(labels, predicted, labels=[0, 1])
    low = int((scores < medium).sum())
    middle = int(((scores >= medium) & (scores < high)).sum())
    high_mask = scores >= high
    high_count = int(high_mask.sum())
    high_frauds = int(labels[high_mask].sum())
    review = middle + high_count
    frauds, false_positives = int(labels.sum()), int(confusion[0, 1])
    prevalence = frauds / len(labels)
    curve_precision, curve_recall, _ = precision_recall_curve(labels, scores)
    return {
        "rows": len(labels), "fraud_count": frauds, "fraud_prevalence": prevalence,
        "pr_auc": float(auc(curve_recall, curve_precision)),
        "average_precision": float(average_precision_score(labels, scores)),
        "precision": float(precision), "recall": float(recall), "f1": float(f1),
        "confusion_matrix": confusion.tolist(), "top1pct_count": k,
        "frauds_found_at_top1pct": found, "precision_at_top1pct": found / k,
        "recall_at_top1pct": found / max(1, frauds), "false_positives_at_top1pct": k - found,
        "routing": {
            "low": low, "medium": middle, "high": high_count,
            "low_rate": low / len(labels), "medium_rate": middle / len(labels),
            "high_rate": high_count / len(labels),
            "high_frauds_found": high_frauds,
            "high_precision": high_frauds / high_count if high_count else 0.,
            "high_recall": high_frauds / frauds if frauds else 0.,
            "review_count": review,
            "review_rate": review / len(labels), "review_precision": float(precision),
            "review_recall": float(recall),
            "precision_lift_over_prevalence": float(precision) / prevalence if prevalence else 0.,
            "false_positives_per_1000": false_positives * 1000 / len(labels),
            "frauds_found": int(confusion[1, 1]), "frauds_missed": int(confusion[1, 0]),
            "false_positives": false_positives,
        },
    }
