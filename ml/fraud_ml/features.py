"""Features available at transaction time; no identity, label or future history."""

import numpy as np
import pandas as pd

FEATURE_VERSION = "baseline-amt-category-hour-v1"
FEATURES = ["amt", "category", "trans_time"]
NUMERIC = ["amt", "trans_time"]
CATEGORICAL = ["category"]
INPUT_COLUMNS = [
    "trans_date_trans_time",
    "amt",
    "category",
    "lat",
    "long",
    "merch_lat",
    "merch_long",
]
DATA_COLUMNS = ["trans_num", *INPUT_COLUMNS, "is_fraud"]


def features(rows: pd.DataFrame) -> pd.DataFrame:
    return prepare_features(rows)


def prepare_features(transactions):
    """Use the same three inputs and feature order as the upstream baseline."""
    frame = transactions[["amt", "category"]].copy()
    time = pd.to_datetime(transactions["trans_date_trans_time"], format="mixed", errors="raise")
    frame["trans_time"] = time.dt.hour
    return frame[FEATURES]


def load_rows(path: str, limit: int) -> pd.DataFrame:
    rows = pd.read_csv(path, usecols=DATA_COLUMNS, nrows=limit)
    rows["trans_date_trans_time"] = pd.to_datetime(rows["trans_date_trans_time"])
    if rows["trans_num"].duplicated().any():
        raise ValueError("Duplicate transaction IDs in dataset")
    if not rows["is_fraud"].isin([0, 1]).all():
        raise ValueError("Labels must be 0 or 1")
    numeric = rows[["amt", "lat", "long", "merch_lat", "merch_long"]]
    if not np.isfinite(numeric.to_numpy(dtype=float)).all() or (rows["amt"] <= 0).any():
        raise ValueError("Invalid numeric input")
    for col in ["lat", "merch_lat"]:
        if (rows[col].abs() > 90).any():
            raise ValueError("Invalid latitude")
    for col in ["long", "merch_long"]:
        if (rows[col].abs() > 180).any():
            raise ValueError("Invalid longitude")
    if rows.isna().any().any():
        raise ValueError("Missing input")
    return rows.sort_values(["trans_date_trans_time", "trans_num"]).reset_index(drop=True)


def payload(row) -> dict:
    """Explicit allowlist: labels and direct identifiers never reach scoring API."""
    return {
        "transaction_id": str(row["trans_num"]),
        **{
            key: str(row[key]) if key == "trans_date_trans_time" else row[key]
            for key in INPUT_COLUMNS
        },
    }
