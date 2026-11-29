"""Drive the fixed-rate scoring SLO test against an isolated Compose project.

Run one Locust user. Set INGEST_API_KEY, SLO_DATABASE_URL, and optionally
SLO_CSV and SLO_OUTPUT_PATH. PostgreSQL must track commit timestamps.
"""

import json
import os
from collections import Counter, defaultdict
from datetime import UTC, datetime
from pathlib import Path
from time import perf_counter
from uuid import uuid4

import gevent
import numpy as np
import psycopg
from fraud_ml.features import load_rows, payload
from gevent.lock import Semaphore
from gevent.pool import Pool
from locust import HttpUser, constant, task

RATE = 20
WARMUP_SECONDS = 5
TEST_SECONDS = 60
COMPLETIONS = """
SELECT t.id, t.data->>'processing', s.data->>'processing',
       pg_xact_commit_timestamp(s.xmin), s.data->>'model_version', s.data->>'routing_version',
       (t.data->>'accepted_at')::timestamptz, o.published_at
FROM ingestion.transactions t
LEFT JOIN scoring.scoring_results s USING (id)
LEFT JOIN ingestion.outbox o ON o.event->>'transaction_id' = t.id
    AND o.event->>'event_type' = 'transaction.accepted'
WHERE t.id = ANY(%s)
"""


def latency_percentiles(samples):
    return dict(zip(("p50", "p95", "p99"), np.quantile(samples, (.50, .95, .99)))) if samples else {}


class ScoringLoad(HttpUser):
    wait_time = constant(1)

    def send_batch(self, bodies):
        workers = Pool(64)
        locks = defaultdict(Semaphore)
        responses = {}
        scheduled_start = perf_counter() + 0.05

        def send(body, scheduled):
            with locks[body["account_token"]]:
                dispatched = datetime.now(UTC)
                dispatch_offset = perf_counter() - scheduled_start
                with self.client.post("/transactions", json=body, timeout=10, catch_response=True) as response:
                    if response.status_code != 202:
                        response.failure(f"Expected HTTP 202, got {response.status_code}")
                    responses[body["transaction_id"]] = (
                        dispatched, dispatch_offset, scheduled - scheduled_start, response.status_code
                    )

        for index, body in enumerate(bodies):
            scheduled = scheduled_start + index / RATE
            gevent.sleep(max(0, scheduled - perf_counter()))
            workers.spawn(send, body, scheduled)
        workers.join(raise_error=True)
        return responses

    def await_results(self, database, responses):
        deadline = perf_counter() + 30
        while True:
            records = database.execute(COMPLETIONS, (list(responses),)).fetchall()
            pending = sum(row[1] == "accepted" or row[2] is None for row in records)
            if not pending or perf_counter() >= deadline:
                return records, pending
            gevent.sleep(0.25)

    @task
    def verify_slo(self):
        try:
            self.run_test()
        finally:
            gevent.spawn(self.environment.runner.stop)

    def run_test(self):
        self.client.headers["Authorization"] = f"Bearer {os.environ['INGEST_API_KEY']}"
        warmup_count = RATE * WARMUP_SECONDS
        rows = load_rows(os.environ.get("SLO_CSV", "datasets/fraudTest.csv"),
                         warmup_count + RATE * TEST_SECONDS)
        batch_id = "locust-" + uuid4().hex[:12] + "-"

        def transactions(batch, prefix):
            for row in batch.itertuples(index=False, name=None):
                body = payload(dict(zip(batch.columns, row, strict=True)), namespace=prefix)
                body["transaction_id"] = prefix + body["transaction_id"]
                yield body

        warmup = list(transactions(rows.iloc[:warmup_count], batch_id + "warmup-"))
        bodies = list(transactions(rows.iloc[warmup_count:], batch_id))
        with psycopg.connect(os.environ["SLO_DATABASE_URL"], autocommit=True) as database:
            if database.execute("SHOW track_commit_timestamp").fetchone() != ("on",):
                raise RuntimeError("Enable PostgreSQL track_commit_timestamp")
            _, pending = self.await_results(database, self.send_batch(warmup))
            if pending:
                raise RuntimeError(f"Warmup left {pending} transactions pending")
            self.environment.stats.reset_all()
            responses = self.send_batch(bodies)
            records, pending = self.await_results(database, responses)

        scored = [row for row in records if row[2] == "scored"]
        admission = []
        after_accept = []
        publish = []
        after_publish = []
        latencies = []
        windows = defaultdict(list)
        for transaction_id, _, _, committed, _, _, accepted, published in scored:
            dispatched, offset, _, _ = responses[transaction_id]
            if not dispatched <= accepted <= committed:
                raise RuntimeError(f"Request, admission and commit times disagree for {transaction_id}")
            elapsed = (committed - dispatched).total_seconds() * 1000
            latencies.append(elapsed)
            windows[int(offset // 5) * 5].append(elapsed)
            admission.append((accepted - dispatched).total_seconds() * 1000)
            after_accept.append((committed - accepted).total_seconds() * 1000)
            if published is not None:
                publish.append((published - accepted).total_seconds() * 1000)
                after_publish.append((committed - published).total_seconds() * 1000)
        statuses = Counter(status for _, _, _, status in responses.values())
        elapsed_dispatch = max(offset for _, offset, _, _ in responses.values()) + 1 / RATE
        result = {
            "tool": "Locust",
            "started_utc": min(dispatched for dispatched, _, _, _ in responses.values()).isoformat(),
            "warmup_seconds": WARMUP_SECONDS,
            "duration_seconds": TEST_SECONDS,
            "target_transactions_per_second": RATE,
            "actual_starts_per_second": len(responses) / elapsed_dispatch,
            "dispatch_lag_p95_ms": float(np.quantile(
                [(offset - scheduled) * 1000 for _, offset, scheduled, _ in responses.values()], .95
            )),
            "offered": len(responses),
            "started_in_window": sum(offset < TEST_SECONDS for _, offset, _, _ in responses.values()),
            "http_status": dict(statuses),
            "accepted": len(records),
            "scored": len(scored),
            "unscored": sum(row[2] == "unscored" for row in records),
            "pending": pending,
            "within_500_ms": sum(latency <= 500 for latency in latencies),
            "dispatch_to_postgres_commit_ms": latency_percentiles(latencies),
            "dispatch_to_accepted_ms": latency_percentiles(admission),
            "accepted_to_postgres_commit_ms": latency_percentiles(after_accept),
            "accepted_to_publisher_confirm_ms": latency_percentiles(publish),
            "publisher_confirm_to_postgres_commit_ms": latency_percentiles(after_publish),
            "per_five_seconds": [
                {"start_second": start, "count": len(samples),
                 "dispatch_to_postgres_commit_ms": latency_percentiles(samples)}
                for start, samples in sorted(windows.items())
            ],
            "model_version": sorted({row[4] for row in scored}),
            "routing_version": sorted({row[5] for row in scored}),
        }
        destination = Path(os.environ.get("SLO_OUTPUT_PATH", "output/locust-scoring-20rps.json"))
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
        print(json.dumps(result), flush=True)
