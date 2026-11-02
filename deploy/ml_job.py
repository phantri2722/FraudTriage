"""Cloud Run Job entrypoint: download the fixed Sparkov dataset and train a versioned artifact."""

import json
import math
import os
import subprocess
from pathlib import Path

from ml.gate import compare


def main() -> None:
    release_id = os.environ["RELEASE_ID"]
    if len(release_id) != 40 or any(c not in "0123456789abcdef" for c in release_id):
        raise ValueError("RELEASE_ID must be a full lowercase Git commit SHA")
    root = Path("/mnt/ml")
    data = root / "data" / "sparkov-v1"
    output = root / "runs" / release_id
    if (output / "model.joblib").exists():
        if not (output / "model.joblib.sha256").exists() or not (output / "ml_metrics.json").exists():
            raise FileExistsError("Release artifact is incomplete; inspect before retrying")
        print(f"Release artifact already exists: {output}")
    else:
        subprocess.run(["python", "scripts/download_data.py", "--directory", str(data)], check=True)
        subprocess.run([
            "python", "ml/train.py", "--train-csv", str(data / "fraudTrain.csv"),
            "--test-csv", str(data / "fraudTest.csv"),
            "--artifact", str(output / "model.joblib"),
            "--report", str(output / "ml_metrics.json"), "--skip-test-report",
        ], check=True)
    evaluation = output / "candidate_evaluation.json"
    subprocess.run(["python", "ml/evaluate.py", "--artifact", str(output / "model.joblib"),
                    "--csv", str(data / "fraudTest.csv"), "--output", str(evaluation)], check=True)
    candidate = json.loads(evaluation.read_text(encoding="utf-8"))
    max_review_rate = float(os.environ["ML_MAX_REVIEW_RATE"])
    if not math.isfinite(max_review_rate) or not 0 <= max_review_rate <= 1:
        raise ValueError("ML_MAX_REVIEW_RATE must be a fraction in [0, 1]")
    champion = root / "champion.json"
    if champion.exists():
        pointer = json.loads(champion.read_text(encoding="utf-8"))
        old_release = pointer["release_id"]
        if len(old_release) != 40 or any(c not in "0123456789abcdef" for c in old_release):
            raise ValueError("Invalid champion release ID")
        old_artifact = root / "runs" / old_release / "model.joblib"
        baseline_file = output / "baseline_evaluation.json"
        subprocess.run(["python", "ml/evaluate.py", "--artifact", str(old_artifact),
                        "--csv", str(data / "fraudTest.csv"), "--output", str(baseline_file)],
                       check=True)
        baseline = json.loads(baseline_file.read_text(encoding="utf-8"))
        result = compare(candidate, baseline, min_ap_gain=0,
                         max_recall_loss=0.02, max_review_rate=max_review_rate)
        result["baseline_release_id"] = old_release
    else:
        metrics = candidate["metrics"]
        checks = {"initial_ap": metrics["pr_auc_average_precision"] >= 0.5,
                  "initial_recall": metrics["recall_at_top1pct"] >= 0.5,
                  "review_capacity": metrics["routing"]["review_rate"] <= max_review_rate}
        result = {"passed": all(checks.values()), "checks": checks,
                  "evaluation_dataset_sha256": candidate["evaluation_dataset_sha256"],
                  "baseline_release_id": None}
    (output / "gate.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    if not result["passed"]:
        raise SystemExit("ML promotion gate failed")


if __name__ == "__main__":
    main()
