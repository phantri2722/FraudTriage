"""Render the completed experiment's measured results into a reviewable Markdown report."""

import json
from pathlib import Path


def main():
    report = json.loads(Path("reports/ml_metrics.json").read_text(encoding="utf-8"))
    lines = ["# So sánh và lựa chọn mô hình FraudTriage", "",
             "Báo cáo từ lần chạy Docker ngày 2026-10-30; số liệu sinh bởi `ml/train.py`.", "",
             "## Protocol", "", f"- {report['protocol']}",
             "- Cùng đầu vào: amt, category, giờ giao dịch; không có lịch sử tài khoản.",
             "- Chọn model bằng validation Average Precision; test chỉ để báo cáo sau khi chốt lựa chọn.",
             "- Hai ngưỡng routing là quantile validation cho review khoảng 5%, High khoảng 1%.",
             "- PR-AUC bên dưới dùng Average Precision, không phải tích phân hình thang.",
             "- Đây là benchmark subset, chưa phải full-data/hidden-test được học phần thống nhất.", "",
             "| Split | Rows | Fraud | Từ | Đến |", "| --- | ---: | ---: | --- | --- |"]
    for name, split in report["splits"].items():
        lines.append(f"| {name} | {split['rows']} | {split['frauds']} | {split['start']} | {split['end']} |")
    lines += ["", "## Kết quả", "",
              "| Model | Val AP | Test AP | Precision | Recall | F1 | Recall@Top1% | FP@Top1% | Review % |",
              "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |"]
    for name, model in report["models"].items():
        test = model["test"]
        lines.append(f"| {name} | {model['validation']['pr_auc_average_precision']:.4f} | "
            f"{test['pr_auc_average_precision']:.4f} | {test['precision']:.4f} | {test['recall']:.4f} | "
            f"{test['f1']:.4f} | {test['recall_at_top1pct']:.4f} | {test['false_positives_at_top1pct']} | "
            f"{100 * test['routing']['review_rate']:.2f} |")
    rule = report["rule_amount_baseline"]["test"]
    lines.append(f"| amount rule | — | {rule['pr_auc_average_precision']:.4f} | {rule['precision']:.4f} | "
        f"{rule['recall']:.4f} | {rule['f1']:.4f} | {rule['recall_at_top1pct']:.4f} | "
        f"{rule['false_positives_at_top1pct']} | {100 * rule['routing']['review_rate']:.2f} |")
    selected = report["selected_model"]
    lines += ["", f"Model triển khai: **{selected}**.", "", report["deployment_policy"], "",
              "Confusion matrix test của model đã chọn, theo thứ tự `[[TN, FP], [FN, TP]]`:", "",
              "```json", json.dumps(report["models"][selected]["test"]["confusion_matrix"]), "```", "",
              "## Diễn giải và giới hạn", "",
              "Kết quả tốt nhất ở đây chỉ áp dụng cho các ứng viên và split đã đo. Không khẳng định một "
              "thuật toán luôn tốt nhất cho mọi dữ liệu fraud. Không sửa lựa chọn theo bảng test sau khi chạy.", "",
              "Class weighting được so sánh như một ứng viên riêng; SMOTE trước khi chia thời gian hoặc "
              "ghép nhãn vào feature sẽ làm sai protocol nên không dùng. Không có khách hàng/token để "
              "xây lịch sử an toàn trong hợp đồng inference hiện tại. Các feature địa lý chưa được đưa vào "
              "lần so sánh này. Chưa có calibration nên không diễn giải score như xác suất xác nhận fraud.", "",
              "Review rate là workload theo ngưỡng validation, có thể thay đổi trên test. Quyết định analyst "
              "không tự động trở thành ground truth. Cần thêm full-data evaluation, nhiều cửa sổ thời gian "
              "và đánh giá theo review capacity trước khi thay protocol nghiệm thu.", "",
              "Artifact kèm checksum SHA-256; worker xác minh trước deserialization và chỉ nhận việc sau "
              "khi nạp model/threshold hợp lệ. CatBoost inference dùng một thread. Việc thay artifact cần "
              "restart scoring worker; dữ liệu đã chấm giữ model/routing version cũ.", "",
              "## Nguồn kỹ thuật", "",
              "- [CatBoost: categorical features](https://catboost.ai/docs/en/features/categorical-features)",
              "- [CatBoost: training parameters and class weights](https://catboost.ai/docs/en/references/training-parameters/common)",
              "- [scikit-learn: average precision](https://scikit-learn.org/stable/modules/generated/sklearn.metrics.average_precision_score.html)", ""]
    Path("docs/ml-evaluation.md").write_text("\n".join(lines), encoding="utf-8")
    print(f"Wrote docs/ml-evaluation.md; selected={selected}")


if __name__ == "__main__":
    main()
