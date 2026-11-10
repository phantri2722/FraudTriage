"""Validate and summarize the complete unsplit RAG experiment."""

import argparse
import json
import sys
from pathlib import Path
from statistics import mean

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from scripts.evaluate_rag import (  # noqa: E402
    JUDGE_INPUT_VERSION,
    generation_sample,
    validate_cached_scores,
)

RAGAS_KEYS = ["faithfulness", "response_relevancy", "context_precision_without_reference",
              "context_relevance"]


def metrics(rows):
    return {"cases": len(rows),
            **{f"ragas_{key}": mean(r["ragas"][key]["value"] for r in rows)
               for key in RAGAS_KEYS}}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", type=Path, default=Path("evaluation/datasets/real_test_31.json"))
    parser.add_argument("--report", type=Path,
                        default=Path("reports/rag_current_evaluation.json"))
    parser.add_argument("--output", type=Path,
                        default=Path("reports/rag_current_summary.json"))
    args = parser.parse_args()
    dataset = json.loads(args.dataset.read_text(encoding="utf-8"))
    report = json.loads(args.report.read_text(encoding="utf-8"))
    expected = {r["case_id"] for r in dataset["cases"]}
    rows = report["cases"]
    if len(rows) != len(expected) or {r["case_id"] for r in rows} != expected:
        raise ValueError("Evaluation must contain exactly the frozen sampled cases")
    if any("brief" not in r or "ragas" not in r or "generation_error" in r
           or "judge_error" in r for r in rows):
        raise ValueError("Full generation/judging is not complete")
    if any(set(r["ragas"]) != set(RAGAS_KEYS) for r in rows):
        raise ValueError("Expected exactly the four reference-free Ragas metrics")
    if report["identity"].get("judge_input_version") != JUDGE_INPUT_VERSION:
        raise ValueError("Report does not evaluate captured generation calls")
    for row in rows:
        validate_cached_scores(row, generation_sample(row))
    summary = {"identity": report["identity"], "all": metrics(rows),
               "by_label": {str(label): metrics([r for r in rows if r["offline_is_fraud"] == label])
                            for label in [0, 1]},
               "by_risk": {risk: metrics([r for r in rows if r["evidence"]["risk"] == risk])
                           for risk in sorted({r["evidence"]["risk"] for r in rows})},
               "generation_reused": sum("generation_reused_from" in r or "metrics_reused_from" in r
                                        for r in rows),
               "judge_usage_this_run": report.get("judge_usage_this_run"),
               "result_reformatted_from": report.get("result_reformatted_from"),
               "metric_extension_source": report.get("metric_extension_source"),
               "rejudged_from": report.get("rejudged_from"),
               "limitations": report["limitations"]}
    args.output.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    keys = ["ragas_" + k for k in RAGAS_KEYS]
    lines = ["# RAG evaluation: one case per stratum", "",
             "Frozen ML-test samples; no development/holdout split. "
             "Ragas with captured task/evidence/topic queries and original responses; "
             "documents are separate contexts. No expected chunk IDs or reference answers.", "",
             f"| Metric | All ({len(rows)}) | Fraud ({summary['by_label']['1']['cases']}) | "
             f"Non-fraud ({summary['by_label']['0']['cases']}) |",
             "| --- | ---: | ---: | ---: |"]
    for key in keys:
        values = [summary["all"][key], summary["by_label"]["1"][key],
                  summary["by_label"]["0"][key]]
        lines.append(f"| {key} | " + " | ".join(f"{v:.4f}" for v in values) + " |")
    lines += ["", f"All {len(rows)} cases completed generation and all four Ragas metrics.",
              "Scores are from the recorded evaluation run. Any report-only reformatting "
              "is recorded in result_reformatted_from; it does not rerun model calls.", "",
              "Macro scores on a stratified sample do not estimate fraud prevalence or "
              "population-weighted performance. Ragas measures semantic support/relevancy, "
              "not completeness or independent factual correctness.", ""]
    args.output.with_suffix(".md").write_text("\n".join(lines), encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
