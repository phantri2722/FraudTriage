from types import SimpleNamespace

import httpx
import pytest
from app.copilot import gemini_provider, provider
from app.copilot.openai_provider import ProviderError
from app.core.config import Settings


def test_embedding_requests_have_separate_contents_and_768_dimensions(monkeypatch):
    config = Settings(_env_file=None)
    monkeypatch.setattr(gemini_provider, "settings", lambda: config)
    calls = []

    def post(model, method, body):
        calls.append((model, method, body))
        value = 1. if body["content"]["parts"][0]["text"] == "first" else 2.
        return {"embedding": {"values": [value] * 768}}

    monkeypatch.setattr(gemini_provider, "_post", post)
    assert gemini_provider.embed(["first", "second"])[1][0] == 2.
    model, method, body = calls[0]
    assert (model, method) == ("gemini-embedding-2", "embedContent")
    assert len(calls) == 2
    assert body["outputDimensionality"] == 768
    assert "taskType" not in body


@pytest.mark.parametrize("result", [
    {}, {"embedding": {"values": [0.] * 768}},
    {"embedding": {"values": [float("nan")] * 768}},
    {"embedding": {"values": [True] * 768}},
    {"embedding": {"values": [1.] * 3072}},
])
def test_invalid_embedding_responses_fail_closed(monkeypatch, result):
    monkeypatch.setattr(gemini_provider, "_post", lambda *args: result)
    with pytest.raises(ProviderError):
        gemini_provider.embed(["one"])


def test_structured_generation_and_thought_filter(monkeypatch):
    bodies = []

    def post(model, method, body):
        bodies.append(body)
        return {"candidates": [{"finishReason": "STOP", "content": {"parts": [
            {"text": "private", "thought": True}, {"text": '{"summary":"ok"}'}]}}],
            "usageMetadata": {"promptTokenCount": 10, "candidatesTokenCount": 20},
            "modelVersion": "gemini-3.5-flash-lite"}

    monkeypatch.setattr(gemini_provider, "_post", post)
    schema = {"type": "object"}
    raw, usage = gemini_provider.generate("gemini-3.5-flash-lite", "rules", "data", schema)
    assert raw == '{"summary":"ok"}'
    assert usage["input_tokens"] == 10 and usage["output_tokens"] == 20
    assert bodies[0]["generationConfig"]["responseJsonSchema"] == schema


@pytest.mark.parametrize("result", [{}, {"candidates": [{"finishReason": "MAX_TOKENS"}]}])
def test_incomplete_generation_is_not_success(monkeypatch, result):
    monkeypatch.setattr(gemini_provider, "_post", lambda *args: result)
    with pytest.raises(ProviderError):
        gemini_provider.generate("gemini-3.5-flash-lite", "rules", "data", {})


def test_oauth_in_header_and_error_redaction(monkeypatch):
    monkeypatch.setattr(gemini_provider, "settings", lambda: Settings(
        _env_file=None))
    monkeypatch.setattr(gemini_provider, "credentials", lambda: SimpleNamespace(token="secret-value"))

    def post(url, **kwargs):
        assert "secret-value" not in url
        assert url.startswith("https://aiplatform.googleapis.com/v1/projects/fraudtriage/")
        assert kwargs["headers"]["Authorization"] == "Bearer secret-value"
        assert "x-goog-api-key" not in kwargs["headers"]
        return httpx.Response(403, json={"error": "secret-value"})

    monkeypatch.setattr(gemini_provider.httpx, "post", post)
    with pytest.raises(ProviderError, match="Gemini HTTP 403") as exc:
        gemini_provider._post("gemini-embedding-2", "embedContent", {})
    assert "secret-value" not in str(exc.value)


def test_dispatch_matches_model_family_without_silent_fallback(monkeypatch):
    monkeypatch.setattr(provider, "settings", lambda: Settings(_env_file=None))
    monkeypatch.setattr(gemini_provider, "embed", lambda texts: "gemini-embedding")
    monkeypatch.setattr(gemini_provider, "generate", lambda *args: "gemini-generation")
    assert provider.embed(["text"]) == "gemini-embedding"
    assert provider.generate("gemini-3.5-flash-lite", "", "", {}) == "gemini-generation"


@pytest.mark.parametrize("status", [200, 403])
def test_api_key_uses_gemini_endpoint_without_oauth_or_fallback(monkeypatch, status):
    monkeypatch.setattr(gemini_provider, "settings", lambda: Settings(
        _env_file=None, gemini_api_key="test-secret-key"))
    monkeypatch.setattr(gemini_provider, "credentials", lambda: pytest.fail("OAuth called"))
    calls = []

    def post(url, **kwargs):
        calls.append(url)
        assert url == ("https://generativelanguage.googleapis.com/v1beta/models/"
                       "gemini-3.8-flash:generateContent")
        assert kwargs["headers"] == {"x-goog-api-key": "test-secret-key"}
        return httpx.Response(status, json={"result": "ok", "error": "test-secret-key"})

    monkeypatch.setattr(gemini_provider.httpx, "post", post)
    if status == 200:
        assert gemini_provider._post("gemini-3.8-flash", "generateContent", {})["result"] == "ok"
    else:
        with pytest.raises(ProviderError) as error:
            gemini_provider._post("gemini-3.8-flash", "generateContent", {})
        assert str(error.value) == "Gemini API HTTP 403"
        assert "test-secret-key" not in str(error.value)
    assert len(calls) == 1
