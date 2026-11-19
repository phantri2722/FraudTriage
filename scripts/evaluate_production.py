"""Export and optionally judge captured production briefs without regenerating them.

Uses the Cases role. No provider calls unless --judge is explicitly supplied.
"""

import argparse
import asyncio
import json
import sys
from datetime import datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "backend"))

from app.core.config import settings  # noqa: E402
from app.core.db import database, now  # noqa: E402
from app.monitoring.models import BriefSnapshot, EvaluationRun  # noqa: E402
from app.monitoring.service import digest, lock  # noqa: E402
from sqlalchemy import select  # noqa: E402

from evaluation.inputs import JUDGE_INPUT_VERSION, generation_sample  # noqa: E402


def capture(session, start: datetime, end: datetime, limit: int) -> dict:
    query = select(BriefSnapshot).where(BriefSnapshot.created_at >= start,
                                        BriefSnapshot.created_at < end,
                                        BriefSnapshot.data["status"].as_string() == "completed")
    # A reproducible random ordering, independent of user feedback or observed quality.
    rows = sorted(session.scalars(query), key=lambda row: digest([end.date().isoformat(), row.id]))
    cases = []
    for snapshot in rows[:limit]:
        brief = snapshot.data["brief"]
        row = {"case_id": snapshot.id, "transaction_id": snapshot.transaction_id,
               "snapshot_hash": snapshot.data["snapshot_hash"],
               "evidence": brief.get("evidence_snapshot"), "brief": brief}
        try:
            sample = generation_sample(row)
            row["captured_input_sha256"] = sample["sha256"]
        except (ValueError, KeyError, TypeError):
            row.pop("brief")
            row["capture_error"] = "Missing or inconsistent captured generation call"
        cases.append(row)
    return {"identity": {
        "source": "cases-production-snapshots-v1", "judge_input_version": JUDGE_INPUT_VERSION,
        "evaluator_version": "production-snapshot-evaluation-v1",
        "evaluation_code_sha256": digest([(ROOT / name).read_text(encoding="utf-8") for name in (
            "evaluation/inputs.py", "evaluation/vertex_judge.py", "scripts/evaluate_rag.py")]),
        "window_start": start.isoformat(), "window_end": end.isoformat(),
        "limit": limit, "eligible": len(rows), "judge_model": settings().ragas_judge_model,
        "sampling_policy": "daily-hash-order-v1", "dataset_sha256": digest([
            (row["case_id"], row["snapshot_hash"]) for row in cases]),
    }, "cases": cases}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--days", type=int, default=1)
    parser.add_argument("--limit", type=int, default=20)
    parser.add_argument("--end", help="ISO timestamp with timezone; use the same end for resume")
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--judge", action="store_true", help="Call configured paid evaluation providers")
    parser.add_argument("--resume", action="store_true")
    args = parser.parse_args()
    if not 1 <= args.days <= 90 or not 1 <= args.limit <= 100:
        parser.error("days must be 1–90; limit must be 1–100")
    end = datetime.fromisoformat(args.end) if args.end else now().replace(
        hour=0, minute=0, second=0, microsecond=0)
    if end.tzinfo is None:
        parser.error("--end needs an explicit timezone")
    engine, factory = database(settings().database_url)
    try:
        with factory() as session:
            report = capture(session, end-timedelta(days=args.days), end, args.limit)
        if args.resume:
            previous = json.loads(args.output.read_text(encoding="utf-8"))
            if previous["identity"] != report["identity"]:
                raise ValueError("Resume identity changed; use the original end/window/judge/snapshots")
            # Retain cached scores only; always use immutable source snapshots from the DB.
            old_rows = {row["case_id"]: row for row in previous["cases"]}
            for row in report["cases"]:
                old = old_rows[row["case_id"]]
                for key in ("ragas", "ragas_partial", "judge_user_input", "judge_input_sha256",
                            "judge_error", "judge_error_detail", "previous_judge_failures"):
                    if key in old:
                        row[key] = old[key]
        from scripts.evaluate_rag import METRICS, judge_rows, save
        if args.judge:
            asyncio.run(judge_rows(report, args.output, workers=2))
        save(report, args.output)
        data = {"kind": "production-rag-judge" if args.judge else "production-rag-capture",
                "identity": report["identity"], "summary": report["summary"],
                "output": str(args.output), "generated_at": now().isoformat(),
                "judge_usage": report.get("judge_usage_this_run"),
                "results": [{key: row[key] for key in (
                    "case_id", "transaction_id", "captured_input_sha256", "ragas", "judge_error",
                    "capture_error") if key in row} for row in report["cases"]],
                "metrics": METRICS if args.judge else [],
                "judge_error_count": sum("judge_error" in row for row in report["cases"]),
                "capture_error_count": sum("capture_error" in row for row in report["cases"])}
        identity = digest([data["kind"], data["identity"]])
        with factory.begin() as session:
            lock(session, "production-evaluation")
            existing = session.get(EvaluationRun, identity)
            if existing:
                existing.data = data
                existing.version += 1
            else:
                session.add(EvaluationRun(id=identity, data=data))
        print(json.dumps({"samples": len(report["cases"]), "summary": report["summary"],
                          "judge_errors": data["judge_error_count"],
                          "capture_errors": data["capture_error_count"]}))
    finally:
        engine.dispose()


if __name__ == "__main__":
    main()
