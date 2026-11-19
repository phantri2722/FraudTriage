"""Bind/validate/render authored chunk annotations; never infer labels from retrieval.

Run once with --bind for a new unbound review, then without --bind to validate
and render it. No provider calls, production writes, or automatic label inference.
"""

import argparse
import hashlib
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "backend"))

from app.copilot.knowledge import CHUNK_VERSION, chunks  # noqa: E402

DEFAULT_REVIEW = ROOT / "evaluation/annotations/real_test_31_chunk_review_v1.json"
DEFAULT_DATASET = ROOT / "evaluation/datasets/real_test_31.json"
TOPICS = {"amount", "frequency", "geography", "time", "merchant_category", "general_review"}


def digest(value):
    return hashlib.sha256(json.dumps(value, ensure_ascii=False, sort_keys=True).encode()).hexdigest()


def dataset_digest(dataset_bytes):
    """Keep the byte binding stable across Git's LF/CRLF checkout conversion."""
    return hashlib.sha256(dataset_bytes.replace(b"\r\n", b"\n")).hexdigest()


def catalog_snapshot(root):
    items = chunks(root)
    # This metadata identifies the existing reference embedding index. Relevance
    # labels use content hashes as well, so weights/rerankers cannot change labels.
    metadata = {"chunk_version": CHUNK_VERSION, "embedding_model": "gemini-embedding-2",
                "dimensions": 768, "embedding_provider": "vertex", "playbook_version": "demo-v3"}
    index_id = hashlib.sha256(json.dumps({**metadata, "chunks": items}, sort_keys=True).encode()).hexdigest()
    catalog = [{"key": f"C{i:02}", "chunk_id": hashlib.sha256(
        (index_id + json.dumps(item, sort_keys=True)).encode()).hexdigest(),
        "document_id": item["document_id"], "source": item["source"],
        "heading": item["heading"], "content": item["text"],
        "content_sha256": hashlib.sha256(item["text"].encode()).hexdigest()}
        for i, item in enumerate(items, 1)]
    return {"reference_index_id": index_id, "index_metadata": metadata,
            "catalog_sha256": digest(catalog)}, catalog


def judgments_for(case, guardrails):
    """Materialize only the explicitly authored checks, guardrails and exclusions."""
    output = {}
    for check in case["checks"]:
        for key in check["acceptable_chunks"]:
            row = output.setdefault(key, {"grade": 2, "topics": [], "reasons": []})
            if check["topic"] not in row["topics"]:
                row["topics"].append(check["topic"])
            row["reasons"].append(check["why"])
    for key, reason in case.get("conditional_chunks", {}).items():
        output.setdefault(key, {"grade": 1, "topics": [], "reasons": []})["reasons"].append(reason)
    for key in case["reference_chunks"]:
        if key in guardrails and key not in output:
            output[key] = {"grade": 1, "topics": [], "reasons": [guardrails[key]]}
    for key, reason in case["excluded_examples"].items():
        if key in output:
            raise ValueError(f"Contradictory positive/excluded judgment: {case['case_id']} {key}")
        output[key] = {"grade": 0, "topics": [], "reasons": [reason]}
    return output


def bind(review, dataset, dataset_bytes, catalog_identity, catalog):
    if "source_binding" in review:
        raise ValueError("Already bound: do not silently rebind annotations to changed evidence/playbook")
    review["source_binding"] = {"dataset_version": dataset["version"],
        "dataset_sha256": dataset_digest(dataset_bytes), **catalog_identity}
    review["chunk_catalog"] = catalog
    sources = {case["case_id"]: case for case in dataset["cases"]}
    if set(sources) != {case["case_id"] for case in review["cases"]}:
        raise ValueError("Case set differs")
    for case in review["cases"]:
        source = sources[case["case_id"]]
        case["evidence_sha256"] = digest(source["evidence"])
        case["source_row_index"] = source["source_row_index"]


def materialize(review):
    """Resolve authored aliases to real IDs; leave all other chunks unjudged."""
    catalog = {chunk["key"]: chunk for chunk in review["chunk_catalog"]}
    for case in review["cases"]:
        judgments = judgments_for(case, review["shared_guardrails"])
        case["reference_chunk_ids"] = [catalog[key]["chunk_id"] for key in case["reference_chunks"]]
        case["explicit_judgments"] = [{"chunk_key": key, "chunk_id": catalog[key]["chunk_id"], **row}
                                      for key, row in sorted(judgments.items())]
        for row in case["explicit_judgments"]:
            row["support_quotes"] = review["chunk_support_quotes"].get(row["chunk_key"], []) if row["grade"] > 0 else []
        case["unjudged_chunk_keys"] = sorted(set(catalog) - set(judgments))


