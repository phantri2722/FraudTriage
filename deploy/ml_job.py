"""Cloud Run Job entrypoint: download the fixed Sparkov dataset and train a versioned artifact."""

import os
import subprocess
from pathlib import Path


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
        return
    subprocess.run(["python", "scripts/download_data.py", "--directory", str(data)], check=True)
    subprocess.run([
        "python", "ml/train.py", "--train-csv", str(data / "fraudTrain.csv"),
        "--test-csv", str(data / "fraudTest.csv"),
        "--artifact", str(output / "model.joblib"),
        "--report", str(output / "ml_metrics.json"),
    ], check=True)


if __name__ == "__main__":
    main()
