"""OpenAI REST client for case briefs and playbook embeddings."""

import math
from collections.abc import Sequence
from typing import Any

import httpx

from app.core.config import settings


class ProviderError(RuntimeError):
    pass


def _post(path: str, body: dict[str, Any]) -> dict[str, Any]:
    config = settings()
    key = config.openai_api_key.get_secret_value()
    if not key:
        raise ProviderError("OpenAI credential is not configured")
    try:
        response = httpx.post(
            f"https://api.openai.com/v1/{path}",
            headers={"Authorization": f"Bearer {key}"},
            json=body,
            timeout=config.llm_timeout,
        )
    except httpx.RequestError as exc:
        raise ProviderError(type(exc).__name__) from None
    if response.status_code != 200:
        # Never expose provider bodies or authorization headers in job records.
        raise ProviderError(f"OpenAI HTTP {response.status_code}")
    try:
        return response.json()
    except ValueError:
        raise ProviderError("Invalid OpenAI JSON response") from None


def embed(texts: Sequence[str]) -> list[list[float]]:
    if not texts:
        return []
    config = settings()
    result = _post("embeddings", {
        "model": config.embedding_model,
        "input": list(texts),
        "dimensions": config.embedding_dimensions,
        "encoding_format": "float",
    })
    try:
        rows = sorted(result["data"], key=lambda item: item["index"])
        vectors = [item["embedding"] for item in rows]
        valid = [item["index"] for item in rows] == list(range(len(texts)))
        valid = valid and all(
            len(vector) == config.embedding_dimensions
            and all(isinstance(x, (int, float)) and math.isfinite(x) for x in vector)
            and any(x != 0 for x in vector)
            for vector in vectors
        )
    except (KeyError, TypeError, ValueError):
        valid = False
    if not valid:
        raise ProviderError("Invalid OpenAI embedding response")
    return vectors


def generate(model: str, instructions: str, prompt: str, schema: dict[str, Any]) -> tuple[str, dict]:
    result = _post("responses", {
        "model": model,
        "instructions": instructions,
        "input": prompt,
        "temperature": 0.1,
        "max_output_tokens": 4000,
        "store": False,
        "text": {"format": {"type": "json_schema", "name": "case_brief",
                            "strict": True, "schema": schema}},
    })
    if result.get("status") != "completed":
        raise ProviderError("OpenAI output incomplete")
    content = [part for item in result.get("output", [])
               if item.get("type") == "message" for part in item.get("content", [])]
    if any(part.get("type") == "refusal" for part in content):
        raise ProviderError("OpenAI refused the brief")
    raw = "".join(part.get("text", "") for part in content
                  if part.get("type") == "output_text")
    if not raw:
        raise ProviderError("OpenAI returned no brief")
    return raw, result.get("usage") or {}
