"""Update only the marked current-model section, preserving historical results and gates."""

import argparse
import json
from pathlib import Path

START = "<!-- current-ml-model:start -->"
END = "<!-- current-ml-model:end -->"


def render_current(report):
    lines = [START, "## Current single-model evaluation", "",
             f"Model: `{report['model']}`; features: `{report['feature_version']}`.", "",
             report["protocol"], "",
             f"History policy: `{report['history_policy']}`. Each split starts with empty account "
             "history and replays shared online features before updating history. Context fallback "
             "uses shared defaults; no global statistics. Transaction IDs order ties and are not features.",
             "", "Validation controls early stopping (50 rounds) and the q95/q99 routing thresholds. "
             "The amount rule uses train amount quantiles and trains no additional model. "
             "Existing production floors and champion comparisons still apply.", "",
             f"Thresholds (medium, high): `{report['thresholds']}`.", "",
             "| Split | Rows | Fraud | Start | End |", "| --- | ---: | ---: | --- | --- |"]
    for name, split in report["splits"].items():
        lines.append(f"| {name} | {split['rows']} | {split['frauds']} | "
                     f"{split['start']} | {split['end']} |")
    lines += ["", "| Evaluation | PR-AUC (trapezoidal) | AP | Precision | Recall | F1 | Recall@Top1% | FP@Top1% | Review % |",
              "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |"]
    results = [("CatBoost validation", report["validation"])]
    if "test" in report:
        results.append(("CatBoost test", report["test"]))
    if "rule_amount_baseline" in report:
        results.append(("Amount rule test", report["rule_amount_baseline"]["test"]))
    for name, result in results:
        pr_auc = f"{result['pr_auc']:.4f}" if "pr_auc" in result else "—"
        ap = result.get("average_precision", result.get("pr_auc_average_precision"))
        lines.append(f"| {name} | {pr_auc} | {ap:.4f} | "
                     f"{result['precision']:.4f} | {result['recall']:.4f} | {result['f1']:.4f} | "
                     f"{result['recall_at_top1pct']:.4f} | {result['false_positives_at_top1pct']} | "
                     f"{100 * result['routing']['review_rate']:.2f} |")
    lines += ["", "PR-AUC uses trapezoidal integration of the Precision-Recall curve. "
              "AP is non-interpolated Average Precision, reported separately. "
              "A dash means the historical report did not measure PR-AUC. "
              "Promotion requires PR-AUC >= 0.70 and no PR-AUC regression against the champion; AP is reporting only."]
    if "test" in report:
        lines += ["", "Test confusion matrix `[[TN, FP], [FN, TP]]`:", "", "```json",
                  json.dumps(report["test"]["confusion_matrix"]), "```"]
    else:
        lines += ["", "Test measurement pending; training used `--skip-test-report`. "
                  "Full-CSV candidate/champion evaluation and the promotion gate remain required."]
    lines += ["", f"Fit time: {report['fit_seconds']:.1f} seconds. "
              f"Data hash: `{report['data_hash']}`."]
    for key in ["source_code_sha256", "feature_code_sha256", "train_csv_sha256", "test_csv_sha256"]:
        if key in report:
            lines += ["", f"`{key}`: `{report[key]}`."]
    lines += ["", "Model parameters:", "", "```json",
              json.dumps(report["parameters"], indent=2, sort_keys=True), "```", "",
              "Scores are uncalibrated. These measurements describe the recorded splits; "
              "repeated use of the test set for release decisions does not provide an independent "
              "estimate for real-world deployment.", END]
    return "\n".join(lines)


def update_document(document, section):
    if START not in document and END not in document:
        return document.rstrip() + "\n\n" + section + "\n"
    if document.count(START) != 1 or document.count(END) != 1:
        raise ValueError("Current-model markers must occur exactly once as a pair")
    start, end = document.index(START), document.index(END)
    if end < start:
        raise ValueError("Current-model section markers are reversed")
    return document[:start] + section + document[end + len(END):]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--report", type=Path, default=Path("reports/ml_metrics.json"))
    parser.add_argument("--output", type=Path, default=Path("docs/ml-evaluation.md"))
    args = parser.parse_args()
    report = json.loads(args.report.read_text(encoding="utf-8"))
    document = args.output.read_text(encoding="utf-8") if args.output.exists() else "# ML evaluation\n"
    updated = update_document(document, render_current(report))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(updated, encoding="utf-8")
    print(f"Updated current model section in {args.output}; model={report['model']}")


if __name__ == "__main__":
    main()
