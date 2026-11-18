import httpx
import pytest
from app.copilot import openai_provider
from app.core.config import Settings


def test_embed_uses_768_dimensions_and_preserves_input_order(monkeypatch):
    monkeypatch.setattr(openai_provider, "settings", lambda: Settings(
        _env_file=None, openai_api_key="test-key", embedding_model="text-embedding-3-small"))
    calls = []

    def fake_post(path, body):
        calls.append((path, body))
        return {"data": [{"index": 1, "embedding": [2.0] * 768},
                         {"index": 0, "embedding": [1.0] * 768}]}

    monkeypatch.setattr(openai_provider, "_post", fake_post)
    assert openai_provider.embed(["first", "second"])[0][0] == 1.0
    assert calls == [("embeddings", {"model": "text-embedding-3-small",
                                     "input": ["first", "second"], "dimensions": 768,
                                     "encoding_format": "float"})]


def test_generate_uses_structured_responses_and_rejects_refusal(monkeypatch):
    bodies = []

    def fake_post(path, body):
        bodies.append((path, body))
        return {"status": "completed", "output": [{"type": "message", "content": [
            {"type": "output_text", "text": '{"summary":"ok"}'}]}],
            "usage": {"input_tokens": 10}}

    monkeypatch.setattr(openai_provider, "_post", fake_post)
    raw, usage = openai_provider.generate("gpt-4o-mini", "rules", "evidence", {"type": "object"})
    assert raw == '{"summary":"ok"}' and usage == {"input_tokens": 10}
    assert bodies[0][0] == "responses"
    assert bodies[0][1]["text"]["format"]["strict"] is True
    assert bodies[0][1]["store"] is False

    monkeypatch.setattr(openai_provider, "_post", lambda *_: {
        "status": "completed", "output": [{"type": "message", "content": [
            {"type": "refusal", "refusal": "no"}]}]})
    with pytest.raises(openai_provider.ProviderError, match="refused"):
        openai_provider.generate("gpt-4o-mini", "rules", "evidence", {})


def test_missing_key_and_http_error_do_not_expose_secret(monkeypatch):
    monkeypatch.setattr(openai_provider, "settings", lambda: Settings(openai_api_key=""))
    with pytest.raises(openai_provider.ProviderError, match="not configured"):
        openai_provider._post("responses", {})

    monkeypatch.setattr(openai_provider, "settings", lambda: Settings(openai_api_key="secret-key"))
    def fake_http_post(*args, **kwargs):
        assert kwargs["headers"]["Authorization"] == "Bearer secret-key"
        return httpx.Response(401, json={"message": "secret-key"})

    monkeypatch.setattr(openai_provider.httpx, "post", fake_http_post)
    with pytest.raises(openai_provider.ProviderError, match="OpenAI HTTP 401") as caught:
        openai_provider._post("responses", {})
    assert "secret-key" not in str(caught.value)
