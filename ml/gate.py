"""Compare an ML candidate with the deployed baseline on the same frozen dataset."""

import argparse
import json
import math
from pathlib import Path


def compare(candidate: dict, baseline: dict, *, min_ap_gain: float,
            max_recall_loss: float, max_review_rate: float) -> dict:
    if candidate["evaluation_dataset_sha256"] != baseline["evaluation_dataset_sha256"]:
        raise ValueError("Candidate and baseline must use the same evaluation dataset")
    if candidate["rows"] != baseline["rows"]:
        raise ValueError("Candidate and baseline must evaluate the same number of rows")
    current = candidate["metrics"]
    previous = baseline["metrics"]
    values = {
        "candidate_ap": current["pr_auc_average_precision"],
        "baseline_ap": previous["pr_auc_average_precision"],
        "candidate_recall_top1pct": current["recall_at_top1pct"],
        "baseline_recall_top1pct": previous["recall_at_top1pct"],
        "candidate_review_rate": current["routing"]["review_rate"],
    }
    if not all(isinstance(value, (int, float)) and math.isfinite(value)
               and 0 <= value <= 1 for value in values.values()):
        raise ValueError("Metrics must be finite fractions in [0, 1]")
    checks = {
        "ap_gain": values["candidate_ap"] - values["baseline_ap"] >= min_ap_gain,
        "recall_loss": values["candidate_recall_top1pct"]
        >= values["baseline_recall_top1pct"] - max_recall_loss,
        "review_capacity": values["candidate_review_rate"] <= max_review_rate,
    }
    return {"passed": all(checks.values()), "checks": checks, "metrics": values,
            "evaluation_dataset_sha256": candidate["evaluation_dataset_sha256"]}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--candidate", type=Path, required=True)
    parser.add_argument("--baseline", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--min-ap-gain", type=float, required=True)
    parser.add_argument("--max-recall-loss", type=float, required=True)
    parser.add_argument("--max-review-rate", type=float, required=True)
    args = parser.parse_args()
    if any(not math.isfinite(value) or value < 0 or value > 1 for value in
           [args.min_ap_gain, args.max_recall_loss, args.max_review_rate]):
        parser.error("Gate values must be fractions in [0, 1]")
    result = compare(json.loads(args.candidate.read_text(encoding="utf-8")),
                     json.loads(args.baseline.read_text(encoding="utf-8")),
                     min_ap_gain=args.min_ap_gain,
                     max_recall_loss=args.max_recall_loss,
                     max_review_rate=args.max_review_rate)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result))
    if not result["passed"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
