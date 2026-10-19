"""Replay real Sparkov transactions into an already-running API; no labels sent."""

import argparse
import json
import time
from collections import Counter
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from fraud_ml.features import load_rows, payload


def require_ready(url):
    try:
        with urlopen(f"{url}/ready", timeout=10) as response:
            if json.load(response).get("model"):
                return
    except HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")
        raise SystemExit(
            f"API model is not ready (HTTP {exc.code}): {detail}\n"
            "Run: uv run --locked python ml/train.py\n"
            "Then restart the API using: uv run --locked --package fraudtriage-backend "
            "uvicorn app.main:app --reload\n"
            "Check the API terminal for the model loading error. "
            "Use --allow-unscored only to test ML failure fallback."
        ) from exc
    except (URLError, TimeoutError) as exc:
        raise SystemExit(f"Cannot connect to API at {url}. Start the API first. ({exc})") from exc
    raise SystemExit("API reports model=false. Check model loading in the API terminal.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--csv", default="datasets/fraudTest.csv")
    parser.add_argument("--limit", type=int, default=200)
    parser.add_argument("--url", default="http://127.0.0.1:8000")
    parser.add_argument("--delay", type=float, default=0, help="Seconds between requests")
    parser.add_argument(
        "--allow-unscored",
        action="store_true",
        help="Skip model readiness check to test ML failure fallback",
    )
    args = parser.parse_args()
    if args.limit < 1 or args.delay < 0:
        parser.error("--limit must be positive and --delay must be nonnegative")
    args.url = args.url.rstrip("/")
    if not args.allow_unscored:
        require_ready(args.url)
    counts = Counter()
    errors = Counter()
    for _, row in load_rows(args.csv, args.limit).iterrows():
        request = Request(
            f"{args.url}/transactions",
            data=json.dumps(payload(row)).encode(),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urlopen(request, timeout=30) as response:
                result = json.load(response)
                counts[result["risk"] or result["processing"]] += 1
                if result.get("error"):
                    errors[result["error"]] += 1
        except HTTPError as exc:
            counts[f"http_{exc.code}"] += 1
        if args.delay:
            time.sleep(args.delay)
    print(json.dumps(dict(counts), indent=2))
    if errors:
        print("Scoring errors:")
        print(json.dumps(dict(errors), indent=2))


if __name__ == "__main__":
    main()
