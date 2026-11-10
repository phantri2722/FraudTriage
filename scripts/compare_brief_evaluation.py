"""Compare generation prompts with identical cases, retrieval and Ragas inputs."""

import argparse
import hashlib
import json
import sys
from pathlib import Path
from statistics import mean

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from scripts.evaluate_rag import METRICS  # noqa: E402


def compare(before_path, after_path):
    before = json.loads(before_path.read_text(encoding="utf-8"))
    after = json.loads(after_path.read_text(encoding="utf-8"))
    for key, value in before["identity"].items():
        if key not in {"prompt_version", "frozen_context_source"} and after["identity"].get(key) != value:
            raise ValueError(f"Comparison identity differs at {key}")
    source = after["identity"].get("frozen_context_source")
    direct_source = source and source.get("sha256") == hashlib.sha256(
        before_path.read_bytes()).hexdigest()
    shared_source = source and source == before["identity"].get("frozen_context_source")
    if not (direct_source or shared_source):
        raise ValueError("Frozen context source hash differs")
    old = {row["case_id"]: row for row in before["cases"]}
    new = {row["case_id"]: row for row in after["cases"]}
    if set(old) != set(new):
        raise ValueError("Case set differs")
    cases = []
    for case_id, first in old.items():
        second = new[case_id]
        if (first["evidence"] != second["evidence"]
                or first["brief"]["citations"] != second["brief"]["citations"]
                or first["brief"]["retrieval_plan"] != second["brief"]["retrieval_plan"]):
            raise ValueError(f"Evidence or retrieval changed for {case_id}")
        if any("judge_error" in row or "generation_error" in row for row in [first, second]):
            raise ValueError("Incomplete evaluation")
        scores = {}
        for metric in METRICS:
            a, b = first["ragas"][metric]["value"], second["ragas"][metric]["value"]
            scores[metric] = {"before": a, "after": b, "delta": b - a}
        cases.append({"case_id": case_id, "metrics": scores})
    metrics = {metric: {key: mean(case["metrics"][metric][key] for case in cases)
                        for key in ["before", "after", "delta"]} for metric in METRICS}
    return {"before": str(before_path), "after": str(after_path), "cases_count": len(cases),
            "metrics": metrics, "cases": cases,
            "generation_retries": sum(row["brief"]["generation_attempts"] - 1 for row in new.values()),
            "limitations": [
                "Descriptive comparison on the same 31 previously examined cases; no held-out claim.",
                "Single judge run per brief; score differences include judge variability.",
                "Retrieval is frozen. New generation latency excludes retrieval and is not "
                "comparable to the original end-to-end latency.",
                "Context Recall is not scored because validated references are unavailable."]}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--before", type=Path, required=True)
    parser.add_argument("--after", type=Path, required=True)
    parser.add_argument("--output", type=Path, default=Path("reports/rag_brief_comparison.json"))
    args = parser.parse_args()
    result = compare(args.before, args.after)
    args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    lines = ["# Controlled brief comparison", "",
             "Same 31 cases, six retrieved chunks, models and Ragas scoring procedure.", "",
             "| Metric | Before | After | Delta |", "| --- | ---: | ---: | ---: |"]
    for name, scores in result["metrics"].items():
        lines.append(f"| {name} | {scores['before']:.4f} | {scores['after']:.4f} | "
                     f"{scores['delta']:+.4f} |")
    lines += ["", *["- " + value for value in result["limitations"]], ""]
    args.output.with_suffix(".md").write_text("\n".join(lines), encoding="utf-8")
    print(json.dumps({k: v for k, v in result.items() if k != "cases"}, indent=2))


if __name__ == "__main__":
    main()
