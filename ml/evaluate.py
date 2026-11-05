"""Evaluate a frozen model on a frozen labeled Sparkov regression CSV."""

import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
from fraud_ml.features import load_rows
from fraud_ml.metrics import METRIC_DEFINITIONS, metrics
from fraud_ml.predictor import Predictor
from threadpoolctl import threadpool_limits


def file_sha256(path):
    digest = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--artifact", type=Path, required=True)
    parser.add_argument("--csv", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    predictor = Predictor(args.artifact, verify_checksum=True)
    rows = load_rows(args.csv, None)
    if rows.empty or rows.is_fraud.nunique() != 2:
        raise ValueError("Evaluation data must contain both classes")
    print(f"[evaluate] Transforming {len(rows):,} rows for {predictor.version}", flush=True)
    frame = predictor.transform(rows)
    labels = rows.is_fraud.to_numpy(copy=True)
    del rows
    with threadpool_limits(limits=1):
        scores = np.asarray(predictor.artifact["pipeline"].predict_proba(
            frame, **predictor.artifact.get("predict_kwargs", {}))[:, 1])
    if len(scores) != len(labels) or not np.isfinite(scores).all():
        raise ValueError("Incomplete or non-finite predictions")
    del frame
    report = {
        "metric_definitions": METRIC_DEFINITIONS,
        "evaluation_dataset_sha256": file_sha256(args.csv),
        "model_version": predictor.version,
        "feature_version": predictor.artifact["feature_version"],
        "routing_version": predictor.routing_version,
        "artifact_sha256": file_sha256(args.artifact),
        "rows": len(labels),
        "evaluation_scope": "Full CSV, independent of training row limits",
        "history_policy": predictor.artifact.get("metadata", {}).get(
            "history_policy", "cold_start_each_split" if predictor.supports_history
            else "legacy stateless v1"),
        "metrics": metrics(labels, scores, *predictor.thresholds),
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"model_version": predictor.version,
                      "evaluation_dataset_sha256": report["evaluation_dataset_sha256"],
                      "metrics": report["metrics"]}))


if __name__ == "__main__":
    main()
