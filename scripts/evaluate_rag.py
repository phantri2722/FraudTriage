"""Evaluate the pgvector/RRF/rule/brief pipeline on the frozen 31-case dataset.

Run with `uv run --group evaluation python scripts/evaluate_rag.py --init-db`.
Uses an isolated local PostgreSQL database, never the production active index.
"""

import argparse
import asyncio
import hashlib
import json
import math
import os
import sys
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from datetime import UTC, datetime
from importlib.metadata import version
from pathlib import Path
from statistics import mean

from pydantic import ValidationError

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "backend"))
os.environ["RAGAS_DO_NOT_TRACK"] = "true"

from app.copilot.applicability import policy_hash  # noqa: E402
from app.copilot.knowledge import (  # noqa: E402
    RETRIEVAL_VERSION,
    build_index,
    chunks,
    retrieval_config,
)
from app.copilot.models import BriefJob  # noqa: E402
from app.copilot.openai_provider import ProviderError  # noqa: E402
from app.copilot.reranker import RERANK_VERSION  # noqa: E402
from app.copilot.service import PROMPT_VERSION, event_handler, retrieve_context  # noqa: E402
from app.copilot.topics import TOPIC_VERSION  # noqa: E402
from app.core.config import settings  # noqa: E402
from app.core.db import Base  # noqa: E402
from app.core.events import Event  # noqa: E402
from sqlalchemy import create_engine, text  # noqa: E402
from sqlalchemy.orm import sessionmaker  # noqa: E402

from evaluation.inputs import (  # noqa: E402
    JUDGE_INPUT_VERSION,
    generation_sample,
    validate_cached_scores,
)

METRICS = ["faithfulness", "response_relevancy", "context_precision_without_reference",
           "context_relevance"]


def judge_adapter_name():
    return ("deepseek-chat-json-low-v1" if settings().ragas_judge_model.startswith("deepseek-")
            else "vertex-rest-low-v1")


def summarize(report):
    rows = report["cases"]
    report["summary"] = {"cases": len(rows), "generation_completed": sum("brief" in r for r in rows),
                         "retrieval_completed": sum("brief" in r or "retrieval_plan" in r for r in rows),
                         "ragas_completed": sum(all(k in r.get("ragas", {}) for k in METRICS)
                                                for r in rows)}
    for key in METRICS:
        values = [r["ragas"][key]["value"] for r in rows if key in r.get("ragas", {})]
        report["summary"][f"ragas_{key}"] = mean(values) if values else None
    latencies = sorted(r["brief"]["generation_latency_ms"] for r in rows
                       if isinstance(r.get("brief", {}).get("generation_latency_ms"), (int, float)))
    report["summary"]["generation_p95_ms"] = (
        latencies[max(0, math.ceil(.95 * len(latencies)) - 1)] if latencies else None)


def save(report, path):
    summarize(report)
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(".json.next")
    temporary.write_text(json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False),
                         encoding="utf-8")
    temporary.replace(path)


def render_report(report, path):
    def fmt(value):
        return f"{value:.4f}" if value is not None else "N/A"

    identity, summary = report["identity"], report["summary"]
    lines = ["# FraudTriage RAG evaluation — Vertex AI", "",
             "Ragas on the captured task/evidence/topic queries and original model response; "
             "retrieved documents are supplied separately as contexts.", "",
             f"Project: `{identity['project']}`; embedding: `{identity['embedding_model']}`; "
             f"copilot: `{identity['copilot_model']}`; judge: `{identity['judge_model']}`.", "",
             f"Dataset: `{identity['dataset_version']}`; index: `{identity['index_id']}`.", "",
             "| Metric | Value |", "| --- | ---: |"]
    for key, value in summary.items():
        lines.append(f"| {key} | {fmt(value)} |")
    lines += ["", "| Case | Faithfulness | Response relevancy | Context precision (no reference) | Context relevance |",
              "| --- | ---: | ---: | ---: | ---: |"]
    for row in report["cases"]:
        scores = row.get("ragas", {})
        values = [scores.get(key, {}).get("value") for key in METRICS]
        lines.append(f"| {row['case_id']} | " + " | ".join(fmt(v) for v in values) + " |")
    lines += ["", "Ragas scores do not establish completeness or independent human acceptance.", ""]
    path.with_suffix(".md").write_text("\n".join(lines), encoding="utf-8")


