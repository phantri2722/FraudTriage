# So sánh và lựa chọn mô hình FraudTriage

Báo cáo từ lần chạy Docker ngày 2026-10-30; số liệu sinh bởi `ml/train.py`.

## Protocol

- First N source rows; chronological 80/20 train/validation; later test file
- Cùng đầu vào: amt, category, giờ giao dịch; không có lịch sử tài khoản.
- Chọn model bằng validation Average Precision; test chỉ để báo cáo sau khi chốt lựa chọn.
- Hai ngưỡng routing là quantile validation cho review khoảng 5%, High khoảng 1%.
- PR-AUC bên dưới dùng Average Precision, không phải tích phân hình thang.
- Đây là benchmark subset, chưa phải full-data/hidden-test được học phần thống nhất.

| Split | Rows | Fraud | Từ | Đến |
| --- | ---: | ---: | --- | --- |
| train | 120000 | 1137 | 2019-01-01 00:00:18 | 2019-03-08 23:30:46 |
| validation | 30000 | 240 | 2019-03-08 23:31:07 | 2019-03-22 04:13:58 |
| test | 30000 | 130 | 2020-06-21 12:14:25 | 2020-06-30 23:43:25 |

## Kết quả

| Model | Val AP | Test AP | Precision | Recall | F1 | Recall@Top1% | FP@Top1% | Review % |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| logistic_regression | 0.1990 | 0.1242 | 0.0682 | 0.7538 | 0.1251 | 0.4231 | 245 | 4.79 |
| hist_gradient_boosting | 0.8476 | 0.7591 | 0.0883 | 0.9692 | 0.1618 | 0.8308 | 192 | 4.76 |
| hist_gradient_boosting_tuned | 0.8508 | 0.7622 | 0.0918 | 0.9769 | 0.1679 | 0.8154 | 194 | 4.61 |
| catboost | 0.8419 | 0.7503 | 0.0857 | 0.9615 | 0.1574 | 0.8308 | 192 | 4.86 |
| catboost_balanced | 0.8278 | 0.7309 | 0.0879 | 0.9692 | 0.1612 | 0.8308 | 192 | 4.78 |
| amount rule | — | 0.1513 | 0.0740 | 0.7769 | 0.1351 | 0.5000 | 235 | 4.55 |

Model triển khai: **hist_gradient_boosting_tuned**.

Maximum validation Average Precision; ties use validation Recall@Top1%, then original baseline. Same three features and chronological split for all candidates. Test is reporting only.

Confusion matrix test của model đã chọn, theo thứ tự `[[TN, FP], [FN, TP]]`:

```json
[[28614, 1256], [3, 127]]
```

## Diễn giải và giới hạn

Kết quả tốt nhất ở đây chỉ áp dụng cho các ứng viên và split đã đo. Không khẳng định một thuật toán luôn tốt nhất cho mọi dữ liệu fraud. Không sửa lựa chọn theo bảng test sau khi chạy.

Class weighting được so sánh như một ứng viên riêng; SMOTE trước khi chia thời gian hoặc ghép nhãn vào feature sẽ làm sai protocol nên không dùng. Không có khách hàng/token để xây lịch sử an toàn trong hợp đồng inference hiện tại. Các feature địa lý chưa được đưa vào lần so sánh này. Chưa có calibration nên không diễn giải score như xác suất xác nhận fraud.

Review rate là workload theo ngưỡng validation, có thể thay đổi trên test. Quyết định analyst không tự động trở thành ground truth. Cần thêm full-data evaluation, nhiều cửa sổ thời gian và đánh giá theo review capacity trước khi thay protocol nghiệm thu.

Artifact kèm checksum SHA-256; worker xác minh trước deserialization và chỉ nhận việc sau khi nạp model/threshold hợp lệ. CatBoost inference dùng một thread. Việc thay artifact cần restart scoring worker; dữ liệu đã chấm giữ model/routing version cũ.

## Nguồn kỹ thuật

- [CatBoost: categorical features](https://catboost.ai/docs/en/features/categorical-features)
- [CatBoost: training parameters and class weights](https://catboost.ai/docs/en/references/training-parameters/common)
- [scikit-learn: average precision](https://scikit-learn.org/stable/modules/generated/sklearn.metrics.average_precision_score.html)
