"""Versioned Markdown ingestion, Gemini embeddings, pgvector + lexical RRF retrieval."""

import hashlib
import json
import re
from collections.abc import Iterable
from pathlib import Path
from typing import Any

from sqlalchemy import text
from sqlalchemy.orm import Session, sessionmaker

from app.copilot.gemini import embed
from app.core.config import settings

CHUNK_VERSION = "headings-char1200-overlap150-v1"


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
    vector = embed([query], task="RETRIEVAL_QUERY")[0]
    terms = list(dict.fromkeys(re.findall(r"[^\W\d_]{2,}", query.lower())))
    params = {"index": build["index_id"], "vector": vector_literal(vector),
              "query": " OR ".join(terms)}
    dense = session.execute(text("SELECT chunk_id FROM knowledge_chunks WHERE index_id=:index "
        "ORDER BY embedding <=> CAST(:vector AS vector) LIMIT 16"), params).scalars().all()
    lexical = session.execute(text("SELECT chunk_id FROM knowledge_chunks WHERE index_id=:index "
        "AND search @@ websearch_to_tsquery('simple', :query) "
        "ORDER BY ts_rank(search, websearch_to_tsquery('simple', :query)) DESC LIMIT 16"),
        params).scalars().all()
    scores = {}
    for ranking in [dense, lexical]:
        for rank, chunk_id in enumerate(ranking, 1):
            scores[chunk_id] = scores.get(chunk_id, 0) + 1 / (60 + rank)
    selected, counts = [], {}
    for chunk_id in sorted(scores, key=lambda key: (-scores[key], key)):
        row = session.execute(text("SELECT chunk_id,document_id,source,heading,content "
                                   "FROM knowledge_chunks WHERE chunk_id=:id"),
                              {"id": chunk_id}).mappings().one()
        if counts.get(row["document_id"], 0) >= 2:
            continue
        counts[row["document_id"]] = counts.get(row["document_id"], 0) + 1
        selected.append(dict(row))
        if len(selected) == limit:
            break
    if not selected:
        raise RuntimeError("No supporting knowledge found")
    return build["index_id"], selected
