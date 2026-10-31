"""Check both local workers and, where applicable, HTTP readiness."""

import os
import time
import urllib.request
from pathlib import Path

service = os.environ["SERVICE"]
for role in ["publisher", service]:
    heartbeat = Path(f"/tmp/fraud-heartbeat-{role}")
    if not heartbeat.exists() or time.time() - heartbeat.stat().st_mtime >= 90:
        raise SystemExit(1)
if service in {"ingestion", "cases"}:
    urllib.request.urlopen("http://localhost:8000/ready", timeout=3)
