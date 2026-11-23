"""Causal 24-feature schema used by the selected LightGBM model."""

from __future__ import annotations

import math
from datetime import datetime, timedelta

import numpy as np
import pandas as pd

FEATURE_VERSION = "lightgbm-velocity-24-v1"
FEATURES = [
    "amt", "amt_log", "hour", "day_of_week", "is_night", "is_weekend", "age",
    "city_pop_log", "dist_home_merchant_km", "dist_from_prev_txn_km",
    "txn_count_1h", "txn_count_24h", "txn_count_7d", "amt_sum_1h", "amt_sum_24h",
    "amt_sum_7d", "amt_mean_24h", "secs_since_prev_txn", "amt_dev_from_card_mean",
    "amt_ratio_to_card_mean", "distinct_merchants_24h", "category", "gender", "state",
]
CATEGORICAL = ["category", "gender", "state"]
TIME = "trans_date_trans_time"
CARD = "cc_num"


def _haversine(lat1, lon1, lat2, lon2):
    lat1, lon1, lat2, lon2 = map(np.radians, (lat1, lon1, lat2, lon2))
    dlat, dlon = lat2 - lat1, lon2 - lon1
    a = np.sin(dlat / 2) ** 2 + np.cos(lat1) * np.cos(lat2) * np.sin(dlon / 2) ** 2
    return 2 * 6371.0088 * np.arcsin(np.sqrt(np.clip(a, 0, 1)))


def prepare(rows: pd.DataFrame) -> pd.DataFrame:
    """Reproduce the selected upstream 24-feature batch schema, cold per input."""
    frame = rows.copy()
    if CARD not in frame:
        frame = frame.rename(columns={"account_token": CARD, "merchant_token": "merchant"})
    frame["_feature_row"] = np.arange(len(frame))
    frame[TIME] = pd.to_datetime(frame[TIME], format="mixed")
    frame["dob"] = pd.to_datetime(frame["dob"], format="mixed")
    frame = frame.sort_values([CARD, TIME], kind="stable").reset_index(drop=True)
    t = frame[TIME].dt
    frame["hour"], frame["day_of_week"] = t.hour, t.dayofweek
    frame["is_night"] = ((t.hour < 6) | (t.hour >= 22)).astype("int8")
    frame["is_weekend"] = (t.dayofweek >= 5).astype("int8")
    frame["age"] = ((frame[TIME] - frame["dob"]).dt.days / 365.25).clip(0, 120)
    frame["city_pop_log"] = np.log1p(frame["city_pop"].clip(lower=0))
    frame["amt_log"] = np.log1p(frame["amt"].clip(lower=0))
    frame["dist_home_merchant_km"] = _haversine(
        frame.lat, frame.long, frame.merch_lat, frame.merch_long,
    )
    groups = frame.groupby(CARD, sort=False)
    prev_lat, prev_lon = groups.merch_lat.shift(), groups.merch_long.shift()
    frame["dist_from_prev_txn_km"] = _haversine(
        frame.merch_lat, frame.merch_long, prev_lat, prev_lon,
    )
    frame["dist_from_prev_txn_km"] = frame["dist_from_prev_txn_km"].fillna(0.)
    frame = frame.sort_values([CARD, TIME], kind="stable").reset_index(drop=True)
    for window in ["1h", "24h", "7d"]:
        roll = frame.groupby(CARD).rolling(window, on=TIME, closed="left")["amt"]
        frame[f"txn_count_{window}"] = roll.count().reset_index(level=0, drop=True).fillna(0).to_numpy(dtype="float32")
        frame[f"amt_sum_{window}"] = roll.sum().reset_index(level=0, drop=True).fillna(0).to_numpy(dtype="float32")
    frame["amt_mean_24h"] = (frame.amt_sum_24h / frame.txn_count_24h.replace(0, np.nan)).fillna(0.).astype("float32")
    frame["secs_since_prev_txn"] = frame.groupby(CARD)[TIME].diff().dt.total_seconds().fillna(-1.).astype("float32")
    grouped = frame.groupby(CARD).amt
    sum_prev = grouped.cumsum() - frame.amt
    count_prev = grouped.cumcount()
    past_mean = (sum_prev / count_prev.replace(0, np.nan)).fillna(frame.amt)
    frame["amt_dev_from_card_mean"] = (frame.amt - past_mean).astype("float32")
    frame["amt_ratio_to_card_mean"] = (frame.amt / past_mean.replace(0, np.nan)).fillna(1.).clip(upper=1000).astype("float32")
    frame["_merchant_code"] = frame.merchant.astype("category").cat.codes
    frame["distinct_merchants_24h"] = (
        frame.groupby(CARD).rolling("24h", on=TIME, closed="left")["_merchant_code"]
        .apply(lambda values: values.nunique(), raw=False)
        .reset_index(level=0, drop=True).fillna(0).astype("float32").to_numpy()
    )
    for name in CATEGORICAL:
        frame[name] = frame[name].astype("category")
    return frame.sort_values("_feature_row", kind="stable")[FEATURES].set_axis(rows.index)


