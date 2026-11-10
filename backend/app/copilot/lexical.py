"""BM25S Lucene scoring over the entire active playbook corpus."""

import re
import unicodedata
from functools import lru_cache

import bm25s

TOKENIZER_VERSION = "unicode-nfc-casefold-words-v1"


def tokenize(text: str) -> list[str]:
    # Preserve Vietnamese accents, numbers and feature identifiers. Apply the
    # same analyzer to documents/queries; no English stopwords or stemming.
    return re.findall(r"\w+", unicodedata.normalize("NFC", text).casefold())


@lru_cache(maxsize=4)
def _index(index_id, documents, k1, b):
    tokens = [tokenize(content) for _, content in documents]
    if not any(tokens):
        return None
    model = bm25s.BM25(k1=k1, b=b, method="lucene", backend="numpy")
    model.index(tokens, show_progress=False)
    return model


def bm25_ranking(index_id, documents, query, *, k1=1.2, b=.75, limit=16):
    """Return positive matches only; OOV/empty queries never add arbitrary IDs.

    documents is the full active-index sequence of (chunk_id, content). The
    immutable corpus, index ID and parameters key the bounded per-process cache.
    """
    tokens = list(dict.fromkeys(tokenize(query)))
    if not documents or not tokens or limit <= 0:
        return []
    documents = tuple(documents)
    model = _index(index_id, documents, k1, b)
    if model is None:
        return []
    scores = model.get_scores(tokens)
    matches = [(chunk_id, float(score)) for (chunk_id, _), score in zip(
        documents, scores, strict=True) if score > 0]
    matches.sort(key=lambda row: (-row[1], row[0]))
    return [chunk_id for chunk_id, _ in matches[:limit]]


def weighted_rrf(rankings):
    """Weighted reciprocal rank fusion: sum(weight / one-based rank)."""
    scores = {}
    for weight, ranking in rankings:
        if weight <= 0:
            continue
        for rank, chunk_id in enumerate(dict.fromkeys(ranking), 1):
            scores[chunk_id] = scores.get(chunk_id, 0.) + weight / rank
    return sorted(scores, key=lambda chunk_id: (-scores[chunk_id], chunk_id))