def initialize(engine):
    # This runner refuses to initialize anything except its explicitly isolated database.
    if engine.url.database != "fraudtriage_rag_eval":
        raise ValueError("--init-db requires database fraudtriage_rag_eval")
    with engine.begin() as connection:
        connection.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))
        connection.execute(text("CREATE SCHEMA IF NOT EXISTS rag_eval"))
        connection.execute(text("""CREATE TABLE IF NOT EXISTS knowledge_builds (
            index_id text PRIMARY KEY, active boolean NOT NULL DEFAULT false,
            metadata jsonb NOT NULL, created_at timestamptz NOT NULL DEFAULT now())"""))
        connection.execute(text("CREATE UNIQUE INDEX IF NOT EXISTS eval_one_active "
                                "ON knowledge_builds(active) WHERE active"))
        connection.execute(text("""CREATE TABLE IF NOT EXISTS knowledge_chunks (
            chunk_id text PRIMARY KEY, index_id text NOT NULL REFERENCES knowledge_builds(index_id),
            document_id text NOT NULL, source text NOT NULL, heading text NOT NULL,
            content text NOT NULL, embedding vector(768) NOT NULL,
            search tsvector GENERATED ALWAYS AS (to_tsvector('simple', content)) STORED)"""))
        connection.execute(text("CREATE INDEX IF NOT EXISTS eval_dense ON knowledge_chunks "
                                "USING hnsw (embedding vector_cosine_ops)"))
        connection.execute(text("CREATE INDEX IF NOT EXISTS eval_lexical ON knowledge_chunks "
                                "USING gin(search)"))
    Base.metadata.create_all(engine)


def reuse_completed(path, identity, items):
    """Reuse case-independent outputs only with identical inputs and pipeline."""
    previous = json.loads(path.read_text(encoding="utf-8"))
    excluded = {"dataset_version", "dataset_sha256"}
    for key, value in identity.items():
        if key not in excluded and previous["identity"].get(key) != value:
            raise ValueError(f"Cannot reuse {path.name}: pipeline identity differs at {key}")
    expected = {case["case_id"]: case for case in items}
    result = []
    for old in previous["cases"]:
        case = expected.get(old["case_id"])
        if case is None or "brief" not in old or "generation_error" in old:
            continue
        for key in ["evidence", "reference", "relevant_sections", "required_checklist",
                    "expected_topics", "annotation_version"]:
            if old.get(key) != case.get(key):
                raise ValueError(f"Cannot reuse {old['case_id']}: {key} differs")
        row = dict(case)
        for key in ["brief"]:
            if key in old:
                row[key] = old[key]
        row["generation_reused_from"] = {
            "path": str(path), "sha256": hashlib.sha256(path.read_bytes()).hexdigest()}
        result.append(row)
    return result


def extend_metric_results(path, identity, items):
    """Reuse metric results only when inputs and pipeline match; add missing metrics."""
    previous = json.loads(path.read_text(encoding="utf-8"))
    for key, value in identity.items():
        if key != "metrics" and previous["identity"].get(key) != value:
            raise ValueError(f"Cannot extend metrics: identity differs at {key}")
    expected = {c["case_id"]: c for c in items}
    old = {c["case_id"]: c for c in previous["cases"]}
    if set(old) != set(expected):
        raise ValueError("Cannot extend metrics: case set differs")
    provenance = {"path": str(path), "sha256": hashlib.sha256(path.read_bytes()).hexdigest()}
    rows = []
    for case_id, case in expected.items():
        source = old[case_id]
        if (source["evidence"] != case["evidence"] or "brief" not in source
                or "generation_error" in source or "judge_error" in source):
            raise ValueError(f"Cannot extend metrics for {case_id}: incomplete or different input")
        row = {**case, "brief": source["brief"],
               "ragas_partial": {k: v for k, v in source.get("ragas", {}).items() if k in METRICS},
               "generation_reused_from": provenance,
               "metrics_reused_from": provenance,
               "judge_user_input": source.get("judge_user_input"),
               "judge_input_sha256": source.get("judge_input_sha256")}
        rows.append(row)
    return rows


