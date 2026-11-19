"""Select training or reuse by comparing with the last successful app release."""

import argparse
import json
import re
import subprocess
from pathlib import Path


def is_ml_path(path: str) -> bool:
    if path.startswith("ml/"):
        return not path.startswith(("ml/tests/", "ml/notebooks/")) and not path.endswith(".md")
    return path.startswith("backend/app/scoring/") or path in {
        "scripts/download_data.py", "Dockerfile",
        "pyproject.toml", "backend/pyproject.toml", "uv.lock", ".python-version",
    }


def release_plan(champion: dict, head: str, *, force_train: bool = False) -> dict:
    if not re.fullmatch(r"[0-9a-f]{40}", head):
        raise ValueError("Head must be a full lowercase Git SHA")
    baseline = champion.get("release_id", "")
    model = champion.get("model_release_id", baseline)
    for value in (head, baseline, model):
        if value and not re.fullmatch(r"[0-9a-f]{40}", value):
            raise ValueError("Release IDs must be full lowercase Git SHAs")
    if champion and (not baseline or not model):
        raise ValueError("Champion must identify both app and model releases")
    train = force_train or not champion
    reason = "Forced training" if force_train else "No production model yet"
    if not train:
        exists = subprocess.run(["git", "cat-file", "-e", f"{baseline}^{{commit}}"],
                                capture_output=True).returncode == 0
        if not exists:
            train, reason = True, "Previous release commit unavailable; train conservatively"
        else:
            changed = subprocess.run(
                ["git", "diff", "--no-renames", "--name-only", baseline, head],
                check=True, capture_output=True, text=True,
            ).stdout.splitlines()
            ml_changes = [path for path in changed if is_ml_path(path)]
            train = bool(ml_changes)
            reason = "ML inputs changed: " + ", ".join(ml_changes) if train else "Reuse production model"
    return {"train": train, "reason": reason, "model_release_id": head if train else model,
            "baseline_release_id": baseline, "baseline_model_release_id": model}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--champion", type=Path, required=True)
    parser.add_argument("--head", required=True)
    parser.add_argument("--force-train", action="store_true")
    args = parser.parse_args()
    plan = release_plan(json.loads(args.champion.read_text()), args.head,
                        force_train=args.force_train)
    Path("release-plan.json").write_text(json.dumps(plan, indent=2) + "\n")
    print(json.dumps(plan))


if __name__ == "__main__":
    main()
