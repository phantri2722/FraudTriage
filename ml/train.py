"""Small reproducible Sparkov experiment; thresholds are chosen on validation only."""

import argparse
import hashlib
import json
import math
from pathlib import Path

import joblib
import numpy as np
import sklearn
from fraud_ml.features import CATEGORICAL, FEATURE_VERSION, NUMERIC, features, load_rows
from fraud_ml.pipeline import build_pipeline
from sklearn.compose import ColumnTransformer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    average_precision_score,
    confusion_matrix,
    precision_recall_fscore_support,
)
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from threadpoolctl import threadpool_limits


def metrics(labels, scores, medium, high):
    labels, scores = np.asarray(labels), np.asarray(scores)
    predicted = scores >= medium
    precision, recall, f1, _ = precision_recall_fscore_support(
        labels, predicted, average="binary", zero_division=0
    )
    k = max(1, math.ceil(len(labels) * 0.01))
    top = np.argsort(-scores, kind="stable")[:k]
    found = int(np.asarray(labels)[top].sum())
    confusion = confusion_matrix(labels, predicted, labels=[0, 1])
    low_count = int((scores < medium).sum())
    medium_count = int(((scores >= medium) & (scores < high)).sum())
    high_count = int((scores >= high).sum())
    review_count = medium_count + high_count
    return {
        "pr_auc_average_precision": float(average_precision_score(labels, scores)),
        "precision": float(precision),
        "recall": float(recall),
        "f1": float(f1),
        "confusion_matrix": confusion.tolist(),
        "top1pct_count": k,
        "frauds_found_at_top1pct": found,
        "precision_at_top1pct": found / k,
        "recall_at_top1pct": found / max(1, int(labels.sum())),
        "false_positives_at_top1pct": k - found,
        "routing": {
            "low": low_count,
            "medium": medium_count,
            "high": high_count,
            "low_rate": low_count / len(labels),
            "medium_rate": medium_count / len(labels),
            "high_rate": high_count / len(labels),
            "review_count": review_count,
            "review_rate": review_count / len(labels),
            "review_precision": float(precision),
            "review_recall": float(recall),
            "frauds_found": int(confusion[1, 1]),
            "frauds_missed": int(confusion[1, 0]),
            "false_positives": int(confusion[0, 1]),
        },
    }


def train(args):
    source = load_rows(args.train_csv, args.train_rows)
    test = load_rows(args.test_csv, args.test_rows)
    # Keep all transactions with the boundary timestamp in the validation partition.
    boundary = source.iloc[int(len(source) * 0.8)]["trans_date_trans_time"]
    training = source[source.trans_date_trans_time < boundary]
    validation = source[source.trans_date_trans_time >= boundary]
    if source.trans_date_trans_time.max() >= test.trans_date_trans_time.min():
        raise ValueError("Train/validation must precede test in time")
    if set(source.trans_num) & set(test.trans_num):
        raise ValueError("Train and test IDs overlap")
    for split in [training, validation, test]:
        if split.is_fraud.nunique() != 2:
            raise ValueError("Each split needs both classes; increase row limits")
    xtrain, xval, xtest = [features(split) for split in [training, validation, test]]
    report = {
        "protocol": "First N source rows; chronological 80/20 train/validation; later test file",
        "scope": "Demo subset, not the course-wide agreed benchmark; no historical features",
        "splits": {
            name: {
                "rows": len(split),
                "frauds": int(split.is_fraud.sum()),
                "start": str(split.trans_date_trans_time.min()),
                "end": str(split.trans_date_trans_time.max()),
            }
            for name, split in zip(
                ["train", "validation", "test"], [training, validation, test], strict=True
            )
        },
        "sklearn_version": sklearn.__version__,
        "threshold_policy": "Validation score quantiles: review ~5%, high ~1%; fixed for test",
        "metric_definitions": {
            "requirement_source": "CHU DE 5, section 4.2",
            "pr_auc": "Average Precision, not trapezoidal integration",
            "positive_class": "is_fraud = 1",
            "binary_decision": "score >= medium threshold (Medium + High)",
            "confusion_matrix_order": "[[TN, FP], [FN, TP]]",
            "top1pct": "Highest scores; ceil(N * 0.01); stable input order breaks ties",
            "rates": "Fractions in [0, 1]; multiply by 100 for percentages",
            "review_count": "Transactions flagged for review; no cases persisted in this demo",
        },
        "models": {},
    }
    candidates = {}
    for name, model in [
        ("logistic_regression", LogisticRegression(class_weight="balanced", max_iter=500)),
        (
            "hist_gradient_boosting",
            build_pipeline(),
        ),
    ]:
        pipeline = Pipeline(
            [
                (
                    "preprocess",
                    ColumnTransformer(
                        [
                            ("numeric", StandardScaler(), NUMERIC),
                            (
                                "category",
                                OneHotEncoder(handle_unknown="ignore", sparse_output=False),
                                CATEGORICAL,
                            ),
                        ]
                    ),
                ),
                ("model", model),
            ]
        )
        if name == "hist_gradient_boosting":
            pipeline = model
        pipeline.fit(xtrain, training.is_fraud)
        val_scores = pipeline.predict_proba(xval)[:, 1]
        thresholds = np.quantile(val_scores, [0.95, 0.99]).tolist()
        report["models"][name] = {
            "thresholds": thresholds,
            "validation": metrics(validation.is_fraud, val_scores, *thresholds),
        }
        candidates[name] = pipeline
        print(f"Fitted {name}", flush=True)
    # Deploy the upstream baseline model; retain logistic regression for comparison.
    selected = "hist_gradient_boosting"
    report["deployment_policy"] = "Upstream baseline pipeline; thresholds chosen on validation"
    report["selected_model"] = selected
    for name, pipeline in candidates.items():
        report["models"][name]["test"] = metrics(
            test.is_fraud,
            pipeline.predict_proba(xtest)[:, 1],
            *report["models"][name]["thresholds"],
        )
    rule_thresholds = np.quantile(training.amt, [0.95, 0.99])
    report["rule_amount_baseline"] = {
        "thresholds_from_train": rule_thresholds.tolist(),
        "test": metrics(test.is_fraud, test.amt.to_numpy(), *rule_thresholds),
    }
    # Hash only allowed model inputs plus label for this local data version.
    data_hash = hashlib.sha256(source.to_csv(index=False).encode()).hexdigest()[:12]
    artifact = {
        "pipeline": candidates[selected],
        "model_version": f"{selected}-{data_hash}",
        "feature_version": FEATURE_VERSION,
        "routing_version": f"validation-q95-q99-{data_hash}",
        "thresholds": report["models"][selected]["thresholds"],
        "metadata": report,
    }
    Path(args.artifact).parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(artifact, args.artifact)
    Path("reports").mkdir(exist_ok=True)
    Path("reports/ml_metrics.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps({"selected": selected, "test": report["models"][selected]["test"]}, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--train-csv", default="datasets/fraudTrain.csv")
    parser.add_argument("--test-csv", default="datasets/fraudTest.csv")
    parser.add_argument("--train-rows", type=int, default=150_000)
    parser.add_argument("--test-rows", type=int, default=30_000)
    parser.add_argument("--artifact", default="artifacts/model.joblib")
    with threadpool_limits(limits=1):
        train(parser.parse_args())
