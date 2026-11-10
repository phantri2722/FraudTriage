"""Score frozen retrieval reports against case-authored partial chunk judgments."""

import argparse
import hashlib
import json
from copy import deepcopy
from pathlib import Path
from statistics import mean


def digest(value):
    return hashlib.sha256(json.dumps(value, ensure_ascii=False, sort_keys=True).encode()).hexdigest()


def add_judgments(review, extra):
    """Merge explicit post-hoc judgments without overwriting the original review."""
    result = deepcopy(review)
    catalog = {c["key"]: c for c in result["chunk_catalog"]}
    cases = {c["case_id"]: c for c in result["cases"]}
    seen = set()
    for case in extra["cases"]:
        target = cases[case["case_id"]]
        if target["evidence_sha256"] != case["evidence_sha256"]:
            raise ValueError("Additional review evidence differs")
        known = {j["chunk_key"] for j in target["explicit_judgments"]}
        for row in case["judgments"]:
            key = row["chunk_key"]
            pair = (case["case_id"], key)
            if pair in seen or key in known:
                raise ValueError("Additional review overwrites or duplicates a judgment")
            seen.add(pair)
            chunk = catalog[key]
            quotes = row["support_quotes"]
            if row["grade"] not in (0, 1, 2) or not row["reason"]:
                raise ValueError("Invalid additional grade or reason")
            if row["grade"] > 0 and (not quotes or any(
                    " ".join(q.split()) not in " ".join(chunk["content"].split()) for q in quotes)):
                raise ValueError("Positive additional judgment needs a real excerpt")
            target["explicit_judgments"].append({**row, "chunk_id": chunk["chunk_id"]})
            # Grade-2 additions explicitly name the existing need they support.
            for topic in row.get("topics", []):
                checks = [check for check in target["checks"] if check["topic"] == topic]
                if row["grade"] != 2 or not checks:
                    raise ValueError("Direct additional judgment has no authored need")
                for check in checks:
                    if key not in check["acceptable_chunks"]:
                        check["acceptable_chunks"].append(key)
    return result


