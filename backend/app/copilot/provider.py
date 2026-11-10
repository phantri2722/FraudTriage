"""Select provider from the explicit model family; never silently switch models."""

from app.copilot import gemini_provider, openai_provider
from app.core.config import settings


def embed(texts):
    provider = gemini_provider if settings().embedding_model.startswith("gemini-") else openai_provider
    return provider.embed(texts)


def generate(model, instructions, prompt, schema):
    provider = gemini_provider if model.startswith("gemini-") else openai_provider
    return provider.generate(model, instructions, prompt, schema)
