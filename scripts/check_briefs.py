"""Check projected briefs from real services without logging credentials."""

import json
import os
import time
from pathlib import Path

import httpx
import numpy as np
from app.core.config import Settings
from dotenv import dotenv_values


def main():
    env = {**dotenv_values(".env"), **os.environ}
    key = os.getenv("ANALYST_API_KEY") or env.get("ANALYST_API_KEY")
    if not key:
        raise RuntimeError("ANALYST_API_KEY is required for brief validation")
    headers = {"Authorization": f"Bearer {key}"}
    deadline = time.monotonic() + 90
    case_id = os.getenv("COPILOT_CASE_ID")
    with httpx.Client(base_url=os.getenv("COPILOT_CASE_URL", "http://localhost:8001"),
                      headers=headers, timeout=10) as client:
        while True:
            if case_id:
                response = client.get(f"/cases/{case_id}")
                if response.status_code == 404:
                    cases = []
                else:
                    response.raise_for_status()
                    cases = [response.json()]
            else:
                response = client.get("/cases", params={"page_size": 100})
                response.raise_for_status()
                cases = response.json()["items"]
            if case_id and cases and cases[0]["brief_status"] in {"completed", "failed"}:
                break
            if not any(c["brief_status"] == "pending" for c in cases) or time.monotonic() >= deadline:
                if not case_id or time.monotonic() >= deadline:
                    break
            time.sleep(.5)
    complete = [c["brief"] for c in cases if c["brief_status"] == "completed"]
    failed = sum(c["brief_status"] == "failed" for c in cases)
    pending = sum(c["brief_status"] == "pending" for c in cases)
    if case_id and failed:
        brief = cases[0].get("brief") or {}
        details = {"error": brief.get("error"),
                   "validation_failures": brief.get("generation_validation_failures", [])}
        raise RuntimeError(f"Requested brief generation failed: {json.dumps(details)}")
    assert complete, "No completed brief to verify"
    for brief in complete:
        ids = {d["chunk_id"] for d in brief["citations"]}
        assert all(set(step["chunk_ids"]) <= ids for step in brief["checklist"])
        assert isinstance(brief["limitations"], list), "Brief limitations must be a list"
        assert all(isinstance(item, str) for item in brief["limitations"])
        assert brief["evidence_snapshot"]
        assert brief["prompt_version"] and brief["index_id"]
        expected_model = env.get("LLM_MODEL") or Settings(_env_file=None).llm_model
        assert brief["model"] == expected_model, "Brief model differs from runtime configuration"
    report = {"sample_cases": len(cases), "completed": len(complete), "failed": failed,
              "pending": pending, "citation_integrity": "passed",
              "models": sorted({b["model"] for b in complete}),
              "generation_p95_ms": float(np.quantile([b["generation_latency_ms"] for b in complete], .95)),
              "limitation": "Small functional sample; citations checked structurally, not semantic support"}
    report_path = Path(os.getenv("COPILOT_REPORT_PATH", "reports/copilot_validation.json"))
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))
    assert not failed and not pending, "Some briefs did not complete successfully"


if __name__ == "__main__":
    main()
