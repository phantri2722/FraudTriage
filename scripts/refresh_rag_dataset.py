"""Rescore the frozen RAG cases with the active model and full test history."""

import argparse
import hashlib
import json
from pathlib import Path

from fraud_ml.features import load_rows
from fraud_ml.metrics import metrics
from fraud_ml.predictor import Predictor


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=Path("evaluation/datasets/real_test_31.json"))
    parser.add_argument("--artifact", type=Path, default=Path("artifacts/model.joblib"))
    parser.add_argument("--csv", type=Path, default=Path("datasets/fraudTest.csv"))
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--metrics", type=Path, required=True)
    args = parser.parse_args()
    source = json.loads(args.source.read_text(encoding="utf-8"))
    predictor = Predictor(args.artifact, verify_checksum=True)
    rows = load_rows(args.csv)
    frame = predictor.transform(rows)
    scores = predictor.artifact["pipeline"].predict_proba(
        frame, **predictor.artifact.get("predict_kwargs", {}),
    )[:, 1]
    medium, high = predictor.thresholds
    cases = []
    for old in source["cases"]:
        index = old["source_row_index"]
        row = rows.iloc[index]
        case_id = "mltest-" + hashlib.sha256(str(row.trans_num).encode()).hexdigest()[:16]
        if case_id != old["case_id"] or int(row.is_fraud) != old["offline_is_fraud"]:
            raise ValueError(f"Source case does not match test row {index}")
        score = float(scores[index])
        risk = "high" if score >= high else "medium" if score >= medium else "low"
        evidence = {**old["evidence"], "feature_version": predictor.feature_version,
                    "model_version": predictor.version, "routing_version": predictor.routing_version,
                    "risk": risk, "score": score, "features": frame.iloc[index].to_dict()}
        cases.append({**old, "evidence": evidence})
    result = {"version": source["version"] + "-lightgbm-rescored",
              "sampling": "Same frozen cases, rescored with LightGBM on the full chronological test.",
              "cases": cases}
    for path, data in [(args.output, result),
                       (args.metrics, metrics(rows.is_fraud, scores, medium, high))]:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
