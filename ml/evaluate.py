"""Evaluate a frozen model on a frozen labeled Sparkov regression CSV."""

import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
from fraud_ml.features import features, load_rows
from fraud_ml.predictor import Predictor
from threadpoolctl import threadpool_limits

from ml.train import metrics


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
    frame = features(rows)
    with threadpool_limits(limits=1):
        scores = np.asarray(predictor.artifact["pipeline"].predict_proba(
            frame, **predictor.artifact.get("predict_kwargs", {}))[:, 1])
    if len(scores) != len(rows) or not np.isfinite(scores).all():
        raise ValueError("Incomplete or non-finite predictions")
    report = {
        "evaluation_dataset_sha256": hashlib.sha256(args.csv.read_bytes()).hexdigest(),
        "model_version": predictor.version,
        "feature_version": predictor.artifact["feature_version"],
        "routing_version": predictor.routing_version,
        "artifact_sha256": hashlib.sha256(args.artifact.read_bytes()).hexdigest(),
        "rows": len(rows),
        "metrics": metrics(rows.is_fraud, scores, *predictor.thresholds),
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"model_version": predictor.version,
                      "evaluation_dataset_sha256": report["evaluation_dataset_sha256"],
                      "metrics": report["metrics"]}))


if __name__ == "__main__":
    main()
