"""Replay real Sparkov data through FastAPI without storing transactions."""

import argparse
import json
import time
from collections import Counter
from pathlib import Path

import numpy as np
from app.main import create_app
from fastapi.testclient import TestClient
from fraud_ml.features import load_rows, payload


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--limit", type=int, default=1000)
    args = parser.parse_args()
    if args.limit < 1:
        parser.error("--limit must be positive")
    rows = load_rows("datasets/fraudTest.csv", args.limit)
    latencies, counts = [], Counter()
    report = {
        "rows": len(rows),
        "persistence": "none",
        "latency_scope": "TestClient HTTP + feature calculation + ML scoring + routing",
    }
    with TestClient(create_app()) as client:
        assert client.get("/ready").status_code == 200, "Train the model first"
        for _, row in rows.iterrows():
            started = time.perf_counter()
            response = client.post("/transactions", json=payload(row))
            latencies.append((time.perf_counter() - started) * 1000)
            assert response.status_code == 200, response.text
            result = response.json()
            assert result["processing"] == "scored", result
            assert result["review_required"] == (result["risk"] in {"medium", "high"})
            counts[result["risk"]] += 1
        sample = payload(rows.iloc[0])
        assert client.post("/transactions", json={**sample, "is_fraud": 1}).status_code == 422
        assert client.post("/transactions", json={**sample, "amt": -1}).status_code == 422

        class BrokenPredictor:
            version = "injected-failure"
            routing_version = "demo"

            def score(self, transaction):
                raise TimeoutError("Injected ML failure")

        client.app.state.predictor = BrokenPredictor()
        failure = client.post("/transactions", json=sample).json()
        assert failure["processing"] == "unscored" and failure["risk"] is None
        assert failure["review_required"] is True
        client.app.state.predictor = None
        assert client.get("/ready").status_code == 503
        assert client.post("/transactions", json=sample).json()["processing"] == "unscored"
        assert not hasattr(client.app.state, "engine")
    report["checks"] = [
        "routing and review flag",
        "label rejected",
        "negative amount rejected",
        "ML error becomes unscored",
        "missing model becomes unscored",
        "no database initialized",
    ]
    report["routing"] = dict(counts)
    report["p95_ms"] = float(np.quantile(latencies, 0.95))
    report["max_ms"] = max(latencies)
    Path("reports").mkdir(exist_ok=True)
    Path("reports/demo_run.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
