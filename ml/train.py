"""Train the selected 24-feature LightGBM with fixed parameters and validation quotas."""

import argparse
import gc
import hashlib
import json
import time
from pathlib import Path

import joblib
import lightgbm
import pandas as pd
from fraud_ml.lightgbm_features import CATEGORICAL, FEATURE_VERSION, FEATURES, prepare
from fraud_ml.metrics import METRIC_DEFINITIONS, metrics
from fraud_ml.pipeline import build_model
from fraud_ml.thresholds import quota_threshold
from threadpoolctl import threadpool_limits


def log(message):
    print(message, flush=True)


def split_info(rows):
    return {"rows": len(rows), "frauds": int(rows.is_fraud.sum()),
            "start": str(rows.trans_date_trans_time.min()),
            "end": str(rows.trans_date_trans_time.max())}


def train(args):
    log("Loading chronological train/validation and later test data")
    source = pd.read_csv(args.train_csv, dtype={"cc_num": str}, nrows=args.train_rows,
                         parse_dates=["trans_date_trans_time", "dob"])
    test = pd.read_csv(args.test_csv, dtype={"cc_num": str}, nrows=args.test_rows,
                       parse_dates=["trans_date_trans_time", "dob"])
    source = source.sort_values(["trans_date_trans_time", "trans_num"], kind="stable").reset_index(drop=True)
    test = test.sort_values(["trans_date_trans_time", "trans_num"], kind="stable").reset_index(drop=True)
    boundary = source.iloc[int(len(source) * .8)].trans_date_trans_time
    training = source[source.trans_date_trans_time < boundary].copy()
    validation = source[source.trans_date_trans_time >= boundary].copy()
    if source.trans_date_trans_time.max() >= test.trans_date_trans_time.min():
        raise ValueError("Train/validation must precede test in time")
    if set(source.trans_num) & set(test.trans_num):
        raise ValueError("Train and test IDs overlap")
    for rows in [training, validation, test]:
        if rows.is_fraud.nunique() != 2:
            raise ValueError("Each split needs both classes; increase row limits")
    report = {
        "model": "lightgbm", "feature_version": FEATURE_VERSION, "features": FEATURES,
        "lightgbm_version": lightgbm.__version__,
        "protocol": "Full source by default; chronological 80/20 train/validation; later test file",
        "history_policy": "cold_start_each_split",
        "threshold_policy": "Validation capacity: total review ~4%, high ~0.5%; frozen before test",
        "metric_definitions": METRIC_DEFINITIONS,
        "splits": {name: split_info(rows) for name, rows in
                   [("train", training), ("validation", validation), ("test", test)]},
        "data_hash": hashlib.sha256(source.to_csv(index=False).encode()).hexdigest(),
    }
    model = build_model(args.threads, args.iterations)
    report["parameters"] = model.get_params()
    log(f"Building causal features for {len(training):,} train rows")
    train_x = prepare(training)
    train_y = training.is_fraud.to_numpy(dtype=int)
    log(f"Building causal features for {len(validation):,} validation rows")
    val_x = prepare(validation)
    val_labels = validation.is_fraud.to_numpy()
    del source, training, validation
    gc.collect()
    log("Training fixed-parameter LightGBM on CPU")
    started = time.perf_counter()
    model.fit(train_x, train_y, eval_set=[(val_x, val_labels)],
              eval_metric="average_precision", categorical_feature=CATEGORICAL,
              callbacks=[lightgbm.early_stopping(50, verbose=False)])
    report["fit_seconds"] = time.perf_counter() - started
    report["best_iteration"] = model.best_iteration_
    val_scores = model.predict_proba(val_x)[:, 1]
    thresholds = [quota_threshold(val_scores, .04), quota_threshold(val_scores, .005)]
    report["thresholds"] = thresholds
    report["validation"] = metrics(val_labels, val_scores, *thresholds)
    del train_x, train_y, val_x, val_labels, val_scores
    gc.collect()
    if not args.skip_test_report:
        log(f"Evaluating {len(test):,} test rows with thresholds frozen on validation")
        scores = model.predict_proba(prepare(test))[:, 1]
        report["test"] = metrics(test.is_fraud, scores, *thresholds)
    # Include feature implementation and fitted tree count so versions identify actual training.
    feature_code = Path(__file__).with_name("fraud_ml") / "lightgbm_features.py"
    report["feature_code_sha256"] = hashlib.sha256(feature_code.read_bytes()).hexdigest()
    version = hashlib.sha256(json.dumps({
        key: report[key] for key in ["data_hash", "parameters", "feature_version",
                                    "feature_code_sha256", "lightgbm_version", "best_iteration"]
    }, sort_keys=True).encode()).hexdigest()[:12]
    artifact = {
        "pipeline": model, "model_version": f"lightgbm-recall-{version}",
        "feature_version": FEATURE_VERSION, "routing_version": f"validation-q96-q995-{version}",
        "thresholds": thresholds, "metadata": report, "predict_kwargs": {},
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
