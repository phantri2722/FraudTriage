"""Replay Sparkov into asynchronous ingestion; report durable scoring latency separately."""

import argparse
import json
import os
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import httpx
import numpy as np
from dotenv import load_dotenv
from fraud_ml.features import load_rows, payload


def replay_one(client, row, timeout, id_prefix=""):
    body = payload(row, namespace=id_prefix)
    body["transaction_id"] = id_prefix + body["transaction_id"]
    submitted = time.monotonic()
    for attempt in range(4):
        try:
            response = client.post("/transactions", json=body)
            if response.status_code in {429, 502, 503, 504}:
                time.sleep(min(2 ** attempt, 5))
                continue
            response.raise_for_status()
            assert response.status_code == 202, "Use the event-driven API"
            break
        except httpx.TransportError:
            if attempt == 3:
                raise
            time.sleep(2 ** attempt)
    else:
        raise RuntimeError("Ingestion retry budget exhausted")
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        response = client.get(f"/transactions/{body['transaction_id']}")
        if response.status_code == 503:
            time.sleep(.25)
            continue
        response.raise_for_status()
        result = response.json()
        if result["processing"] in {"scored", "unscored", "invalid"}:
            result["observed_latency_ms"] = (time.monotonic() - submitted) * 1000
            return result
        time.sleep(.05)
    raise TimeoutError("Scoring polling deadline exceeded")


def main():
    load_dotenv()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--csv", default="datasets/fraudTest.csv")
    parser.add_argument("--limit", type=int, default=200)
    parser.add_argument("--url", default="http://127.0.0.1:8000")
    parser.add_argument("--concurrency", type=int, default=1,
                        help="Use 1 for exact historical replay; higher values may arrive late")
    parser.add_argument("--timeout", type=float, default=60)
    parser.add_argument("--id-prefix", default="", help="Unique run prefix for fresh load measurements")
    parser.add_argument("--rate", type=float, default=0, help="Target requests/second; zero is unpaced")
    args = parser.parse_args()
    if min(args.limit, args.concurrency, args.timeout) <= 0:
        parser.error("limit, concurrency and timeout must be positive")
    if args.rate < 0:
        parser.error("rate must not be negative")
    key = os.getenv("INGEST_API_KEY", "")
    if not key:
        parser.error("INGEST_API_KEY is required in environment or .env")
    counts, latencies, observed, errors = Counter(), [], [], []
    with httpx.Client(base_url=args.url.rstrip("/"), timeout=10,
                      headers={"Authorization": f"Bearer {key}"}) as client:
        client.get("/ready").raise_for_status()
        rows = [row for _, row in load_rows(args.csv, args.limit).iterrows()]

        started = time.monotonic()

        def run(item):
            index, row = item
            if args.rate:
                time.sleep(max(0, started + index / args.rate - time.monotonic()))
            try:
                return replay_one(client, row, args.timeout, args.id_prefix)
            except Exception as exc:
                return {"processing": "client_error", "error": type(exc).__name__}

        with ThreadPoolExecutor(max_workers=args.concurrency) as pool:
            for result in pool.map(run, enumerate(rows)):
                counts[result.get("risk") or result["processing"]] += 1
                if "scoring_latency_ms" in result:
                    latencies.append(result["scoring_latency_ms"])
                if "observed_latency_ms" in result:
                    observed.append(result["observed_latency_ms"])
                if result.get("error"):
                    errors.append(result["error"])
    report = {"counts": dict(counts), "errors": dict(Counter(errors)),
              "scope": "accepted_at to durable scoring; excludes brief latency",
              "p95_ms": float(np.quantile(latencies, .95)) if latencies else None,
              "p99_ms": float(np.quantile(latencies, .99)) if latencies else None,
              "observed_terminal_p95_ms": float(np.quantile(observed, .95)) if observed else None,
              "observed_scope": "Client submission through observing durable result; includes polling lag",
              "scoring_scope_note": "Stored scoring timestamp is taken immediately before result commit",
              "elapsed_seconds": time.monotonic() - started,
              "target_rate": args.rate, "id_prefix": args.id_prefix,
              "concurrency": args.concurrency}
    Path("reports").mkdir(exist_ok=True)
    Path("reports/replay.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))
    if errors:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
