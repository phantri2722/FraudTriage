"""Run disruptive recovery checks against the isolated local Docker stack."""

import json
import subprocess
import time
from pathlib import Path
from uuid import uuid4

import httpx
from dotenv import dotenv_values


def compose(*args, expected=0):
    result = subprocess.run(["docker", "compose", *args], capture_output=True, text=True)
    if result.returncode != expected:
        raise RuntimeError(f"Docker fault-test step {args[:2]} returned {result.returncode}")


def main():
    env = dotenv_values(".env")
    checked = []
    run_id = uuid4().hex
    headers = {"Authorization": f"Bearer {env['INGEST_API_KEY']}"}
    with httpx.Client(base_url="http://localhost:8000", headers=headers, timeout=10) as client:
        def send(label):
            data = {"transaction_id": f"fault-{label}-{uuid4().hex}",
                    "trans_date_trans_time": "2020-06-22T02:00:00", "amt": 950,
                    "category": "shopping_net", "lat": 10, "long": 106,
                    "merch_lat": 11, "merch_long": 107,
                    "account_token": f"fault-account-{uuid4().hex}",
                    "merchant_token": f"fault-merchant-{run_id}",
                    "city_token": f"fault-city-{run_id}",
                    "gender": "F", "state": "CA", "job": "Engineer",
                    "dob": "1985-06-15", "city_pop": 100000}
            assert client.post("/transactions", json=data).status_code == 202
            assert client.post("/transactions", json=data).status_code == 202
            return data

        def scored(data):
            deadline = time.monotonic() + 60
            while time.monotonic() < deadline:
                result = client.get(f"/transactions/{data['transaction_id']}")
                if result.status_code == 200 and result.json()["processing"] == "scored":
                    return result.json()
                time.sleep(.2)
            raise AssertionError("Accepted request did not recover")

        try:
            compose("stop", "scoring-worker")
            compose("stop", "rabbitmq")
            accepted = send("broker-outage")
            assert client.get(f"/transactions/{accepted['transaction_id']}").json()["processing"] == "accepted"
            compose("start", "rabbitmq")
            compose("start", "scoring-worker")
            scored(accepted)
            checked.append("broker outage: durable 202, idempotent retry, eventual scoring")

            compose("stop", "scoring-worker")
            crashed = send("commit-before-ack")
            compose("run", "--rm", "--no-deps", "scoring-worker", "python",
                    "deploy/crash_after_commit.py", crashed["transaction_id"], expected=86)
            compose("start", "scoring-worker")
            scored(crashed)
            checked.append("worker exits after commit before ACK; redelivery preserves result")
            with httpx.Client(base_url="http://localhost:8001", timeout=10,
                             headers={"Authorization": f"Bearer {env['LEAD_API_KEY']}"}) as cases:
                deadline = time.monotonic() + 20
                while time.monotonic() < deadline:
                    response = cases.get(f"/cases/{crashed['transaction_id']}")
                    if response.status_code == 200:
                        audit = response.json()["audit"]
                        assert sum(a["action"] == "created" for a in audit) == 1
                        break
                    time.sleep(.2)
                else:
                    raise AssertionError("Case projection missing after scoring recovery")
            checked.append("exactly one business case creation after redelivery")
            compose("stop", "postgres")
            database_payload = {**crashed, "transaction_id": f"fault-db-{uuid4().hex}",
                                "account_token": f"fault-account-{uuid4().hex}"}
            unavailable = client.post("/transactions", json=database_payload)
            assert unavailable.status_code == 503, "Unavailable database must not return acceptance"
            compose("start", "postgres")
            deadline = time.monotonic() + 30
            while time.monotonic() < deadline:
                response = client.post("/transactions", json=database_payload)
                if response.status_code == 202:
                    break
                assert response.status_code == 503
                time.sleep(.5)
            else:
                raise AssertionError("Database did not recover")
            scored(database_payload)
            checked.append("database outage rejects with 503; same-ID retry recovers after restart")
        finally:
            compose("start", "postgres", "rabbitmq", "scoring-worker")
    report = {"checks": checked, "scope": "Single-machine functional recovery, not HA certification"}
    Path("reports").mkdir(exist_ok=True)
    Path("reports/fault_checks.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
