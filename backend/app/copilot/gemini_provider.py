"""Gemini Developer API with an API key, or Vertex AI with Google OAuth."""

import math
import re
import time
from collections.abc import Sequence
from concurrent.futures import ThreadPoolExecutor
from typing import Any

import httpx

from app.copilot.openai_provider import ProviderError
from app.copilot.vertex_auth import credentials
from app.core.config import settings


def _post(model: str, method: str, body: dict[str, Any]) -> dict[str, Any]:
    if not re.fullmatch(r"[a-zA-Z0-9._-]+", model):
        raise ProviderError("Invalid Gemini model name")
    config = settings()
    key = config.gemini_api_key.get_secret_value()
    if key:
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:{method}"
    else:
        project, location = config.google_cloud_project, config.google_cloud_location
        if not re.fullmatch(r"[a-z][a-z0-9-]+", project) or not re.fullmatch(r"[a-z0-9-]+", location):
            raise ProviderError("Invalid Vertex project or location")
        host = "aiplatform.googleapis.com" if location == "global" else f"{location}-aiplatform.googleapis.com"
        url = (f"https://{host}/v1/projects/{project}/locations/{location}"
               f"/publishers/google/models/{model}:{method}")
    for attempt in range(3):
        try:
            response = httpx.post(
                url,
                headers={"x-goog-api-key": key} if key else {
                    "Authorization": f"Bearer {credentials().token}"},
                json=body, timeout=config.llm_timeout,
            )
        except httpx.RequestError as exc:
            if attempt == 2:
                raise ProviderError(f"Gemini {type(exc).__name__}") from None
        else:
            if response.status_code not in {429, 500, 502, 503, 504} or attempt == 2:
                break
        time.sleep(2 ** attempt)
    if response.status_code != 200:
        provider = "Gemini API" if key else "Vertex Gemini"
        raise ProviderError(f"{provider} HTTP {response.status_code}")
    try:
        return response.json()
    except ValueError:
        raise ProviderError("Invalid Gemini JSON response") from None


def embed(texts: Sequence[str]) -> list[list[float]]:
    if not texts:
        return []
    config = settings()
    def one(text):
        return _post(config.embedding_model, "embedContent", {
            "content": {"parts": [{"text": text}]},
            "outputDimensionality": config.embedding_dimensions,
        })

    # Embedding 2 aggregates parts of one Content. Separate requests preserve text boundaries.
    with ThreadPoolExecutor(max_workers=min(2, len(texts))) as executor:
        results = list(executor.map(one, texts))
    try:
        vectors = [result["embedding"]["values"] for result in results]
        valid = len(vectors) == len(texts) and all(
            len(vector) == config.embedding_dimensions
            and all(type(x) in (float, int) and math.isfinite(x) for x in vector)
            and any(x != 0 for x in vector) for vector in vectors
        )
    except (KeyError, TypeError, ValueError):
        valid = False
    if not valid:
        raise ProviderError("Invalid Gemini embedding response")
    return vectors


def generate(model: str, instructions: str, prompt: str, schema: dict[str, Any],
             *, thinking_level: str | None = None, temperature: float = 0.1) -> tuple[str, dict]:
    body = {
        "systemInstruction": {"parts": [{"text": instructions}]},
        "contents": [{"role": "user", "parts": [{"text": prompt}]}],
        "generationConfig": {"temperature": temperature, "maxOutputTokens": 8192,
                             "responseMimeType": "application/json",
                             "responseJsonSchema": schema},
    }
    if thinking_level is not None:
        body["generationConfig"]["thinkingConfig"] = {"thinkingLevel": thinking_level}
    result = _post(model, "generateContent", body)
    candidates = result.get("candidates") or []
    if not candidates or candidates[0].get("finishReason") != "STOP":
        raise ProviderError("Gemini output blocked or incomplete")
    raw = "".join(part.get("text", "") for part in
                  candidates[0].get("content", {}).get("parts", []) if not part.get("thought"))
    if not raw:
        raise ProviderError("Gemini returned no brief")
    usage = result.get("usageMetadata") or {}
    return raw, {"input_tokens": usage.get("promptTokenCount", 0),
                 "output_tokens": usage.get("candidatesTokenCount", 0),
                 "thought_tokens": usage.get("thoughtsTokenCount", 0),
                 "total_tokens": usage.get("totalTokenCount", 0),
                 "model_version": result.get("modelVersion")}
