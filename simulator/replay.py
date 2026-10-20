"""Replay test transactions in chronological order, one JSON line at a time."""

import argparse
import json
import math
import sys
import time
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import urlparse
from urllib.request import Request, urlopen

import pandas as pd

DEFAULT_CSV = Path(__file__).resolve().parents[1] / "datasets" / "fraudTest.csv"
COLUMNS = ["trans_num", "trans_date_trans_time", "amt", "category"]


def load_transactions(csv_path, limit):
    """Read only event fields; keep labels in the original CSV for evaluation."""
    transactions = pd.read_csv(
        csv_path,
        usecols=COLUMNS,
        dtype={"trans_num": str, "category": str, "amt": float},
    )
    transactions["trans_date_trans_time"] = pd.to_datetime(
        transactions["trans_date_trans_time"], format="%Y-%m-%d %H:%M:%S"
    )
    if transactions.isna().any().any():
        raise ValueError("Transactions must not have missing event fields.")
    if not transactions["amt"].map(math.isfinite).all() or (transactions["amt"] < 0).any():
        raise ValueError("Transaction amounts must be finite and non-negative.")

    # Sort before selecting a sample. Tied timestamps keep their CSV order.
    transactions = transactions.sort_values("trans_date_trans_time", kind="stable")
    if limit:
        transactions = transactions.head(limit)
    transactions["trans_date_trans_time"] = transactions["trans_date_trans_time"].dt.strftime(
        "%Y-%m-%d %H:%M:%S"
    )
    return transactions


def send_transaction(event, url, timeout):
    """Send one transaction and wait for its prediction before continuing."""
    request = Request(
        url,
        data=json.dumps(event, allow_nan=False).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urlopen(request, timeout=timeout) as response:
            return json.load(response)
    except HTTPError as error:
        detail = error.read().decode("utf-8", errors="replace")
        raise ValueError(f"Transaction {event['trans_num']}: HTTP {error.code}: {detail}") from error
    except OSError as error:
        raise OSError(f"Transaction {event['trans_num']}: request failed: {error}") from error


def replay(transactions, interval, url=None, timeout=10):
    """Print events or API predictions, waiting between transactions."""
    for index, transaction in enumerate(transactions.itertuples(index=False)):
        if index > 0:
            time.sleep(interval)

        event = {
            "trans_num": transaction.trans_num,
            "trans_date_trans_time": transaction.trans_date_trans_time,
            "amt": transaction.amt,
            "category": transaction.category,
        }
        result = send_transaction(event, url, timeout) if url else event
        print(json.dumps(result, allow_nan=False), flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--csv", type=Path, default=DEFAULT_CSV, help="Path to the test CSV.")
    parser.add_argument(
        "--limit", type=int, default=20, help="Number of transactions (default: 20; 0 means all)."
    )
    parser.add_argument(
        "--interval", type=float, default=1.0,
        help="Seconds between transactions (default: 1; 0 means no waiting).",
    )
    parser.add_argument(
        "--url", help="Scoring endpoint, for example http://127.0.0.1:8000/transactions/score."
    )
    parser.add_argument(
        "--timeout", type=float, default=10, help="HTTP timeout in seconds (default: 10)."
    )
    args = parser.parse_args()
    if args.limit < 0:
        parser.error("--limit must be zero or a positive integer.")
    if not math.isfinite(args.interval) or args.interval < 0:
        parser.error("--interval must be a finite, non-negative number.")
    if not math.isfinite(args.timeout) or args.timeout <= 0:
        parser.error("--timeout must be a finite, positive number.")
    if args.url:
        parsed_url = urlparse(args.url)
        if parsed_url.scheme not in {"http", "https"} or not parsed_url.netloc:
            parser.error("--url must be an HTTP or HTTPS URL.")

    try:
        transactions = load_transactions(args.csv, args.limit)
        print(
            f"Replaying {len(transactions):,} transactions; "
            f"waiting {args.interval:g} seconds between events.",
            file=sys.stderr,
        )
        replay(transactions, args.interval, args.url, args.timeout)
    except KeyboardInterrupt:
        print("\nReplay stopped.", file=sys.stderr)
        return 130
    except (OSError, ValueError) as error:
        parser.exit(1, f"Replay failed: {error}\n")
    print("Replay finished.", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