def validate(review, dataset, dataset_bytes, catalog_identity, catalog):
    binding = review["source_binding"]
    if binding["dataset_sha256"] != dataset_digest(dataset_bytes):
        raise ValueError("Dataset changed; annotations require review")
    if binding["catalog_sha256"] != catalog_identity["catalog_sha256"] or review["chunk_catalog"] != catalog:
        raise ValueError("Playbook/chunks changed; annotations require review")
    if binding["reference_index_id"] != catalog_identity["reference_index_id"]:
        raise ValueError("Reference index identity differs")
    sources = {case["case_id"]: case for case in dataset["cases"]}
    ids = [case["case_id"] for case in review["cases"]]
    if len(ids) != len(set(ids)) or set(ids) != set(sources):
        raise ValueError("Duplicate, missing, or extra reviewed case")
    keys = {chunk["key"] for chunk in catalog}
    catalog_by_key = {chunk["key"]: chunk for chunk in catalog}
    for key, quotes in review["chunk_support_quotes"].items():
        if key not in keys or not quotes:
            raise ValueError("Unknown or empty source quote")
        content = " ".join(catalog_by_key[key]["content"].split())
        if any(" ".join(quote.split()) not in content for quote in quotes):
            raise ValueError(f"Source quote does not occur in chunk: {key}")
    for case in review["cases"]:
        evidence = sources[case["case_id"]]["evidence"]
        if case["evidence_sha256"] != digest(evidence):
            raise ValueError("Case evidence changed")
        required = set(case["required_topics"])
        conditional = {item["topic"] for item in case["conditional_topics"]}
        if not required or not required <= TOPICS or not conditional <= TOPICS or required & conditional:
            raise ValueError("Invalid required/conditional topics")
        judgments = judgments_for(case, review["shared_guardrails"])
        reference = case["reference_chunks"]
        if not 1 <= len(reference) <= 6 or len(set(reference)) != len(reference):
            raise ValueError("Reference selection must contain one to six unique chunks")
        if not set(judgments) <= keys or not set(reference) <= keys:
            raise ValueError("Unknown chunk key")
        if any(key not in review["chunk_support_quotes"] for key, row in judgments.items() if row["grade"] > 0):
            raise ValueError("Positive judgment has no verified supporting excerpt")
        if any(key not in judgments or judgments[key]["grade"] <= 0 for key in reference):
            raise ValueError("Reference selection includes an unjudged/excluded chunk")
        covered = {topic for key in reference for topic in judgments[key]["topics"]}
        if not required <= covered:
            raise ValueError("Reference selection misses a required verification topic")
        if {check["topic"] for check in case["checks"]} != required:
            raise ValueError("Required topics and authored checks differ")
        for check in [*case["checks"], *case["conditional_topics"]]:
            for path in check["evidence_paths"]:
                value = evidence
                for key in path.split("."):
                    if not isinstance(value, dict) or key not in value:
                        raise ValueError(f"Missing evidence path: {path}")
                    value = value[key]
    return {"cases": len(ids), "catalog_chunks": len(catalog),
            "required_topic_counts": dict(Counter(t for c in review["cases"] for t in c["required_topics"])),
            "conditional_topic_cases": sum(bool(c["conditional_topics"]) for c in review["cases"]),
            "reference_selection_sizes": dict(Counter(len(c["reference_chunks"]) for c in review["cases"]))}