async def judge_rows(report, path, workers=4):
    # Validate every sample/cache before making any paid judge/embedding request.
    if report["identity"].get("judge_input_version") != JUDGE_INPUT_VERSION:
        raise ValueError("Unsupported evaluation input version")
    samples = {}
    for row in report["cases"]:
        if "brief" in row:
            sample = generation_sample(row)
            validate_cached_scores(row, sample)
            samples[row["case_id"]] = sample

    from ragas.metrics.collections import (
        AnswerRelevancy,
        ContextPrecisionWithoutReference,
        ContextRelevance,
        Faithfulness,
    )

    from evaluation.vertex_judge import VertexEmbeddings, VertexJudge

    judge = VertexJudge(settings().ragas_judge_model)
    embeddings = VertexEmbeddings()
    semaphore = asyncio.Semaphore(workers)

    async def score(row):
        if "brief" not in row or all(k in row.get("ragas", {}) for k in METRICS):
            return
        async with semaphore:
            if row.get("judge_error"):
                row.setdefault("previous_judge_failures", []).append({
                    "error": row["judge_error"], "detail": row.get("judge_error_detail")})
            sample = samples[row["case_id"]]
            prompt, response = sample["user_input"], sample["response"]
            evidence, contexts = sample["evidence_context"], sample["retrieved_contexts"]
            row["judge_user_input"] = prompt
            row["judge_input_sha256"] = sample["sha256"]
            try:
                partial = row.setdefault("ragas_partial", dict(row.get("ragas", {})))
                tasks = {
                    "faithfulness": lambda: Faithfulness(llm=judge).ascore(
                        user_input=prompt, response=response,
                        retrieved_contexts=["EVIDENCE: " + evidence, *contexts]),
                    "response_relevancy": lambda: AnswerRelevancy(
                        llm=judge, embeddings=embeddings, strictness=3).ascore(
                            user_input=prompt, response=response),
                    "context_precision_without_reference": lambda: ContextPrecisionWithoutReference(
                        llm=judge).ascore(user_input=prompt, response=response,
                                        retrieved_contexts=contexts),
                    "context_relevance": lambda: ContextRelevance(llm=judge).ascore(
                        user_input=prompt, retrieved_contexts=contexts),
                }
                for key, task in tasks.items():
                    if key in partial:
                        continue
                    result = await task()
                    if not math.isfinite(float(result.value)):
                        raise ValueError("Non-finite metric")
                    partial[key] = {"value": float(result.value),
                                    "reason": getattr(result, "reason", None)}
                    row["judge_adapter"] = judge_adapter_name()
                    save(report, path)
                    print(f"judged {row['case_id']} {key}", flush=True)
                row["ragas"] = dict(partial)
                row.pop("judge_error", None)
                row.pop("judge_error_detail", None)
                print(f"judged {row['case_id']}", flush=True)
            except Exception as exc:
                row["judge_error"] = type(exc).__name__
                if isinstance(exc, ProviderError):
                    # ProviderError messages are sanitized by the transport (no response body).
                    row["judge_error_detail"] = str(exc)
                print(f"judge_failed {row['case_id']}: {type(exc).__name__}", flush=True)
            save(report, path)

    await asyncio.gather(*(score(row) for row in report["cases"]))
    report["judge_usage_this_run"] = {
        "requests": len(judge.usage),
        "total_tokens": sum(u.get("total_tokens", 0) for u in judge.usage),
        "relevancy_embedding_texts": embeddings.text_count,
        "relevancy_embedding_model": settings().embedding_model,
    }


