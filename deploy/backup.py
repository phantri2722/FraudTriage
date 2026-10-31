"""Back up the application database using pg_dump without putting credentials in command arguments."""

import argparse
import json
import subprocess
from datetime import UTC, datetime
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", default="artifacts/backups")
    args = parser.parse_args()
    target = Path(args.output) / datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
    target.mkdir(parents=True, exist_ok=False)
    for owner in ["fraudtriage"]:
        with (target / f"{owner}.dump").open("wb") as output:
            subprocess.run(["docker", "compose", "exec", "-T", "postgres", "pg_dump",
                            "-U", "admin", "-Fc", owner], stdout=output, check=True)
    (target / "manifest.json").write_text(json.dumps({
        "databases": ["fraudtriage"],
        "consistency": "Single application database snapshot",
        "excludes": ["RabbitMQ volume", "model artifacts", "local .env"],
    }, indent=2), encoding="utf-8")
    print(f"Database backups written to {target}")


if __name__ == "__main__":
    main()
