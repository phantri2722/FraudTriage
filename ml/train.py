"""Train one CatBoost; validation selects tree count and fixed routing thresholds."""

import argparse
import gc
import hashlib
import json
import time
from pathlib import Path

import catboost
import joblib
import numpy as np
from catboost import Pool
from fraud_ml.features import CATEGORICAL, FEATURE_VERSION, FEATURES, features, load_rows
from fraud_ml.metrics import metrics
from fraud_ml.pipeline import build_model
from threadpoolctl import threadpool_limits


def log(message):
    print(message, flush=True)


def split_info(rows):
    return {"rows": len(rows), "frauds": int(rows.is_fraud.sum()),
            "start": str(rows.trans_date_trans_time.min()),
            "end": str(rows.trans_date_trans_time.max())}


def train(args):
    log("Loading chronological train/validation and later test data")
    source = load_rows(args.train_csv, args.train_rows)
    test = load_rows(args.test_csv, args.test_rows)
    boundary = source.iloc[int(len(source) * .8)].trans_date_trans_time
    training = source[source.trans_date_trans_time < boundary]
    validation = source[source.trans_date_trans_time >= boundary]
    if source.trans_date_trans_time.max() >= test.trans_date_trans_time.min():
        raise ValueError("Train/validation must precede test in time")
    if set(source.trans_num) & set(test.trans_num):
        raise ValueError("Train and test IDs overlap")
    for rows in [training, validation, test]:
        if rows.is_fraud.nunique() != 2:
            raise ValueError("Each split needs both classes; increase row limits")
    report = {
        "model": "catboost", "feature_version": FEATURE_VERSION, "features": FEATURES,
        "catboost_version": catboost.__version__,
        "protocol": "Full source by default; chronological 80/20 train/validation; later test file",
        "history_policy": "cold_start_each_split",
        "threshold_policy": "Validation quantiles: review ~5%, high ~1%; frozen before test",
        "metric_definitions": {"requirement_source": "CHU DE 5, section 4.2",
                               "pr_auc": "Average Precision, not trapezoidal integration"},
        "splits": {name: split_info(rows) for name, rows in
                   [("train", training), ("validation", validation), ("test", test)]},
        "data_hash": hashlib.sha256(source.to_csv(index=False).encode()).hexdigest(),
    }
    model = build_model(args.task_type, args.threads, args.iterations)
    report["parameters"] = model.get_params()
    rule_thresholds = np.quantile(training.amt, [.95, .99]).tolist()
    log(f"Building causal features for {len(training):,} train rows")
    train_pool = Pool(features(training), training.is_fraud, cat_features=CATEGORICAL)
    log(f"Building causal features for {len(validation):,} validation rows")
    val_pool = Pool(features(validation), validation.is_fraud, cat_features=CATEGORICAL)
    val_labels = validation.is_fraud.to_numpy()
    del source, training, validation
    gc.collect()
    log(f"Training one CatBoost on {args.task_type}")
    started = time.perf_counter()
    model.fit(train_pool, eval_set=val_pool, early_stopping_rounds=50)
    report["fit_seconds"] = time.perf_counter() - started
    report["best_iteration"] = model.get_best_iteration()
    val_scores = model.predict_proba(val_pool, thread_count=args.threads)[:, 1]
    thresholds = np.quantile(val_scores, [.95, .99]).tolist()
    report["thresholds"] = thresholds
    report["validation"] = metrics(val_labels, val_scores, *thresholds)
    del train_pool, val_pool, val_labels, val_scores
    gc.collect()
    if not args.skip_test_report:
        log(f"Evaluating {len(test):,} test rows with thresholds frozen on validation")
        scores = model.predict_proba(features(test), thread_count=args.threads)[:, 1]
        report["test"] = metrics(test.is_fraud, scores, *thresholds)
        report["rule_amount_baseline"] = {
            "thresholds_from_train": rule_thresholds,
            "test": metrics(test.is_fraud, test.amt.to_numpy(), *rule_thresholds),
        }
    # Include feature implementation and fitted tree count so versions identify actual training.
    feature_code = Path(__file__).with_name("fraud_ml") / "features.py"
    report["feature_code_sha256"] = hashlib.sha256(feature_code.read_bytes()).hexdigest()
    version = hashlib.sha256(json.dumps({
        key: report[key] for key in ["data_hash", "parameters", "feature_version",
                                    "feature_code_sha256", "catboost_version", "best_iteration"]
    }, sort_keys=True).encode()).hexdigest()[:12]
    artifact = {
        "pipeline": model, "model_version": f"catboost-{version}",
        "feature_version": FEATURE_VERSION, "routing_version": f"validation-q95-q99-{version}",
        "thresholds": thresholds, "metadata": report, "predict_kwargs": {"thread_count": 1},
    }
    path = Path(args.artifact)
    path.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(artifact, path)
    Path(f"{path}.sha256").write_text(hashlib.sha256(path.read_bytes()).hexdigest() + "\n")
    output = Path(args.report)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, indent=2), encoding="utf-8")
    log(json.dumps({"model_version": artifact["model_version"],
                    "validation": report["validation"], "test": report.get("test")}, indent=2))
    return report


def arguments():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--train-csv", default="datasets/fraudTrain.csv")
    parser.add_argument("--test-csv", default="datasets/fraudTest.csv")
    parser.add_argument("--train-rows", type=int, help="Optional quick-run limit; default reads all")
    parser.add_argument("--test-rows", type=int, help="Optional quick-run limit; default reads all")
    parser.add_argument("--artifact", default="artifacts/model.joblib")
    parser.add_argument("--report", default="reports/ml_metrics.json")
    parser.add_argument("--skip-test-report", action="store_true")
    parser.add_argument("--task-type", choices=["CPU", "GPU"], default="CPU")
    parser.add_argument("--threads", type=int, default=4)
    parser.add_argument("--iterations", type=int, default=600)
    args = parser.parse_args()
    for name in ["train_rows", "test_rows", "threads", "iterations"]:
        if getattr(args, name) is not None and getattr(args, name) <= 0:
            parser.error(f"{name} must be positive")
    return args


if __name__ == "__main__":
    args = arguments()
    with threadpool_limits(limits=args.threads):
        train(args)
