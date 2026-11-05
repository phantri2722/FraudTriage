# So sánh và lựa chọn mô hình FraudTriage

## Cổng triển khai production (kiểm tra ngày 2026-11-05)

Cloud Run Job đánh giá **toàn bộ** `fraudTest.csv` trên cùng tập có nhãn cho
candidate và champion, sau đó kiểm tra `gate.json`. Champion tại commit
`f6103c2390645790a6954929a265c05e4c6150d6` có 555.719 giao dịch,
2.145 giao dịch gian lận (0,386%), AP 0,7804, Recall@Top1% 0,8853.
Ngưỡng routing cố định từ validation đưa 25.218 giao dịch (4,54%) vào review:
Recall vận hành 0,9809, Precision vận hành 0,0834, 41 ca gian lận bị bỏ sót
và 23.114 cảnh báo sai (41,59 trên 1.000 giao dịch). Precision cao hơn tỷ lệ
gian lận nền khoảng 21,6 lần, nhưng số cảnh báo sai vẫn là tải đáng kể cho
analyst.

| Kiểm tra khi triển khai | Ngưỡng | Lý do |
| --- | ---: | --- |
| AP tối thiểu | 0,70 | Thấp hơn champion hiện tại khoảng 10% để làm sàn cho lần triển khai đầu. |
| Recall@Top1% tối thiểu | 0,85 | Bảo đảm nhóm ưu tiên cao còn bắt được phần lớn gian lận. |
| Recall tại ngưỡng review tối thiểu | 0,95 | Bảo vệ luồng quyết định thật, không chỉ thứ hạng score. |
| Tỷ lệ review tối đa | 5% | Công suất review đã được nhóm chốt. |
| AP so với champion | Không giảm | Cùng tập đánh giá nên so sánh trực tiếp. |
| Recall@Top1% so với champion | Giảm tối đa 2 điểm phần trăm | Với 2.145 ca fraud, tương đương khoảng 43 ca. |
| Recall tại ngưỡng review so với champion | Giảm tối đa 1 điểm phần trăm | Khoảng 21 ca fraud trên tập hiện tại. |
| Cảnh báo sai trên 1.000 giao dịch | Tăng tối đa 10% | Giới hạn tải review sai, kể cả khi vẫn dưới 5% tổng giao dịch. |

AP đo khả năng xếp hạng trên toàn bộ các ngưỡng. Recall@Top1% đo hiệu quả ở
hàng đợi ưu tiên cao. Recall và Precision tại ngưỡng review đo kết quả thực tế
theo routing. Số cảnh báo sai trên 1.000 giao dịch giúp diễn giải workload.
Gate kiểm tra số dòng, số fraud, các số đếm routing và tỷ lệ phải khớp; dữ liệu
candidate và champion phải có cùng SHA-256. `gate.json` ghi rõ từng điều kiện
và metric của hai phía. Những ngưỡng này là chính sách nghiệm thu cho dataset
demo, được neo vào champion đã chạy; không suy ra hiệu quả trên giao dịch thật
khi tỷ lệ gian lận, chi phí điều tra hoặc nhãn thay đổi.

Tập test đã được dùng lặp lại để quyết định release nên không còn là ước lượng
nghiệm thu độc lập. Trước khi khẳng định khả năng triển khai ngoài demo cần
thêm tập thời gian mới chưa dùng để chọn model/ngưỡng, đo nhiều cửa sổ,
theo dõi độ trễ scoring và tỷ lệ lỗi, cùng tỷ lệ review và chất lượng nhãn
trong vận hành. Score chưa được hiệu chuẩn nên không diễn giải là xác suất
gian lận.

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
