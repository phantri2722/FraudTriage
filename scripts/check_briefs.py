"""Check projected Gemini briefs from real services without logging prompts or credentials."""

import json
import time
from pathlib import Path

import httpx
import numpy as np
from dotenv import dotenv_values


def main():
    env = dotenv_values(".env")
    headers = {"Authorization": f"Bearer {env['ANALYST_API_KEY']}"}
    deadline = time.monotonic() + 90
    with httpx.Client(base_url="http://localhost:8001", headers=headers, timeout=10) as client:
        while True:
            response = client.get("/cases", params={"page_size": 100})
            response.raise_for_status()
            cases = response.json()["items"]
            if not any(c["brief_status"] == "pending" for c in cases) or time.monotonic() >= deadline:
                break
            time.sleep(.5)
    complete = [c["brief"] for c in cases if c["brief_status"] == "completed"]
    failed = sum(c["brief_status"] == "failed" for c in cases)
    pending = sum(c["brief_status"] == "pending" for c in cases)
    assert complete, "No completed brief to verify"
    for brief in complete:
        ids = {d["chunk_id"] for d in brief["citations"]}
        assert all(set(step["chunk_ids"]) <= ids for step in brief["checklist"])
        assert brief["limitations"] and brief["evidence_snapshot"]
        assert brief["prompt_version"] and brief["index_id"]
        assert brief["model"] == env.get("LLM_MODEL", "gemini-3.5-flash-lite")
    report = {"sample_cases": len(cases), "completed": len(complete), "failed": failed,
              "pending": pending, "citation_integrity": "passed",
              "models": sorted({b["model"] for b in complete}),
              "generation_p95_ms": float(np.quantile([b["generation_latency_ms"] for b in complete], .95)),
              "limitation": "Small functional sample; citations checked structurally, not semantic support"}
    Path("reports").mkdir(exist_ok=True)
    Path("reports/copilot_validation.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))
    assert not failed and not pending, "Some briefs did not complete successfully"


if __name__ == "__main__":
    main()
