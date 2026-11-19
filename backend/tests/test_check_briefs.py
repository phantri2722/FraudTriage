import json

import httpx
import pytest
from app.core.config import Settings

from scripts import check_briefs


@pytest.mark.parametrize(("runtime_model", "file_model", "actual_model", "passes"), [
    ("gemini-runtime", "legacy-file", "gemini-runtime", True),
    (None, "gemini-file", "gemini-file", True),
    (None, None, Settings(_env_file=None).llm_model, True),
    ("gemini-runtime", "legacy-file", "legacy-file", False),
])
def test_brief_checker_uses_runtime_model_and_rejects_mismatches(
    tmp_path, monkeypatch, runtime_model, file_model, actual_model, passes,
):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("ANALYST_API_KEY", "test-key")
    monkeypatch.setenv("COPILOT_CASE_ID", "test-case")
    monkeypatch.setenv("COPILOT_REPORT_PATH", str(tmp_path / "report.json"))
    if runtime_model:
        monkeypatch.setenv("LLM_MODEL", runtime_model)
    else:
        monkeypatch.delenv("LLM_MODEL", raising=False)
    (tmp_path / ".env").write_text(f"LLM_MODEL={file_model}\n" if file_model else "")
    brief = {"citations": [{"chunk_id": "chunk"}],
             "checklist": [{"chunk_ids": ["chunk"]}], "limitations": ["unverified"],
             "evidence_snapshot": {"risk": "high"}, "prompt_version": "v1",
             "index_id": "index", "model": actual_model, "generation_latency_ms": 100}

    def handle(request):
        assert request.url.path == "/cases/test-case"
        return httpx.Response(200, json={"brief_status": "completed", "brief": brief})

    client = httpx.Client(transport=httpx.MockTransport(handle), base_url="http://cases")
    monkeypatch.setattr(check_briefs.httpx, "Client", lambda **kwargs: client)
    if passes:
        check_briefs.main()
        assert json.loads((tmp_path / "report.json").read_text())["models"] == [actual_model]
    else:
        with pytest.raises(AssertionError, match="model differs"):
            check_briefs.main()