def frozen_context_provider(path, identity, items):
    """Freeze retrieval while comparing a new generation prompt on identical cases."""
    previous = json.loads(path.read_text(encoding="utf-8"))
    for key in identity:
        if key not in {"prompt_version", "frozen_context_source"}:
            if previous["identity"].get(key) != identity[key]:
                raise ValueError(f"Frozen context identity differs at {key}")
    rows = {row["case_id"]: row for row in previous["cases"]}
    if set(rows) != {case["case_id"] for case in items}:
        raise ValueError("Frozen context case set differs")
    contexts = {}
    for case in items:
        row = rows[case["case_id"]]
        if row["evidence"] != case["evidence"] or "brief" not in row:
            raise ValueError("Frozen context evidence differs or brief is missing")
        brief = row["brief"]
        documents = brief.get("generation_documents", brief["citations"])
        plan = brief["retrieval_plan"]
        ids = [doc["chunk_id"] for doc in documents]
        if (not 1 <= len(ids) <= 6 or len(set(ids)) != len(ids)
                or ids != plan["selected_chunk_ids"] or brief["index_id"] != identity["index_id"]):
            raise ValueError("Invalid frozen context selection")
        key = json.dumps(case["evidence"], sort_keys=True)
        contexts[key] = (brief["index_id"], documents, plan)

    def provide(session, evidence):
        return deepcopy(contexts[json.dumps(evidence, sort_keys=True)])

    return provide


def frozen_retrieval_provider(path, items):
    """Use actual saved retrieval, verified against the current playbook and pipeline."""
    from scripts.render_chunk_review import catalog_snapshot

    previous = json.loads(path.read_text(encoding="utf-8"))
    binding, catalog = catalog_snapshot("knowledge/playbook")
    expected = {"index_id": binding["reference_index_id"], "topic_version": TOPIC_VERSION,
                "retrieval_version": RETRIEVAL_VERSION, "retrieval_config": retrieval_config(),
                "reranker_version": RERANK_VERSION, "applicability_sha256": policy_hash(),
                "copilot_model": settings().llm_model, "embedding_model": settings().embedding_model,
                "playbook_version": settings().playbook_version}
    for key, value in expected.items():
        if previous["identity"].get(key) != value:
            raise ValueError(f"Frozen retrieval pipeline differs at {key}")
    rows = {r["case_id"]: r for r in previous["cases"]}
    if len(rows) != len(previous["cases"]):
        raise ValueError("Duplicate frozen retrieval case")
    catalog = {c["chunk_id"]: c for c in catalog}
    contexts = {}
    for case in items:
        row = rows[case["case_id"]]
        if row["evidence"] != case["evidence"]:
            raise ValueError("Frozen retrieval evidence differs")
        docs, plan = row["retrieved_documents"], row["retrieval_plan"]
        ids = [d["chunk_id"] for d in docs]
        if not 1 <= len(ids) <= 6 or len(set(ids)) != len(ids) or ids != plan["selected_chunk_ids"]:
            raise ValueError("Invalid frozen retrieval selection")
        for doc in docs:
            original = catalog[doc["chunk_id"]]
            if any(doc[key] != original[key] for key in ("content", "heading", "source", "document_id")):
                raise ValueError("Frozen retrieval source content differs")
        contexts[json.dumps(case["evidence"], sort_keys=True)] = (expected["index_id"], docs, plan)

    def provide(session, evidence):
        return deepcopy(contexts[json.dumps(evidence, sort_keys=True)])

    return provide, {"index_id": expected["index_id"], "chunks": len(catalog)}


