"""Evaluate the current reranker on frozen candidate pools, without retrieval or labels."""

import argparse
import hashlib
import json
import sys
from copy import deepcopy
from datetime import UTC, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "backend"))

from app.copilot.applicability import (  # noqa: E402
    exclusion_reason,
    policy_hash,
)
from app.copilot.reranker import (  # noqa: E402
    INSTRUCTIONS,
    RERANK_VERSION,
    history_state,
    repair_coverage,
    rerank,
)
from app.copilot.topics import merge_documents  # noqa: E402
from app.core.config import settings  # noqa: E402

from scripts.render_chunk_review import catalog_snapshot  # noqa: E402


def replay_case(case, catalog, *, repair_only=False):
    plan = deepcopy(case["retrieval_plan"])
    rankings = [[catalog[key] for key in item["retrieved_chunk_ids"]]
                for item in [*plan["queries"], plan["policy_query"]]]
    pool = {d["chunk_id"]: d for ranking in rankings for d in ranking}
    if list(pool) != plan["reranker"]["candidate_chunk_ids"]:
        raise ValueError("Frozen candidate ordering differs")
    needs = [{key: item[key] for key in ("topic", "query", "evidence_paths") if key in item}
             for item in plan["queries"]]
    if repair_only:
        audit = plan["reranker"]
        state = history_state(case["evidence"])
        requested = {q["topic"] for q in needs if "topic" in q}
        excluded = [{"chunk_id": d["chunk_id"], "reason": reason} for d in pool.values()
                    if (reason := exclusion_reason(d, requested, state))]
        if excluded != audit.get("excluded_candidates"):
            raise ValueError("Cannot reuse selections: eligibility changed")
        docs = [pool[id] for id in plan["selected_chunk_ids"]]
        if any(exclusion_reason(d, requested, state) for d in docs):
            raise ValueError("Selection contains an ineligible source")
        audit["generation_reranker_version"] = audit["version"]
        audit.update(version=RERANK_VERSION, applicability_sha256=policy_hash(),
                     selection_repair_only=True)
        docs = repair_coverage(needs, list(pool.values()), docs, audit, state)
    else:
        docs, audit = rerank(needs, list(pool.values()), merge_documents(rankings),
                             evidence=case["evidence"])
    plan["reranker"] = audit
    plan["selected_chunk_ids"] = [d["chunk_id"] for d in docs]
    return {**case, "retrieval_plan": plan, "retrieved_documents": docs}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path,
                        default=ROOT / "reports/rag_bm25_retrieval_validation.json")
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--resume", action="store_true")
    parser.add_argument("--repair-only", action="store_true",
                        help="Reuse model selections; apply only deterministic scope coverage repair")
    args = parser.parse_args()
    if args.source.resolve() == args.output.resolve():
        raise ValueError("Keep the baseline unchanged")
    source = json.loads(args.source.read_text(encoding="utf-8"))
    if args.repair_only and source["identity"].get("reranker_instruction_sha256") != hashlib.sha256(INSTRUCTIONS.encode()).hexdigest():
        raise ValueError("Cannot reuse selections from a different prompt")
    binding, catalog = catalog_snapshot("knowledge/playbook")
    if binding["reference_index_id"] != source["identity"]["index_id"]:
        raise ValueError("Playbook does not match the frozen index")
    config = settings()
    if (config.llm_model, config.google_cloud_project, config.google_cloud_location) != (
            source["identity"]["copilot_model"], source["identity"]["project"],
            source["identity"]["location"]):
        raise ValueError("Keep the model, project and location fixed for this comparison")
    identity = {**source["identity"], "reranker_version": RERANK_VERSION,
                "evaluation_mode": "frozen-selection-coverage-repair" if args.repair_only else "frozen-candidate-rerank",
                "reranker_instruction_sha256": hashlib.sha256(INSTRUCTIONS.encode()).hexdigest(),
                "applicability_sha256": policy_hash(),
                "frozen_candidates_sha256": hashlib.sha256(args.source.read_bytes()).hexdigest()}
    report = {"identity": identity, "started_at": datetime.now(UTC).isoformat(), "cases": [],
              "source": str(args.source), "limitations": [
                  "Same candidate IDs, ordering, evidence, model and six-chunk budget as baseline.",
                  "Embeddings/retrieval are not regenerated; repair-only also reuses model outputs.",
                  "Development cases, not an independent holdout; no annotation input to reranker."]}
    if args.output.exists():
        if not args.resume:
            raise ValueError("Output exists; use --resume or a new path")
        report = json.loads(args.output.read_text(encoding="utf-8"))
        if report["identity"] != identity:
            raise ValueError("Cannot resume a different experiment")
    catalog = {c["chunk_id"]: {k: v for k, v in c.items() if k in
               ("chunk_id", "document_id", "source", "heading", "content")} for c in catalog}
    done = {c["case_id"] for c in report["cases"]}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    for i, case in enumerate(source["cases"], 1):
        if case["case_id"] in done:
            continue
        row = replay_case(case, catalog, repair_only=args.repair_only)
        report["cases"].append(row)
        report["finished_at"] = datetime.now(UTC).isoformat()
        temp = args.output.with_suffix(".json.next")
        temp.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        temp.replace(args.output)
        print(f"{i}/{len(source['cases'])} {case['case_id']} "
              f"{row['retrieval_plan']['reranker']['status']}", flush=True)
    if not args.repair_only and any(c["retrieval_plan"]["reranker"]["status"] != "completed" for c in report["cases"]):
        raise RuntimeError("Report contains reranker fallbacks; inspect before comparing")


if __name__ == "__main__":
    main()
