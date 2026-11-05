"""Causal features shared by training and online scoring; tokens only group history."""

import hashlib
import math
from datetime import datetime

import numpy as np
import pandas as pd

LEGACY_VERSION = "baseline-amt-category-hour-v1"
LEGACY_FEATURES = ["amt", "category", "trans_time"]
FEATURE_VERSION = "catboost-causal-account-v2"
CATEGORICAL = ["category", "state", "job", "age_group"]
FEATURES = [
    "category", "amt", "gender", "state", "has_history", "city_pop", "job", "age",
    "distance_km", "dist_from_last_trans", "trans_today", "time_since_last_min",
    "is_rapid_succession", "high_daily_activity", "time_since_last_trans_hr",
    "km_per_hour", "is_impossible_travel", "hour", "day_of_week", "month",
    "is_weekend", "is_night", "is_midnight", "is_high_amount", "is_very_high_amount",
    "is_local", "is_short_travel", "is_medium_travel", "is_long_travel", "age_group",
    "trans_num_per_card", "user_night_rate", "night_anomaly", "amt_log",
    "amt_mean_card", "amt_std_card", "amt_max_card", "amt_zscore", "amt_ratio_to_max",
    "unusual_amount", "very_unusual_amount", "distance_mean_card", "distance_std_card",
    "distance_zscore", "unusual_location", "category_switch", "merchant_first_use",
    "city_first_use", "category_first_use", "high_amt_night", "high_amt_far",
    "new_merchant_high_amt", "rapid_high_amt", "weekend_night", "amt_distance_product",
    "amt_zscore_category", "is_dormant_reactivation", "new_category_high_amt",
    "new_city_high_amt",
]
NUMERIC = [name for name in FEATURES if name not in CATEGORICAL]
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


def _time(value) -> datetime:
    result = value if isinstance(value, datetime) else datetime.fromisoformat(str(value))
    if result.tzinfo is not None:
        raise ValueError("Sparkov timestamps must be timezone-naive")
    return result


def _distance(lat1, lon1, lat2, lon2):
    lat1, lon1, lat2, lon2 = map(math.radians, (lat1, lon1, lat2, lon2))
    a = math.sin((lat2 - lat1) / 2) ** 2
    a += math.cos(lat1) * math.cos(lat2) * math.sin((lon2 - lon1) / 2) ** 2
    return float(round(6371 * 2 * math.asin(math.sqrt(min(1., max(0., a))))))


def _stats(state):
    n = state.get("n", 0)
    std = math.sqrt(max(0., state.get("m2", 0.) / (n - 1))) if n > 1 else 1.
    return state.get("mean", 0.), std


def _add(state, value):
    n = state.get("n", 0) + 1
    delta = value - state.get("mean", 0.)
    mean = state.get("mean", 0.) + delta / n
    return {"n": n, "mean": mean, "m2": state.get("m2", 0.) + delta * (value - mean),
            "max": max(state.get("max", value), value)}


def _transaction_id(transaction):
    return str(transaction.get("transaction_id", transaction.get("trans_num", "")))


def _check_time(history, now, transaction):
    key = (now, _transaction_id(transaction))
    if history.get("last_time") and key <= (
        _time(history["last_time"]), history.get("last_id", ""),
    ):
        raise ValueError("Account transaction is late or has a duplicate ordering key")