def score(review, report):
    if report["identity"]["index_id"] != review["source_binding"]["reference_index_id"]:
        raise ValueError("Index differs from annotations")
    actual = {c["case_id"]: c for c in report["cases"]}
    if len(actual) != len(report["cases"]) or set(actual) != {c["case_id"] for c in review["cases"]}:
        raise ValueError("Duplicate or different case set")
    catalog = {c["key"]: c["chunk_id"] for c in review["chunk_catalog"]}
    rows = []
    for case in review["cases"]:
        found = actual[case["case_id"]]
        if digest(found["evidence"]) != case["evidence_sha256"]:
            raise ValueError("Case evidence differs")
        ids = found["retrieval_plan"]["selected_chunk_ids"]
        if (len(ids) != 6 or len(set(ids)) != 6 or not set(ids) <= set(catalog.values())
                or ids != [d["chunk_id"] for d in found["retrieved_documents"]]):
            raise ValueError("Expected six unique known chunks, consistent with documents")
        grades = {j["chunk_id"]: j["grade"] for j in case["explicit_judgments"]}
        positives = {key for key, grade in grades.items() if grade >= 1}
        direct = {key for key, grade in grades.items() if grade == 2}
        selected = set(ids)
        pool = set(found["retrieval_plan"]["reranker"]["candidate_chunk_ids"])
        if not selected <= pool:
            raise ValueError("Selection is outside the candidate pool")
        tp = len(selected & positives)
        unknown = len(selected - set(grades))
        needs = [{"topic": check["topic"], "need": check["need"],
                  "covered": bool(selected & {catalog[k] for k in check["acceptable_chunks"]})}
                 for check in case["checks"]]
        rows.append({"case_id": case["case_id"], "known_positive_hits": tp,
                     "direct_hits": len(selected & direct), "unjudged_hits": unknown,
                     "negative_hits": sum(grades.get(key) == 0 for key in selected),
                     "positive_count": len(positives), "positive_in_pool": len(positives & pool),
                     "precision_lower": tp / 6, "precision_upper": (tp + unknown) / 6,
                     "direct_precision_lower": len(selected & direct) / 6,
                     "recall_on_annotated_positives": tp / len(positives),
                     "recall_ceiling_at_6": min(6, len(positives)) / len(positives),
                     "need_coverage": mean(n["covered"] for n in needs),
                     "all_needs_covered": all(n["covered"] for n in needs), "needs": needs,
                     "selected_chunks": [{"key": next(k for k, v in catalog.items() if v == id),
                                          "grade": grades.get(id)} for id in ids]})
    metrics = {name: mean(row[name] for row in rows) for name in (
        "precision_lower", "precision_upper", "direct_precision_lower",
        "recall_on_annotated_positives", "recall_ceiling_at_6", "need_coverage", "all_needs_covered")}
    counts = {name: sum(row[name] for row in rows) for name in (
        "known_positive_hits", "direct_hits", "negative_hits", "unjudged_hits",
        "positive_count", "positive_in_pool")}
    counts["covered_needs"] = sum(n["covered"] for row in rows for n in row["needs"])
    counts["total_needs"] = sum(len(row["needs"]) for row in rows)
    counts["cases_all_needs_covered"] = sum(row["all_needs_covered"] for row in rows)
    return {"macro_metrics": metrics, "counts": counts, "cases": rows}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("reports", type=Path, nargs="+")
    parser.add_argument("--review", type=Path,
                        default=Path("evaluation/annotations/real_test_31_chunk_review_v1.json"))
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--additional-review", type=Path, action="append", default=[])
    args = parser.parse_args()
    review = json.loads(args.review.read_text(encoding="utf-8"))
    for path in args.additional_review:
        extra = json.loads(path.read_text(encoding="utf-8"))
        if extra["base_review_sha256"] != hashlib.sha256(args.review.read_bytes()).hexdigest():
            raise ValueError("Additional review refers to another base review")
        review = add_judgments(review, extra)
    output = {"annotation_status": review["status"],
              "annotation_source": str(args.review),
              "annotation_sha256": hashlib.sha256(args.review.read_bytes()).hexdigest(),
              "definitions": {
                  "precision": "Grade >=1 / 6; interval if returned chunks remain unjudged.",
                  "direct_precision": "Grade 2 / 6; lower bound if returned chunks are unjudged.",
                  "recall": "Recall against explicitly annotated positives, not the full corpus.",
                  "need_coverage": "Fraction of authored checks with >=1 acceptable chunk selected.",
                  "aggregation": "Macro average by case; needs and alternatives fixed by annotations."},
              "limitations": ["Assistant draft, pending domain-expert review; development cases.",
                              "Coverage verifies source availability, not generated checklist correctness.",
                              "Unjudged corpus chunks are not negatives; no full-corpus recall claim."],
              "reports": {}}
    if args.additional_review:
        output["additional_review_sources"] = {
            str(path): hashlib.sha256(path.read_bytes()).hexdigest() for path in args.additional_review}
        output["limitations"].append("Additional judgments are post-hoc pooled review, not blinded gold.")
    for path in args.reports:
        report = json.loads(path.read_text(encoding="utf-8"))
        output["reports"][str(path)] = {"sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
                                       "identity": report["identity"], **score(review, report)}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(output, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    lines = ["# Chunk relevance and verification-need coverage", "",
             f"Annotation: `{args.review}`; `{review['status']}`.", "",
             "Macro means by case. Recall is on labeled positives, not the full corpus.", "",
             "| Report | Precision lower | Precision upper | Direct precision lower | Recall on labels | Need coverage | All needs covered |",
             "| --- | ---: | ---: | ---: | ---: | ---: | ---: |"]
    for path, result in output["reports"].items():
        m = result["macro_metrics"]
        lines.append(f"| {Path(path).name} | " + " | ".join(f"{m[k]:.4f}" for k in (
            "precision_lower", "precision_upper", "direct_precision_lower",
            "recall_on_annotated_positives", "need_coverage", "all_needs_covered")) + " |")
        print(path, json.dumps({"metrics": m, "counts": result["counts"]}))
    for path, result in output["reports"].items():
        lines += ["", f"## {Path(path).name}", "", "| Case | Positive | Direct | Negative | Unknown | Needs covered |",
                  "| --- | ---: | ---: | ---: | ---: | ---: |"]
        for row in result["cases"]:
            lines.append(f"| {row['case_id']} | {row['known_positive_hits']}/6 | "
                         f"{row['direct_hits']}/6 | {row['negative_hits']}/6 | "
                         f"{row['unjudged_hits']}/6 | {sum(n['covered'] for n in row['needs'])}/{len(row['needs'])} |")
    lines += ["", *output["limitations"], ""]
    args.output.with_suffix(".md").write_text("\n".join(lines), encoding="utf-8")


if __name__ == "__main__":
    main()
