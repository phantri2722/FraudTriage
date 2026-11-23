"""Causal features shared by training and online scoring; tokens only group history."""

import hashlib

import numpy as np
import pandas as pd

LEGACY_VERSION = "baseline-amt-category-hour-v1"
LEGACY_FEATURES = ["amt", "category", "trans_time"]
INPUT_COLUMNS = [
    "trans_date_trans_time", "amt", "category", "lat", "long", "merch_lat", "merch_long",
    "account_token", "merchant_token", "city_token", "gender", "state", "job", "dob",
    "city_pop",
]
RAW_COLUMNS = [
    "trans_num", "trans_date_trans_time", "amt", "category", "lat", "long", "merch_lat",
    "merch_long", "cc_num", "merchant", "city", "gender", "state", "job", "dob",
    "city_pop", "is_fraud",
]


def pseudonym(kind: str, value: str) -> str:
    """Demo pseudonym, not encryption; real providers supply real account tokens."""
    return "tok-" + hashlib.sha256(f"{kind}:{value}".encode()).hexdigest()


def prepare_features(transactions):
    """Frozen v1 inputs for evaluating existing champion artifacts only."""
    frame = transactions[["amt", "category"]].copy()
    frame["trans_time"] = pd.to_datetime(
        transactions["trans_date_trans_time"], format="mixed", errors="raise",
    ).dt.hour
    return frame[LEGACY_FEATURES]


def load_rows(path: str, limit: int | None = None) -> pd.DataFrame:
    rows = pd.read_csv(path, usecols=RAW_COLUMNS, nrows=limit, dtype={"cc_num": str})
    rows["trans_date_trans_time"] = pd.to_datetime(rows["trans_date_trans_time"])
    if rows.empty or rows.isna().any().any():
        raise ValueError("Empty or missing input")
    if rows["trans_num"].duplicated().any():
        raise ValueError("Duplicate transaction IDs in dataset")
    if not rows["is_fraud"].isin([0, 1]).all():
        raise ValueError("Labels must be 0 or 1")
    numeric = rows[["amt", "lat", "long", "merch_lat", "merch_long", "city_pop"]]
    if not np.isfinite(numeric.to_numpy(dtype=float)).all() or (rows.amt <= 0).any():
        raise ValueError("Invalid numeric input")
    for column in ["lat", "merch_lat"]:
        if (rows[column].abs() > 90).any():
            raise ValueError("Invalid latitude")
    for column in ["long", "merch_long"]:
        if (rows[column].abs() > 180).any():
            raise ValueError("Invalid longitude")
    if (rows.city_pop < 0).any() or not rows.gender.isin(["M", "F"]).all():
        raise ValueError("Invalid demographic input")
    for raw, token in [("cc_num", "account_token"), ("merchant", "merchant_token"),
                       ("city", "city_token")]:
        mapping = {str(value): pseudonym(raw, str(value)) for value in rows[raw].unique()}
        rows[token] = rows[raw].astype(str).map(mapping)
    rows = rows.drop(columns=["cc_num", "merchant", "city"])
    return rows.sort_values(["trans_date_trans_time", "trans_num"]).reset_index(drop=True)


def payload(row, namespace: str = "") -> dict:
    """Wire allowlist: raw identifiers and labels never reach inference."""
    result = {"transaction_id": str(row["trans_num"])}
    for key in INPUT_COLUMNS:
        value = row[key]
        if key in {"trans_date_trans_time", "dob"}:
            value = str(value)
        elif isinstance(value, np.generic):
            value = value.item()
        result[key] = value
    if namespace:
        result["account_token"] = pseudonym(namespace, result["account_token"])
    return result