def online_features(transaction: dict, history: dict | None = None) -> dict:
    h, t = history or {}, transaction
    now = _time(t["trans_date_trans_time"])
    _check_time(h, now, t)
    count, amount = h.get("count", 0), float(t["amt"])
    distance = _distance(t["lat"], t["long"], t["merch_lat"], t["merch_long"])
    minutes = (now - _time(h["last_time"])).total_seconds() / 60 if count else 1440.
    hours = minutes // 60 if count else 24.
    today = h.get("daily_count", 0) + 1 if h.get("day") == now.date().isoformat() else 1
    mean, std = _stats(h.get("amount", {}))
    distance_mean, distance_std = _stats(h.get("distance", {}))
    category_stats = h.get("categories", {}).get(t["category"], {})
    category_mean, category_std = _stats(category_stats)
    amount_z = (amount - mean) / (std + .01) if count else 0.
    distance_z = (distance - distance_mean) / (distance_std + .01) if count else 0.
    category_z = (amount - category_mean) / (category_std + .01) if category_stats else 0.
    max_amount = h.get("amount", {}).get("max", 0.)
    night, weekend = int(now.hour >= 21 or now.hour <= 6), int(now.weekday() >= 5)
    night_rate = h.get("night_count", 0) / count if count else 0.
    age = max(18, min(100, (now - _time(t["dob"])).days // 365))
    age_group = ("young" if age <= 25 else "young_adult" if age <= 35 else
                 "middle" if age <= 50 else "senior" if age <= 65 else "elderly")
    new_merchant = int(t["merchant_token"] not in h.get("merchants", {}))
    new_city = int(t["city_token"] not in h.get("cities", {}))
    new_category = int(not category_stats)
    previous_distance = _distance(
        t["merch_lat"], t["merch_long"], h["merch_lat"], h["merch_long"],
    ) if count else 0.
    return {
        "category": str(t["category"]), "amt": amount, "gender": int(t["gender"] == "M"),
        "state": str(t["state"]), "has_history": int(count > 0),
        "city_pop": int(t["city_pop"]), "job": str(t["job"]), "age": age,
        "distance_km": distance, "dist_from_last_trans": previous_distance,
        "trans_today": today, "time_since_last_min": minutes,
        "is_rapid_succession": int(minutes < 5), "high_daily_activity": int(today > 3),
        "time_since_last_trans_hr": hours, "km_per_hour": previous_distance / (hours + 1),
        "is_impossible_travel": int(previous_distance / (hours + 1) > 500),
        "hour": now.hour, "day_of_week": now.weekday(), "month": now.month,
        "is_weekend": weekend, "is_night": night, "is_midnight": int(now.hour <= 3),
        "is_high_amount": int(amount > 50), "is_very_high_amount": int(amount > 100),
        "is_local": int(distance < 10), "is_short_travel": int(10 <= distance < 100),
        "is_medium_travel": int(100 <= distance < 500), "is_long_travel": int(distance >= 500),
        "age_group": age_group, "trans_num_per_card": count + 1,
        "user_night_rate": night_rate, "night_anomaly": int(night and night_rate < .1),
        "amt_log": math.log1p(amount), "amt_mean_card": mean, "amt_std_card": std,
        "amt_max_card": max_amount, "amt_zscore": amount_z,
        "amt_ratio_to_max": amount / (max_amount + 1) if count else 0.,
        "unusual_amount": int(amount_z > 2), "very_unusual_amount": int(amount_z > 3),
        "distance_mean_card": distance_mean, "distance_std_card": distance_std,
        "distance_zscore": distance_z, "unusual_location": int(distance_z > 2),
        "category_switch": int(not count or t["category"] != h["last_category"]),
        "merchant_first_use": new_merchant, "city_first_use": new_city,
        "category_first_use": new_category, "high_amt_night": int(amount > 100 and night),
        "high_amt_far": int(amount > 100 and distance > 100),
        "new_merchant_high_amt": int(new_merchant and amount > 100),
        "rapid_high_amt": int(minutes < 5 and amount > 100), "weekend_night": weekend * night,
        "amt_distance_product": math.log1p(amount * distance), "amt_zscore_category": category_z,
        "is_dormant_reactivation": int(count > 0 and minutes > 10080 and amount > mean),
        "new_category_high_amt": int(new_category and amount > 100),
        "new_city_high_amt": int(new_city and amount > 100),
    }


def update_history(history: dict | None, transaction: dict) -> dict:
    """Return new JSON-safe state; caller commits it with the score and outbox."""
    h, t = history or {}, transaction
    now = _time(t["trans_date_trans_time"])
    _check_time(h, now, t)
    day = now.date().isoformat()
    categories = dict(h.get("categories", {}))
    categories[t["category"]] = _add(categories.get(t["category"], {}), float(t["amt"]))
    return {
        "last_time": now.isoformat(), "last_id": _transaction_id(t), "count": h.get("count", 0) + 1,
        "day": day, "daily_count": h.get("daily_count", 0) + 1 if h.get("day") == day else 1,
        "night_count": h.get("night_count", 0) + int(now.hour >= 21 or now.hour <= 6),
        "amount": _add(h.get("amount", {}), float(t["amt"])),
        "distance": _add(h.get("distance", {}), _distance(
            t["lat"], t["long"], t["merch_lat"], t["merch_long"],
        )),
        "merch_lat": float(t["merch_lat"]), "merch_long": float(t["merch_long"]),
        "last_category": t["category"], "categories": categories,
        "merchants": {**h.get("merchants", {}), t["merchant_token"]: True},
        "cities": {**h.get("cities", {}), t["city_token"]: True},
    }


def features(rows: pd.DataFrame) -> pd.DataFrame:
    """Replay a chronological split from cold start using exactly the online code."""
    numeric = np.empty((len(rows), len(NUMERIC)), dtype=np.float64)
    categorical = {name: np.empty(len(rows), dtype=object) for name in CATEGORICAL}
    histories = {}
    identifier = "trans_num" if "trans_num" in rows else "transaction_id"
    columns = [identifier, *INPUT_COLUMNS] if identifier in rows else INPUT_COLUMNS
    for index, values in enumerate(rows[columns].itertuples(index=False, name=None)):
        transaction = dict(zip(columns, values, strict=True))
        account = transaction["account_token"]
        history = histories.get(account)
        snapshot = online_features(transaction, history)
        numeric[index] = [snapshot[name] for name in NUMERIC]
        for name in CATEGORICAL:
            categorical[name][index] = snapshot[name]
        histories[account] = update_history(history, transaction)
    frame = pd.DataFrame(numeric, columns=NUMERIC, index=rows.index)
    for name in CATEGORICAL:
        frame[name] = categorical[name]
    return frame[FEATURES]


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
