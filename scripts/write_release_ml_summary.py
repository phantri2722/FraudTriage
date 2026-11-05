"""Render Cloud Run evaluation reports in the GitHub Actions run summary."""

import argparse
import html
import json
import math
import os
from pathlib import Path


def cell(value):
    return html.escape(str(value)).replace("|", "&#124;").replace("\n", " ")


def number(value, digits=4, percent=False):
    if not isinstance(value, (int, float)) or isinstance(value, bool) or not math.isfinite(value):
        return "—"
    return f"{value * 100:.{digits}f}%" if percent else f"{value:.{digits}f}"


def render(candidate=None, baseline=None, gate=None, release_id=""):
    candidate, baseline, gate = candidate or {}, baseline or {}, gate or {}
    state = "PASS ✅" if gate.get("passed") is True else "FAIL ❌" \
        if gate.get("passed") is False else "Chưa có kết quả"
    lines = ["## So sánh model ML", "", f"**Promotion gate: {state}**", ""]
    if release_id:
        lines += [f"Release: `{cell(release_id)}`", ""]
    lines += ["| | Model cũ (champion) | Model mới (candidate) |",
              "| --- | --- | --- |",
              f"| Version | {cell(baseline.get('model_version', '—'))} | "
              f"{cell(candidate.get('model_version', '—'))} |", ""]
    same_data = bool(candidate.get("evaluation_dataset_sha256")) and (
        candidate.get("evaluation_dataset_sha256") == baseline.get("evaluation_dataset_sha256")
        and candidate.get("rows") == baseline.get("rows")
    )
    if not candidate:
        lines += ["Chưa có báo cáo model mới; xem log Cloud Run để xác định lỗi train/evaluate.", ""]
    elif not baseline:
        lines += ["Chưa có báo cáo champion; không tính chênh lệch model cũ/mới.", ""]
    elif not same_data:
        lines += ["⚠️ Hai báo cáo không xác nhận cùng tập test/số dòng; không tính chênh lệch.", ""]
    lines += ["| Chỉ số | Model cũ | Model mới | Chênh lệch mới − cũ |",
              "| --- | ---: | ---: | ---: |"]
    old, new = baseline.get("metrics", {}), candidate.get("metrics", {})
    # Legacy reports contain AP only; never display it as trapezoidal PR-AUC.
    old = dict(old, average_precision=old.get("average_precision", old.get("pr_auc_average_precision")))
    new = dict(new, average_precision=new.get("average_precision", new.get("pr_auc_average_precision")))
    measures = [
        ("PR-AUC (trapezoidal)", "pr_auc", 4, False),
        ("Average Precision (AP)", "average_precision", 4, False),
        ("Recall@Top1%", "recall_at_top1pct", 2, True),
        ("Precision tại ngưỡng review", "precision", 2, True),
        ("Recall tại ngưỡng review", "recall", 2, True),
        ("F1 tại ngưỡng review", "f1", 4, False),
        ("Tỷ lệ review", "routing.review_rate", 2, True),
        ("Fraud bỏ sót", "routing.frauds_missed", 0, False),
        ("Cảnh báo sai / 1.000 giao dịch", "routing.false_positives_per_1000", 2, False),
    ]
    for label, path, digits, percent in measures:
        left, right = old, new
        for key in path.split("."):
            left = left.get(key) if isinstance(left, dict) else None
            right = right.get(key) if isinstance(right, dict) else None
        delta = "—"
        if same_data and number(left) != "—" and number(right) != "—":
            delta = f"{(right - left) * (100 if percent else 1):+.{digits}f}"
            if percent:
                delta += " điểm %"
        lines.append(f"| {label} | {number(left, digits, percent)} | "
                     f"{number(right, digits, percent)} | {delta} |")
    lines += ["", "PR-AUC: trapezoidal integration of the Precision-Recall curve. "
              "AP: non-interpolated Average Precision; promotion checks use PR-AUC (minimum 0.70; no regression against the champion). "
              "Missing historical PR-AUC is shown as —, never inferred from AP."]
    if candidate:
        lines += ["", f"Test: **{cell(candidate.get('rows', '—'))} giao dịch**; "
                  f"fraud: **{cell(new.get('fraud_count', '—'))}**.", "",
                  f"SHA-256 test CSV: `{cell(candidate.get('evaluation_dataset_sha256', '—'))}`."]
    if gate.get("checks"):
        lines += ["", "### Điều kiện gate", "", "| Điều kiện | Kết quả |", "| --- | --- |"]
        for name, passed in gate["checks"].items():
            result = "PASS ✅" if passed is True else "FAIL ❌"
            lines.append(f"| {cell(name)} | {result} |")
    lines += ["", "Số đo lấy từ artifact của Cloud Run, không phải kết quả GPU local. "
              "Gate PASS chỉ cho phép bước deploy tiếp tục; không xác nhận deploy đã hoàn tất.", ""]
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--directory", type=Path, required=True)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--release-id", default=os.environ.get("GITHUB_SHA", ""))
    args = parser.parse_args()

    def read(name):
        path = args.directory / name
        return json.loads(path.read_text(encoding="utf-8")) if path.exists() else None

    summary = render(read("candidate_evaluation.json"), read("baseline_evaluation.json"),
                     read("gate.json"), args.release_id)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(summary, encoding="utf-8")
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        with Path(os.environ["GITHUB_STEP_SUMMARY"]).open("a", encoding="utf-8") as output:
            output.write(summary)
    print(summary)


if __name__ == "__main__":
    main()
