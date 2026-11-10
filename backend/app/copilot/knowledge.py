"""Versioned Markdown ingestion and hybrid pgvector + BM25 weighted RRF retrieval."""

import hashlib
import json
import re
from collections.abc import Iterable
from importlib.metadata import version
from pathlib import Path
from typing import Any

from sqlalchemy import text
from sqlalchemy.orm import Session, sessionmaker

from app.copilot.lexical import TOKENIZER_VERSION, bm25_ranking, weighted_rrf
from app.copilot.provider import embed
from app.core.config import settings

CHUNK_VERSION = "headings-char1200-overlap150-v1"
RETRIEVAL_VERSION = "hybrid-bm25-vector-reciprocal-rank-v5"


def retrieval_config():
    config = settings()
    return {"lexical": "bm25s-lucene", "bm25s_version": version("bm25s"),
            "tokenizer_version": TOKENIZER_VERSION,
            "bm25_k1": config.rag_bm25_k1, "bm25_b": config.rag_bm25_b,
            "bm25_weight": config.rag_bm25_weight, "vector_weight": config.rag_vector_weight,
            "fusion": "weighted-reciprocal-rank", "rrf_k": 0,
            "candidates_per_branch": 16}


def chunks(root: str | Path) -> list[dict[str, str]]:
    output = []
    for path in sorted(Path(root).glob("*.md")):
        if path.name == "README.md":
            continue
        content = path.read_text(encoding="utf-8")
        heading = path.stem
        for section in re.split(r"(?m)(?=^## )", content):
            if section.startswith("## "):
                heading = section.splitlines()[0].removeprefix("## ")
            for start in range(0, len(section), 1050):
                part = section[start:start + 1200].strip()
                if len(part) < 80:
                    continue
                output.append({"document_id": path.stem, "source": path.as_posix(),
                               "heading": heading, "text": part})
    if not output:
        raise ValueError("No playbook chunks found")
    return output


def vector_literal(values: Iterable[float]) -> str:
    return "[" + ",".join(str(float(v)) for v in values) + "]"


def build_index(
    factory: sessionmaker[Session], root: str | Path = "knowledge/playbook",
) -> dict[str, Any]:
    config = settings()
    if config.embedding_dimensions != 768:
        raise ValueError("Migration v3 fixes embedding dimensions at 768; migrate before changing")
    items = chunks(root)
    manifest = {"chunks": items, "chunk_version": CHUNK_VERSION,
                "embedding_model": config.embedding_model, "dimensions": 768,
                "embedding_provider": "vertex" if config.embedding_model.startswith("gemini-") else "openai",
                "playbook_version": config.playbook_version}
    index_id = hashlib.sha256(json.dumps(manifest, sort_keys=True).encode()).hexdigest()
    with factory() as session:
        existing = session.scalar(text("SELECT index_id FROM knowledge_builds WHERE index_id=:id"),
                                  {"id": index_id})
    if existing:
        with factory.begin() as session:
            session.execute(text("SELECT pg_advisory_xact_lock(928418)"))
            session.execute(text("UPDATE knowledge_builds SET active=false"))
            session.execute(text("UPDATE knowledge_builds SET active=true WHERE index_id=:id"),
                            {"id": index_id})
        return {"index_id": index_id, "chunks": len(items), "cached": True}
    vectors = []
    for offset in range(0, len(items), 16):
        vectors.extend(embed([f"{x['document_id']} / {x['heading']}\n{x['text']}"
                              for x in items[offset:offset + 16]]))
    with factory.begin() as session:
        session.execute(text("SELECT pg_advisory_xact_lock(928418)"))
        # Entire build becomes visible atomically; failed builds retain the previous active index.
        session.execute(text("UPDATE knowledge_builds SET active=false"))
        session.execute(text("INSERT INTO knowledge_builds(index_id, active, metadata) "
                             "VALUES (:id,true,CAST(:metadata AS jsonb)) "
                             "ON CONFLICT(index_id) DO UPDATE SET active=true"),
                        {"id": index_id, "metadata": json.dumps({k: v for k, v in manifest.items()
                                                                if k != "chunks"})})
        for item, vector in zip(items, vectors, strict=True):
            chunk_id = hashlib.sha256((index_id + json.dumps(item, sort_keys=True)).encode()).hexdigest()
            session.execute(text("INSERT INTO knowledge_chunks "
                "(chunk_id,index_id,document_id,source,heading,content,embedding) "
                "VALUES (:chunk_id,:index_id,:document_id,:source,:heading,:content,CAST(:vector AS vector)) "
                "ON CONFLICT(chunk_id) DO NOTHING"),
                {**item, "chunk_id": chunk_id, "index_id": index_id,
                 "content": item["text"], "vector": vector_literal(vector)})
    return {"index_id": index_id, "chunks": len(items), "cached": False}


def retrieve(
    session: Session, query: str, limit: int = 6,
) -> tuple[str, list[dict[str, str]]]:
    config = settings()
    build = session.execute(text("SELECT index_id,metadata FROM knowledge_builds WHERE active"))
    build = build.mappings().first()
    if build is None:
        raise RuntimeError("Knowledge index is not ready; run indexer")
    if build["metadata"]["embedding_model"] != config.embedding_model:
        raise RuntimeError("Embedding model differs from active index; reindex first")
    provider = "vertex" if config.embedding_model.startswith("gemini-") else "openai"
    if build["metadata"].get("embedding_provider", "openai") != provider:
        raise RuntimeError("Embedding provider differs from active index; reindex first")
    if build["metadata"].get("playbook_version") != config.playbook_version:
        raise RuntimeError("Playbook version differs from active index; reindex first")
    if limit < 1:
        raise ValueError("Retrieval limit must be positive")
    # BM25 document frequency and average length must use the entire active
    # corpus, not just dense hits or a prefiltered keyword candidate set.
    corpus = session.execute(text("SELECT chunk_id,document_id,source,heading,content "
        "FROM knowledge_chunks WHERE index_id=:index ORDER BY chunk_id"),
        {"index": build["index_id"]}).mappings().all()
    documents = {row["chunk_id"]: dict(row) for row in corpus}
    lexical = bm25_ranking(build["index_id"],
        tuple((row["chunk_id"], row["content"]) for row in corpus), query,
        k1=config.rag_bm25_k1, b=config.rag_bm25_b) if config.rag_bm25_weight else []
    dense = []
    if config.rag_vector_weight:
        vector = embed([query])[0]
        dense = session.execute(text("SELECT chunk_id FROM knowledge_chunks WHERE index_id=:index "
            "ORDER BY embedding <=> CAST(:vector AS vector), chunk_id LIMIT 16"),
            {"index": build["index_id"], "vector": vector_literal(vector)}).scalars().all()
    ranking = weighted_rrf([(config.rag_vector_weight, dense),
                            (config.rag_bm25_weight, lexical)])
    selected = []
    for chunk_id in ranking:
        selected.append(documents[chunk_id])
        if len(selected) == limit:
            break
    if not selected:
        raise RuntimeError("No supporting knowledge found")
    return build["index_id"], selected