def render(review, dataset):
    catalog = {chunk["key"]: chunk for chunk in review["chunk_catalog"]}
    sources = {case["case_id"]: case for case in dataset["cases"]}
    lines = ["# Đáp án chunk theo từng giao dịch — bản rà soát nháp", "",
        "31 ca đã dùng trong phát triển; trợ lý rà soát, chưa được chuyên gia nghiệp vụ duyệt.",
        "Không phải holdout hoặc gold độc lập. Không dùng nhãn fraud hay đầu ra reranker để tạo đáp án.",
        "Người rà soát từng thấy một số đầu ra trong hội thoại; chưa có quy trình chấm mù độc lập.", "",
        "Mỗi ca có một lựa chọn tham khảo tối đa sáu chunk và các phương án thay thế đúng nội dung.",
        "Không ép đủ sáu; không lấy toàn bộ chunk của một nhóm. Chunk chung không thay thế coverage của chủ đề cụ thể.",
        "Chỉ các chunk được liệt kê là đã gán nhãn: 2 = trực tiếp; 1 = bổ trợ/có điều kiện; 0 = loại có lý do.",
        "Các chunk khác là **chưa gán nhãn**, không phải không liên quan. Chưa tính Recall@6 toàn kho.", "",
        "| STT | Case | Nhóm cần kiểm tra | Có điều kiện | Chunk tham khảo |",
        "| --- | --- | --- | --- | --- |"]
    for i, case in enumerate(review["cases"], 1):
        lines.append(f"| {i} | [{case['case_id']}](#case-{i:02}) | "
            f"{', '.join(case['required_topics'])} | "
            f"{', '.join(c['topic'] for c in case['conditional_topics']) or '—'} | "
            f"{', '.join(case['reference_chunks'])} |")
    for i, case in enumerate(review["cases"], 1):
        evidence = sources[case["case_id"]]["evidence"]
        judgments = judgments_for(case, review["shared_guardrails"])
        reference = set(case["reference_chunks"])
        lines += ["", f'<a id="case-{i:02}"></a>', f"## {i}. {case['case_id']}", "",
            "Dữ liệu giao dịch nguồn: `" + json.dumps(evidence["transaction"], ensure_ascii=False) + "`.", "",
            case["assessment"], "", "**Nhu cầu bắt buộc và đoạn đáp ứng:**", ""]
        for check in case["checks"]:
            facts = []
            for path in check["evidence_paths"]:
                value = evidence
                for key in path.split("."):
                    value = value[key]
                facts.append(f"`{path}={json.dumps(value, ensure_ascii=False)}`")
            lines += [f"- **{check['topic']}**: {check['need']} "
                      f"Nguồn chấp nhận: {', '.join(check['acceptable_chunks'])}. {check['why']}",
                      "  Evidence: " + ", ".join(facts) + "."]
        for conditional in case["conditional_topics"]:
            lines += ["", f"**Có điều kiện — {conditional['topic']}:** {conditional['reason']}"]
        lines += ["", "**Lựa chọn tham khảo và lý do từng chunk:**", "",
                  "| Chunk | Mục | Grade | Hỗ trợ | Lý do và đoạn nguồn |", "| --- | --- | ---: | --- | --- |"]
        for key in case["reference_chunks"]:
            row = judgments[key]
            lines.append(f"| [{key}](#chunk-{key.lower()}) | {catalog[key]['heading']} | {row['grade']} | "
                f"{', '.join(row['topics']) or 'bổ trợ/có điều kiện'} | {'; '.join(dict.fromkeys(row['reasons']))} "
                + " ".join(f'Nguồn: “{q}”' for q in review["chunk_support_quotes"][key]) + " |")
        alternatives = [key for key, row in judgments.items() if row["grade"] > 0 and key not in reference]
        if alternatives:
            lines += ["", "**Phương án thay thế/bổ sung đã xem:**", ""]
            for key in alternatives:
                lines.append(f"- [{key}](#chunk-{key.lower()}) — {catalog[key]['heading']}: "
                             + "; ".join(dict.fromkeys(judgments[key]["reasons"])))
        lines += ["", "**Không ưu tiên cho ca này:**", ""]
        lines += [f"- [{key}](#chunk-{key.lower()}) — {catalog[key]['heading']}: {reason}"
                  for key, reason in case["excluded_examples"].items()]
    lines += ["", "## Danh mục 64 chunk đã đọc", "",
              "Alias Cxx chỉ là mã đọc trong bộ nhãn này; dùng content hash/chunk ID khi đối chiếu hệ thống."]
    for key, chunk in catalog.items():
        lines += ["", f'<a id="chunk-{key.lower()}"></a>', f"### {key} — {chunk['heading']}", "",
            f"Nguồn: `{chunk['source']}`. Chunk ID tham chiếu: `{chunk['chunk_id']}`.",
            f"Content SHA-256: `{chunk['content_sha256']}`.", "", "```text", chunk["content"], "```"]
    return "\n".join(lines) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--review", type=Path, default=DEFAULT_REVIEW)
    parser.add_argument("--dataset", type=Path, default=DEFAULT_DATASET)
    parser.add_argument("--bind", action="store_true", help="Bind a new unbound authored review once")
    args = parser.parse_args()
    review = json.loads(args.review.read_text(encoding="utf-8"))
    dataset_bytes = args.dataset.read_bytes()
    dataset = json.loads(dataset_bytes)
    identity, catalog = catalog_snapshot("knowledge/playbook")
    if args.bind:
        bind(review, dataset, dataset_bytes, identity, catalog)
    summary = validate(review, dataset, dataset_bytes, identity, catalog)
    # Regenerate derived fields after validating that evidence/playbook did not
    # change. The authored checks and reasons are the source of the labels.
    materialize(review)
    args.review.write_text(json.dumps(review, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    args.review.with_suffix(".md").write_text(render(review, dataset), encoding="utf-8")
    print(json.dumps({"review_status": review["status"], **summary}, indent=2))


if __name__ == "__main__":
    main()
