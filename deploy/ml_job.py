"""Cloud Run Job entrypoint: download the fixed Sparkov dataset and train a versioned artifact."""

import json
import math
import os
import subprocess
from pathlib import Path

from ml.evaluate import file_sha256
from ml.gate import compare, initial


def main() -> None:
    release_id = os.environ["RELEASE_ID"]
    if len(release_id) != 40 or any(c not in "0123456789abcdef" for c in release_id):
        raise ValueError("RELEASE_ID must be a full lowercase Git commit SHA")
    root = Path("/mnt/ml")
    data = root / "data" / "sparkov-v1"
    output = root / "runs" / release_id
    # A resumed release still needs the same full CSV for both artifact versions.
    if not all((data / name).is_file() for name in ("fraudTrain.csv", "fraudTest.csv")):
        subprocess.run(["python", "scripts/download_data.py", "--directory", str(data)], check=True)
    if (output / "model.joblib").exists():
        if not (output / "model.joblib.sha256").exists() or not (output / "ml_metrics.json").exists():
            raise FileExistsError("Release artifact is incomplete; inspect before retrying")
        print(f"Release artifact already exists: {output}")
    else:
        subprocess.run([
            "python", "ml/train.py", "--train-csv", str(data / "fraudTrain.csv"),
            "--test-csv", str(data / "fraudTest.csv"),
            "--artifact", str(output / "model.joblib"),
            "--report", str(output / "ml_metrics.json"), "--skip-test-report",
            "--threads", "4",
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
        old_release = pointer.get("model_release_id", pointer["release_id"])
        if len(old_release) != 40 or any(c not in "0123456789abcdef" for c in old_release):
            raise ValueError("Invalid champion release ID")
        old_artifact = root / "runs" / old_release / "model.joblib"
        baseline_file = old_artifact.with_name("candidate_evaluation.json")
        baseline = json.loads(baseline_file.read_text(encoding="utf-8"))
        if (baseline["evaluation_dataset_sha256"] != candidate["evaluation_dataset_sha256"]
                or baseline["artifact_sha256"] != file_sha256(old_artifact)):
            raise ValueError("Saved champion evaluation does not match the test CSV and artifact")
        (output / "baseline_evaluation.json").write_text(
            json.dumps(baseline, indent=2) + "\n", encoding="utf-8")
        result = compare(candidate, baseline, max_review_rate=max_review_rate)
        result["baseline_release_id"] = old_release
    else:
        result = initial(candidate, max_review_rate=max_review_rate)
        result["baseline_release_id"] = None
    (output / "gate.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    if not result["passed"]:
        raise SystemExit("ML promotion gate failed")


if __name__ == "__main__":
    main()
