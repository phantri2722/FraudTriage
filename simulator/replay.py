"""Replay test transactions in chronological order, one JSON line at a time."""

import argparse
import json
import math
import sys
import time
from pathlib import Path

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


def replay(transactions, interval):
    """Print the first event immediately, then wait between subsequent events."""
    for index, transaction in enumerate(transactions.itertuples(index=False)):
        if index > 0:
            time.sleep(interval)

        event = {
            "trans_num": transaction.trans_num,
            "trans_date_trans_time": transaction.trans_date_trans_time,
            "amt": transaction.amt,
            "category": transaction.category,
        }
        print(json.dumps(event, allow_nan=False), flush=True)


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
    args = parser.parse_args()
    if args.limit < 0:
        parser.error("--limit must be zero or a positive integer.")
    if not math.isfinite(args.interval) or args.interval < 0:
        parser.error("--interval must be a finite, non-negative number.")

    try:
        transactions = load_transactions(args.csv, args.limit)
        print(
            f"Replaying {len(transactions):,} transactions; "
            f"waiting {args.interval:g} seconds between events.",
            file=sys.stderr,
        )
        replay(transactions, args.interval)
    except KeyboardInterrupt:
        print("\nReplay stopped.", file=sys.stderr)
        return 130
    except (OSError, ValueError) as error:
        parser.exit(1, f"Replay failed: {error}\n")
    print("Replay finished.", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