def _as_datetime(value):
    value = value if isinstance(value, datetime) else datetime.fromisoformat(str(value))
    if value.tzinfo is not None:
        raise ValueError("Transaction timestamps must be timezone-naive")
    return value


def online(transaction: dict, history: dict | None = None) -> dict:
    """Create one causal feature row from the same compact state the scorer stores."""
    h = history or {}
    now, amount = _as_datetime(transaction["trans_date_trans_time"]), float(transaction["amt"])
    events = h.get("lgbm_events", [])
    event_times = [datetime.fromisoformat(e["time"]) for e in events]
    last_time = datetime.fromisoformat(h["lgbm_last_time"]) if h.get("lgbm_last_time") else None
    txid = str(transaction.get("transaction_id", transaction.get("trans_num", "")))
    if last_time and (now, txid) <= (last_time, str(h.get("lgbm_last_id", ""))):
        raise ValueError("Account transaction is late or has a duplicate ordering key")
    def window(seconds):
        lower = now - timedelta(seconds=seconds)
        return [e for e, stamp in zip(events, event_times) if lower <= stamp < now]
    one, day, week = window(3600), window(86400), window(604800)
    total, total_count = float(h.get("lgbm_amount_sum", 0.)), int(h.get("lgbm_count", 0))
    mean_all = total / total_count if total_count else amount
    mean_day = sum(float(e["amt"]) for e in day) / len(day) if day else 0.
    home_distance = float(_haversine(transaction["lat"], transaction["long"],
                                     transaction["merch_lat"], transaction["merch_long"]))
    prev_distance, elapsed = 0., -1.
    if last_time:
        elapsed = (now - last_time).total_seconds()
        prev = h.get("lgbm_last_merchant_location")
        if prev:
            prev_distance = float(_haversine(prev[0], prev[1], transaction["merch_lat"], transaction["merch_long"]))
    dob = _as_datetime(transaction["dob"])
    age = max(0., min(120., (now - dob).days / 365.25))
    return {
        "amt": amount, "amt_log": math.log1p(max(0., amount)), "hour": now.hour,
        "day_of_week": now.weekday(), "is_night": int(now.hour < 6 or now.hour >= 22),
        "is_weekend": int(now.weekday() >= 5), "age": age,
        "city_pop_log": math.log1p(max(0, int(transaction["city_pop"]))),
        "dist_home_merchant_km": home_distance, "dist_from_prev_txn_km": prev_distance,
        "txn_count_1h": len(one), "txn_count_24h": len(day), "txn_count_7d": len(week),
        "amt_sum_1h": sum(float(e["amt"]) for e in one),
        "amt_sum_24h": sum(float(e["amt"]) for e in day),
        "amt_sum_7d": sum(float(e["amt"]) for e in week),
        "amt_mean_24h": mean_day if day else 0., "secs_since_prev_txn": elapsed,
        "amt_dev_from_card_mean": amount - mean_all,
        "amt_ratio_to_card_mean": min(1000., amount / mean_all) if mean_all else 1.,
        "distinct_merchants_24h": len({e["merchant"] for e in day}),
        "category": str(transaction["category"]), "gender": str(transaction["gender"]),
        "state": str(transaction["state"]),
    }


def update_history(history: dict | None, transaction: dict) -> dict:
    h = dict(history or {})
    now = _as_datetime(transaction["trans_date_trans_time"])
    txid = str(transaction.get("transaction_id", transaction.get("trans_num", "")))
    if h.get("last_time") and (now, txid) <= (
        _as_datetime(h["last_time"]), str(h.get("last_id", "")),
    ):
        raise ValueError("Account transaction is late or has a duplicate ordering key")
    cutoff = now - timedelta(days=7)
    events = [e for e in h.get("lgbm_events", [])
              if datetime.fromisoformat(e["time"]) >= cutoff]
    events.append({"time": now.isoformat(), "id": txid, "amt": float(transaction["amt"]),
                   "merchant": str(transaction.get("merchant_token", transaction.get("merchant", ""))),
                   "merch_lat": float(transaction["merch_lat"]),
                   "merch_long": float(transaction["merch_long"])})
    h.update({"last_time": now.isoformat(), "last_id": txid,
              "count": int(h.get("count", 0)) + 1,
              "lgbm_events": events, "lgbm_last_time": now.isoformat(), "lgbm_last_id": txid,
              "lgbm_amount_sum": float(h.get("lgbm_amount_sum", 0.)) + float(transaction["amt"]),
              "lgbm_count": int(h.get("lgbm_count", 0)) + 1,
              "lgbm_last_merchant_location": [float(transaction["merch_lat"]), float(transaction["merch_long"])]})
    return h
