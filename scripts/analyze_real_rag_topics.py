"""Audit topic co-occurrence on the full ML test split with causal features.

Caches only model features and allowed transaction fields, not raw identifiers.
Fraud labels are offline metadata and never passed to topic selection or an LLM.
"""

import hashlib
import json
import sys
from collections import Counter
from pathlib import Path

import numpy as np
import pandas as pd
from threadpoolctl import threadpool_limits

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))
sys.path.insert(0, str(ROOT / "ml"))

from app.copilot.topics import (  # noqa: E402
    SUPPORTED_FEATURE_VERSION,
    TOPIC_VERSION,
    topic_plan,
)
from fraud_ml.features import load_rows  # noqa: E402
from fraud_ml.predictor import Predictor  # noqa: E402

TOPICS = ["amount", "frequency", "geography"]


def topic_masks(frame):
    """Measure the same topic rules used for Case Briefs."""
    counts = {topic: np.zeros(len(frame), dtype=bool) for topic in TOPICS}
    for index, features in enumerate(frame.to_dict(orient="records")):
        plan = topic_plan({"feature_version": SUPPORTED_FEATURE_VERSION,
                           "processing": "scored", "features": features})
        for topic in plan["eligible_topics"]:
            counts[topic][index] = True
    return {topic: pd.Series(mask, index=frame.index) for topic, mask in counts.items()}


def digest(path):
    value = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for part in iter(lambda: stream.read(1024 * 1024), b""):
            value.update(part)
    return value.hexdigest()


def main():
    source, artifact = ROOT / "datasets/fraudTest.csv", ROOT / "artifacts/model.joblib"
    out = ROOT / "reports"
    out.mkdir(exist_ok=True)
    identity = {"source_sha256": digest(source), "artifact_sha256": digest(artifact),
                "history_policy": "cold_start_each_split", "topic_version": TOPIC_VERSION}
    cache_dir = ROOT / ".cache/rag-evaluation"
    cache_dir.mkdir(parents=True, exist_ok=True)
    cache, manifest = cache_dir / "real_rag_test.pkl", cache_dir / "real_rag_test_cache.json"
    if manifest.exists() and json.loads(manifest.read_text()) == identity and cache.exists():
        data = pd.read_pickle(cache)
        print("Reused full-test feature cache", flush=True)
    else:
        predictor = Predictor(artifact, verify_checksum=True)
        if predictor.feature_version != SUPPORTED_FEATURE_VERSION:
            raise ValueError("Current model does not support topic annotation")
        rows = load_rows(source)
        print(f"Replaying full test chronologically: {len(rows):,} rows", flush=True)
        frame = predictor.transform(rows)
        print("Scoring full test with frozen model", flush=True)
        with threadpool_limits(limits=1):
            scores = predictor.artifact["pipeline"].predict_proba(
                frame, **predictor.artifact.get("predict_kwargs", {}))[:, 1]
        if not np.isfinite(scores).all():
            raise ValueError("Invalid model predictions")
        data = {"features": frame,
                "rows": rows[["trans_num", "account_token", "trans_date_trans_time",
                              "amt", "category", "is_fraud"]].copy(),
                "scores": scores, "model_version": predictor.version,
                "routing_version": predictor.routing_version,
                "feature_version": predictor.feature_version, "thresholds": predictor.thresholds}
        pd.to_pickle(data, cache)
        manifest.write_text(json.dumps(identity, indent=2))
    frame, rows = data["features"], data["rows"]
    masks = topic_masks(frame)
    count = sum(mask.astype(int) for mask in masks.values())
    summary = {"identity": identity, "model_version": data["model_version"],
               "feature_version": data["feature_version"], "rows": len(rows),
               "definition": "Eligible investigation topics under fixed feature rules, "
               "not confirmed fraud types or causal model explanations.", "populations": {}}
    for name, select in [("all", np.ones(len(rows), dtype=bool)),
                         ("fraud", rows.is_fraud == 1), ("nonfraud", rows.is_fraud == 0)]:
        counts = count[select]
        summary["populations"][name] = {
            "rows": int(select.sum()), "max_topics": int(counts.max()),
            "count_distribution": {str(k): int((counts == k).sum()) for k in range(len(TOPICS) + 1)},
            "above_three": int((counts > 3).sum()),
            "above_three_rate": float((counts > 3).mean()),
            "topic_counts": {k: int(mask[select].sum()) for k, mask in masks.items()},
            "combinations": dict(Counter(
                "+".join(t for t in TOPICS if masks[t].iat[i]) or "general_review"
                for i in np.flatnonzero(np.asarray(select)))),
        }
    (out / "real_rag_topic_distribution.json").write_text(
        json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps({k: {a: b for a, b in v.items() if a != "combinations"}
                      for k, v in summary["populations"].items()}, indent=2), flush=True)


if __name__ == "__main__":
    main()