def prepare_rejudge(path, items):
    """Preserve generation; reuse Ragas only when every judge input/config is unchanged."""
    previous = json.loads(path.read_text(encoding="utf-8"))
    report = deepcopy(previous)
    config = settings()
    if previous["identity"].get("embedding_model") != config.embedding_model:
        raise ValueError("Rejudge must preserve the relevance embedding model")
    expected = {c["case_id"]: c for c in items}
    rows = {c["case_id"]: c for c in report["cases"]}
    if len(rows) != len(report["cases"]) or set(rows) != set(expected):
        raise ValueError("Rejudge case set differs")
    updates = {"judge_model": config.ragas_judge_model, "relevancy_strictness": 3,
               "judge_adapter": judge_adapter_name(), "ragas_version": version("ragas"),
               "judge_input_version": JUDGE_INPUT_VERSION,
               "metrics": METRICS}
    reuse_ragas = all(previous["identity"].get(key) == value for key, value in updates.items())
    provenance = {"path": str(path), "sha256": hashlib.sha256(path.read_bytes()).hexdigest()}
    for case_id, row in rows.items():
        if row["evidence"] != expected[case_id]["evidence"] or "brief" not in row:
            raise ValueError("Rejudge requires identical evidence and a completed brief")
        sample = generation_sample(row)
        if reuse_ragas and (row.get("ragas") or row.get("ragas_partial")):
            validate_cached_scores(row, sample)
            row["ragas_reused_from"] = provenance
        else:
            for key in ("ragas", "ragas_partial"):
                row.pop(key, None)
        if row.get("judge_error"):
            row.setdefault("previous_judge_failures", []).append({"error": row.pop("judge_error")})
            row.pop("judge_error_detail", None)
    report["identity"].update(updates)
    report["rejudged_from"] = provenance
    report["rejudged_at"] = datetime.now(UTC).isoformat()
    report.pop("finished_at", None)
    report.pop("judge_usage_this_run", None)
    return report


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--init-db", action="store_true")
    parser.add_argument("--resume", action="store_true")
    parser.add_argument("--reuse-from", type=Path, action="append", default=[])
    parser.add_argument("--extend-from", type=Path,
                        help="Keep existing scores for identical inputs; judge added metrics only")
    parser.add_argument("--frozen-contexts-from", type=Path,
                        help="Regenerate and rejudge with the exact previous retrieved contexts")
    parser.add_argument("--frozen-retrieval-from", type=Path,
                        help="Generate on verified saved retrieval using an in-memory evaluation DB")
    parser.add_argument("--rejudge-from", type=Path,
                        help="Judge captured generation calls without regenerating briefs")
    parser.add_argument("--retrieval-only", action="store_true")
    parser.add_argument("--skip-judge", action="store_true")
    parser.add_argument("--dataset", type=Path, default=ROOT / "evaluation/datasets/real_test_31.json")
    parser.add_argument("--limit", type=int)
    parser.add_argument("--generation-workers", type=int, choices=range(1, 5), default=1)
    parser.add_argument("--judge-workers", type=int, choices=range(1, 9), default=4)
    parser.add_argument("--output", type=Path, default=ROOT / "reports/rag_current_evaluation.json")
    args = parser.parse_args()
    config = settings()
    dataset = json.loads(args.dataset.read_text(encoding="utf-8"))
    # Offline fraud labels and annotations never enter generation or judging.
    items = [{k: c[k] for k in ["case_id", "source_row_index", "offline_is_fraud", "evidence"]}
             for c in dataset["cases"]][:args.limit]
    dataset_version = dataset["version"] + ":all"
    if not items:
        raise ValueError("No cases selected")
    if args.rejudge_from:
        if args.resume or args.frozen_retrieval_from or args.frozen_contexts_from or args.skip_judge or args.retrieval_only:
            raise ValueError("Use --rejudge-from alone for the initial rejudge")
        if args.output.resolve() == args.rejudge_from.resolve():
            raise ValueError("Keep the rejudge source unchanged")
        report = prepare_rejudge(args.rejudge_from, items)
        save(report, args.output)
        asyncio.run(judge_rows(report, args.output, args.judge_workers))
        report["finished_at"] = datetime.now(UTC).isoformat()
        save(report, args.output)
        render_report(report, args.output)
        print(json.dumps(report["summary"], indent=2), flush=True)
        if any("judge_error" in row for row in report["cases"]):
            raise SystemExit(1)
        return
    context_provider = retrieve_context
    if args.frozen_retrieval_from:
        if args.frozen_retrieval_from.resolve() == args.output.resolve():
            raise ValueError("Keep the frozen retrieval source unchanged")
        if args.frozen_contexts_from or args.retrieval_only or args.init_db:
            raise ValueError("Frozen retrieval generation cannot be combined with other retrieval modes")
        context_provider, index = frozen_retrieval_provider(args.frozen_retrieval_from, items)
        engine = create_engine("sqlite://")
        Base.metadata.create_all(engine)
        factory = sessionmaker(engine, expire_on_commit=False)
    else:
        url = os.getenv("RAG_EVAL_DATABASE_URL",
                        "postgresql+psycopg://postgres@127.0.0.1:55432/fraudtriage_rag_eval")
        engine = create_engine(url, connect_args={"options": "-csearch_path=rag_eval,public"})
        if args.init_db:
            initialize(engine)
        factory = sessionmaker(engine, expire_on_commit=False)
        index = build_index(factory)
    corpus = chunks("knowledge/playbook")
    identity = {"dataset_version": dataset_version, "dataset_sha256": hashlib.sha256(
        json.dumps(items, ensure_ascii=False, sort_keys=True).encode()).hexdigest(),
        "index_id": index["index_id"], "embedding_model": config.embedding_model,
        "provider": "vertex", "project": config.google_cloud_project,
        "location": config.google_cloud_location,
        "prompt_version": PROMPT_VERSION, "topic_version": TOPIC_VERSION,
        "retrieval_version": RETRIEVAL_VERSION,
        "retrieval_config": retrieval_config(),
        "reranker_version": RERANK_VERSION, "rerank_enabled": config.rag_rerank,
        "applicability_sha256": policy_hash(),
        "evaluation_mode": "retrieval" if args.retrieval_only else "brief",
        "metrics": METRICS, "relevancy_strictness": 3,
        "judge_input_version": JUDGE_INPUT_VERSION,
        "judge_adapter": judge_adapter_name(),
        "copilot_model": config.llm_model, "judge_model": config.ragas_judge_model,
        "playbook_version": config.playbook_version, "ragas_version": version("ragas")}
    if args.frozen_retrieval_from:
        identity["frozen_retrieval_source"] = {
            "path": str(args.frozen_retrieval_from),
            "sha256": hashlib.sha256(args.frozen_retrieval_from.read_bytes()).hexdigest()}
    if args.frozen_contexts_from:
        if args.output.resolve() == args.frozen_contexts_from.resolve():
            raise ValueError("Keep the frozen-context source report unchanged")
        identity["frozen_context_source"] = {
            "path": str(args.frozen_contexts_from),
            "sha256": hashlib.sha256(args.frozen_contexts_from.read_bytes()).hexdigest()}
        context_provider = frozen_context_provider(args.frozen_contexts_from, identity, items)
    report = {"identity": identity, "started_at": datetime.now(UTC).isoformat(), "cases": []}
    report["limitations"] = [
        "31 stratified ML-test rows from synthetic Sparkov; not population-weighted accuracy.",
        "No label-based retrieval precision/recall is calculated or used for acceptance.",
        "Ragas user_input contains actual system instructions, evidence and all selected topic queries; "
        "retrieved documents are separate contexts. Response is the original model output.",
        "Task similarity is sensitive to instructions, JSON format and evidence length; "
        "Response Relevancy is not a checklist completeness metric.",
        "Context Recall is not scored: validated reference answers/contexts are unavailable."]
    if args.resume and args.output.exists():
        report = json.loads(args.output.read_text(encoding="utf-8"))
        if report["identity"] != identity:
            raise ValueError("Cannot resume: dataset, index or model identity changed")
    elif args.extend_from:
        if args.output.resolve() == args.extend_from.resolve():
            raise ValueError("Keep the source report; use a different output path")
        report["cases"] = extend_metric_results(args.extend_from, identity, items)
        report["metric_extension_source"] = str(args.extend_from)
    known = {row["case_id"] for row in report["cases"]}
    for source in args.reuse_from:
        for row in reuse_completed(source, identity, items):
            if row["case_id"] not in known:
                report["cases"].append(row)
                known.add(row["case_id"])
    save(report, args.output)
    if not args.frozen_retrieval_from:
        with factory() as session:
            database_chunks = session.execute(text("SELECT chunk_id,document_id,heading FROM "
                                                   "knowledge_chunks WHERE index_id=:id"),
                                              {"id": index["index_id"]}).mappings().all()
        if len(database_chunks) != len(corpus):
            raise ValueError("Index does not match playbook chunk count")
    existing = {row["case_id"]: row for row in report["cases"]}
    pending = []
    for case in items:
        row = existing.get(case["case_id"])
        if row and ("brief" in row or (args.retrieval_only and "retrieval_plan" in row)):
            continue
        pending.append((case, dict(row or case)))

    def evaluate_case(item):
        case, row = item
        if row.get("generation_error"):
            row.setdefault("previous_generation_failures", []).append(row["generation_error"])
        if args.retrieval_only:
            with factory() as session:
                _, documents, plan = retrieve_context(session, case["evidence"])
            row.update(retrieved_documents=documents, retrieval_plan=plan)
            print(f"retrieved {case['case_id']}: {len(documents)} chunks", flush=True)
            return row
        try:
            event = Event(event_type="brief.requested", transaction_id=case["case_id"],
                          correlation_id="rag-evaluation", payload={"evidence": case["evidence"]})
            with factory.begin() as session:
                event_handler(session, event, context_provider=context_provider)
                session.flush()
                brief = session.get(BriefJob, event.event_id).data
                # Evaluation leaves no application jobs/outbox behind.
                session.rollback()
            row["brief"] = brief
            row.pop("generation_error", None)
            row.pop("generation_error_detail", None)
            row.pop("generation_grounding_error", None)
            row.pop("generation_validation_errors", None)
            row.pop("generation_validation_failures", None)
            print(f"generated {case['case_id']}", flush=True)
        except Exception as exc:
            row["generation_error"] = type(exc).__name__
            if hasattr(exc, "generation_validation_failures"):
                row["generation_validation_failures"] = exc.generation_validation_failures
            if isinstance(exc, ProviderError):
                row["generation_error_detail"] = str(exc)
            elif isinstance(exc, ValidationError):
                row["generation_validation_errors"] = [
                    {"loc": error["loc"], "type": error["type"]} for error in exc.errors()]
            print(f"generation_failed {case['case_id']}: {type(exc).__name__}", flush=True)
            # Preserve retrieval trace even when generation fails.
            try:
                with factory() as session:
                    _, documents, plan = context_provider(session, case["evidence"])
                row["retrieval_plan"] = plan
                row["retrieved_documents"] = documents
            except Exception as retrieval_exc:
                row["retrieval_error"] = type(retrieval_exc).__name__
        return row

    # In-memory SQLite is used by frozen modes and must stay on the caller thread.
    if args.generation_workers > 1 and engine.dialect.name == "sqlite":
        parser.error("Parallel generation requires the PostgreSQL evaluation database")

    def persist(completed):
        for row in completed:
            prior = existing.get(row["case_id"])
            if prior is None:
                report["cases"].append(row)
            else:
                prior.clear()
                prior.update(row)
            save(report, args.output)

    if args.generation_workers == 1:
        persist(map(evaluate_case, pending))
    else:
        with ThreadPoolExecutor(max_workers=args.generation_workers) as pool:
            persist(pool.map(evaluate_case, pending))
    if not args.retrieval_only and not args.skip_judge:
        asyncio.run(judge_rows(report, args.output, args.judge_workers))
    report["finished_at"] = datetime.now(UTC).isoformat()
    save(report, args.output)
    render_report(report, args.output)
    print(json.dumps(report["summary"], indent=2), flush=True)
    engine.dispose()
    if any("generation_error" in row or "judge_error" in row for row in report["cases"]):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
