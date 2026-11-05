"""Promotion checks on a frozen labeled dataset and the actual review route."""

import argparse
import json
import math
from pathlib import Path

# Demo-dataset floors anchored to the first full-test champion (2026-11-05).
MIN_AP = 0.70
MIN_TOP1_RECALL = 0.85
MIN_ROUTING_RECALL = 0.95
MAX_ROUTING_RECALL_LOSS = 0.01
MAX_TOP1_RECALL_LOSS = 0.02
MAX_FALSE_POSITIVE_INCREASE = 0.10


def _values(report: dict) -> dict:
    metrics = report["metrics"]
    routing = metrics["routing"]
    rows = report["rows"]
    frauds = metrics["fraud_count"]
    found = routing["frauds_found"]
    missed = routing["frauds_missed"]
    false_positives = routing["false_positives"]
    review_count = routing["review_count"]
    top1_count = metrics["top1pct_count"]
    top1_found = metrics["frauds_found_at_top1pct"]
    if (not isinstance(rows, int) or isinstance(rows, bool) or rows <= 0
            or not isinstance(frauds, int) or isinstance(frauds, bool)
            or not 0 < frauds < rows):
        raise ValueError("Evaluation needs rows and fraud_count with both classes")
    if any(not isinstance(v, int) or isinstance(v, bool) or v < 0
           for v in (found, missed, false_positives, review_count, top1_count, top1_found)):
        raise ValueError("Routing counts must be nonnegative integers")
    if (found + missed != frauds or found + false_positives != review_count
            or false_positives > rows - frauds or review_count > rows
            or top1_count != math.ceil(rows * .01)
            or top1_found > min(top1_count, frauds)):
        raise ValueError("Routing counts do not reconcile")
    values = {
        # Older frozen reports used this misleading key for AP, never for PR-AUC.
        "ap": (metrics["average_precision"] if "average_precision" in metrics
               else metrics["pr_auc_average_precision"]),
        "top1_recall": metrics["recall_at_top1pct"],
        "routing_recall": routing["review_recall"],
        "routing_precision": routing["review_precision"],
        "review_rate": routing["review_rate"],
        "false_positives_per_1000": routing["false_positives_per_1000"],
        "fraud_count": frauds,
        "frauds_missed": missed,
        "review_count": review_count,
    }
    if any(not isinstance(v, (int, float)) or isinstance(v, bool)
           or not math.isfinite(v) for v in values.values()):
        raise ValueError("Metrics must be finite numbers")
    if any(not 0 <= values[key] <= 1 for key in
           ("ap", "top1_recall", "routing_recall", "routing_precision", "review_rate")):
        raise ValueError("Rates must be fractions in [0, 1]")
    if (not math.isclose(values["top1_recall"], top1_found / frauds, abs_tol=1e-12)
            or not math.isclose(values["routing_recall"], found / frauds, abs_tol=1e-12)
            or not math.isclose(values["review_rate"], review_count / rows, abs_tol=1e-12)
            or not math.isclose(values["routing_precision"],
                                found / review_count if review_count else 0, abs_tol=1e-12)
            or not math.isclose(values["false_positives_per_1000"],
                                false_positives * 1000 / rows, abs_tol=1e-9)):
        raise ValueError("Rates do not reconcile with routing counts")
    return values


def initial(candidate: dict, *, max_review_rate: float) -> dict:
    if not math.isfinite(max_review_rate) or not 0 <= max_review_rate <= 1:
        raise ValueError("Maximum review rate must be a fraction in [0, 1]")
    values = _values(candidate)
    checks = {
        "minimum_ap": values["ap"] >= MIN_AP,
        "minimum_top1_recall": values["top1_recall"] >= MIN_TOP1_RECALL,
        "minimum_routing_recall": values["routing_recall"] >= MIN_ROUTING_RECALL,
        "review_capacity": values["review_rate"] <= max_review_rate,
    }
    return {"passed": all(checks.values()), "checks": checks, "metrics": values,
            "evaluation_dataset_sha256": candidate["evaluation_dataset_sha256"]}


def compare(candidate: dict, baseline: dict, *, max_review_rate: float) -> dict:
    if candidate["evaluation_dataset_sha256"] != baseline["evaluation_dataset_sha256"]:
        raise ValueError("Candidate and baseline must use the same evaluation dataset")
    if candidate["rows"] != baseline["rows"]:
        raise ValueError("Candidate and baseline must evaluate the same number of rows")
    current = _values(candidate)
    previous = _values(baseline)
    if current["fraud_count"] != previous["fraud_count"]:
        raise ValueError("Candidate and baseline must have the same fraud count")
    checks = initial(candidate, max_review_rate=max_review_rate)["checks"]
    checks.update({
        "ap_not_worse": current["ap"] >= previous["ap"] - 1e-12,
        "top1_recall_loss": current["top1_recall"]
        >= previous["top1_recall"] - MAX_TOP1_RECALL_LOSS,
        "routing_recall_loss": current["routing_recall"]
        >= previous["routing_recall"] - MAX_ROUTING_RECALL_LOSS,
        "false_positive_burden": current["false_positives_per_1000"]
        <= previous["false_positives_per_1000"] * (1 + MAX_FALSE_POSITIVE_INCREASE),
    })
    return {"passed": all(checks.values()), "checks": checks,
            "candidate_metrics": current, "baseline_metrics": previous,
            "evaluation_dataset_sha256": candidate["evaluation_dataset_sha256"]}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--candidate", type=Path, required=True)
    parser.add_argument("--baseline", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--max-review-rate", type=float, required=True)
    args = parser.parse_args()
    if not math.isfinite(args.max_review_rate) or not 0 <= args.max_review_rate <= 1:
        parser.error("Maximum review rate must be a fraction in [0, 1]")
    candidate = json.loads(args.candidate.read_text(encoding="utf-8"))
    result = (compare(candidate, json.loads(args.baseline.read_text(encoding="utf-8")),
                      max_review_rate=args.max_review_rate)
              if args.baseline else initial(candidate, max_review_rate=args.max_review_rate))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result))
    if not result["passed"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
