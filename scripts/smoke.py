"""Exercise real Docker services without printing credentials or ground truth."""

import json
import os
import time
from uuid import uuid4

import httpx
from dotenv import dotenv_values


def main():
    env = dotenv_values(".env")
    key = os.getenv("INGEST_API_KEY") or env.get("INGEST_API_KEY")
    if not key:
        raise RuntimeError("INGEST_API_KEY is required for smoke testing")
    run_id = uuid4().hex
    with httpx.Client(base_url=os.getenv("SMOKE_BASE_URL", "http://localhost:8000"),
                      timeout=10, headers={"Authorization": f"Bearer {key}"}) as client:
        payload = {"transaction_id": f"smoke-{run_id}",
                   "trans_date_trans_time": "2020-06-22T02:00:00", "amt": 950,
                   "category": "shopping_net", "lat": 10, "long": 106,
                   "merch_lat": 11, "merch_long": 107,
                   "account_token": f"smoke-account-{run_id}",
                   "merchant_token": f"smoke-merchant-{run_id}",
                   "city_token": f"smoke-city-{run_id}",
                   "gender": "F", "state": "CA", "job": "Engineer",
                   "dob": "1985-06-15", "city_pop": 100000}
        response = client.post("/transactions", json=payload)
        assert response.status_code == 202, response.status_code
        assert client.post("/transactions", json=payload).status_code == 202
        assert client.post("/transactions", json={**payload, "amt": 951}).status_code == 409
        assert client.post("/transactions", json={**payload, "is_fraud": 1}).status_code == 422
        deadline = time.monotonic() + 30
        while time.monotonic() < deadline:
            response = client.get(f"/transactions/{payload['transaction_id']}")
            response.raise_for_status()
            data = response.json()
            if data["processing"] == "scored":
                print(json.dumps({"transaction_id": data["id"], "risk": data["risk"],
                                  "latency_ms": round(data["scoring_latency_ms"], 2),
                                  "checks": "accept, retry, conflict, label isolation, durable scoring"}))
                return
            time.sleep(0.1)
        raise AssertionError("Scoring did not complete within deadline")


if __name__ == "__main__":
    main()
