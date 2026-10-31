"""Small REST client: API key only in a header; errors never include it."""

import math
from collections.abc import Sequence
from typing import Any

import httpx

from app.core.config import settings


class ProviderError(RuntimeError):
    pass


def call(model: str, method: str, body: dict[str, Any]) -> dict[str, Any]:
    config = settings()
    key = config.gemini_api_key.get_secret_value()
    if not key:
        raise ProviderError("Gemini credential is not configured")
    try:
        response = httpx.post(
            f"https://generativelanguage.googleapis.com/v1beta/models/{model}:{method}",
            headers={"x-goog-api-key": key}, json=body, timeout=config.llm_timeout,
        )
    except httpx.RequestError as exc:
        raise ProviderError(type(exc).__name__) from None
    if response.status_code != 200:
        # Provider response bodies may contain sensitive request data. Keep only status.
        raise ProviderError(f"Gemini HTTP {response.status_code}")
    return response.json()


def embed(texts: Sequence[str], task: str = "RETRIEVAL_DOCUMENT") -> list[list[float]]:
    config = settings()
    requests = [{"model": f"models/{config.embedding_model}",
                 "content": {"parts": [{"text": value}]}, "taskType": task,
                 "outputDimensionality": config.embedding_dimensions} for value in texts]
    result = call(config.embedding_model, "batchEmbedContents", {"requests": requests})
    vectors = [item["values"] for item in result["embeddings"]]
    if len(vectors) != len(texts) or any(
        len(v) != config.embedding_dimensions or not all(math.isfinite(x) for x in v)
        or sum(x * x for x in v) == 0 for v in vectors
    ):
        raise ProviderError("Invalid embedding response")
    return vectors
