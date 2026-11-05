# So sánh và lựa chọn mô hình FraudTriage

Pipeline hiện tại chỉ train một CatBoost với 59 feature causal. Kết quả mới nằm ở
phần **Current single-model evaluation** bên dưới; bảng nhiều model trên 30.000
dòng là benchmark lịch sử, không phải cấu hình train hiện tại.

## Định nghĩa PR-AUC và AP theo yêu cầu đề bài

Mục 4.2 của [Chủ đề 5](CHỦ%20ĐỀ%205.docx.md) yêu cầu báo cáo **PR-AUC,
Precision, Recall, F1 và confusion matrix trên cùng test set; so sánh với baseline**.
Đề không chỉ định công thức tích phân và không quy định PR-AUC là Average Precision.

Trong báo cáo hiện tại, **PR-AUC** là diện tích hình thang dưới đường cong
Precision–Recall: `precision_recall_curve(y_true, scores)` rồi `auc(recall, precision)`.
**Average Precision (AP)** được tính riêng bằng `average_precision_score`, tương ứng
tổng precision có trọng số là mức tăng recall, không nội suy tuyến tính.
Hai chỉ số có thể khác nhau; không dùng AP thay cho PR-AUC.

Các JSON mới dùng hai trường `pr_auc` và `average_precision`. Trường cũ
`pr_auc_average_precision` chỉ chứa AP; khi đọc báo cáo cũ, không suy ra PR-AUC
từ trường này. Gate yêu cầu PR-AUC ≥ 0,70 và không giảm so với champion; AP chỉ
được báo cáo, không chặn deploy. Đây là chính sách riêng của dự án, không phải
ngưỡng do đề bài quy định. Báo cáo chỉ có AP phải được đánh giá lại từ artifact
đã lưu; Cloud Run Job chạy lại evaluation cho cả candidate và champion.
Model và ngưỡng routing được giữ nguyên khi tính lại metric từ score.

## Cổng triển khai production (kiểm tra ngày 2026-11-05)

Cloud Run Job đánh giá **toàn bộ** `fraudTest.csv` trên cùng tập có nhãn cho
candidate và champion, sau đó kiểm tra `gate.json`. Champion tại commit
`f6103c2390645790a6954929a265c05e4c6150d6` được đánh giá trên 555.719 giao dịch,
2.145 giao dịch gian lận (0,386%), AP 0,7804, Recall@Top1% 0,8853.
Ngưỡng routing cố định từ validation đưa 25.218 giao dịch (4,54%) vào review:
Recall vận hành 0,9809, Precision vận hành 0,0834, 41 ca gian lận bị bỏ sót
và 23.114 cảnh báo sai (41,59 trên 1.000 giao dịch). Precision cao hơn tỷ lệ
gian lận nền khoảng 21,6 lần, nhưng số cảnh báo sai vẫn là tải đáng kể cho
analyst.

| Kiểm tra khi triển khai | Ngưỡng | Lý do |
| --- | ---: | --- |
| PR-AUC tối thiểu | 0,70 | Sàn của dự án, neo vào PR-AUC 0,7825 của model v1 đã đánh giá lại; không phải ngưỡng do đề bài quy định. |
| Recall@Top1% tối thiểu | 0,85 | Bảo đảm nhóm ưu tiên cao còn bắt được phần lớn gian lận. |
| Recall tại ngưỡng review tối thiểu | 0,95 | Bảo vệ luồng quyết định thật, không chỉ thứ hạng score. |
| Tỷ lệ review tối đa | 5% | Công suất review đã được nhóm chốt. |
| PR-AUC so với champion | Không giảm | So sánh diện tích hình thang trên cùng tập đánh giá; dung sai số học 1e-12. |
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

## Protocol của benchmark lịch sử

- First N source rows; chronological 80/20 train/validation; later test file
- Cùng đầu vào: amt, category, giờ giao dịch; không có lịch sử tài khoản.
- Chọn model bằng validation Average Precision; test chỉ để báo cáo sau khi chốt lựa chọn.
- Hai ngưỡng routing là quantile validation cho review khoảng 5%, High khoảng 1%.
- Bảng lịch sử bên dưới chỉ lưu AP, chưa báo cáo PR-AUC theo hình thang; không đổi nhãn các số cũ thành PR-AUC.
- Đây là benchmark subset, chưa phải full-data/hidden-test được học phần thống nhất.

| Split | Rows | Fraud | Từ | Đến |
| --- | ---: | ---: | --- | --- |
| train | 120000 | 1137 | 2019-01-01 00:00:18 | 2019-03-08 23:30:46 |
| validation | 30000 | 240 | 2019-03-08 23:31:07 | 2019-03-22 04:13:58 |
| test | 30000 | 130 | 2020-06-21 12:14:25 | 2020-06-30 23:43:25 |

## Kết quả benchmark lịch sử — 30.000 dòng test

| Model | Val AP | Test AP | Precision | Recall | F1 | Recall@Top1% | FP@Top1% | Review % |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| logistic_regression | 0.1990 | 0.1242 | 0.0682 | 0.7538 | 0.1251 | 0.4231 | 245 | 4.79 |
| hist_gradient_boosting | 0.8476 | 0.7591 | 0.0883 | 0.9692 | 0.1618 | 0.8308 | 192 | 4.76 |
| hist_gradient_boosting_tuned | 0.8508 | 0.7622 | 0.0918 | 0.9769 | 0.1679 | 0.8154 | 194 | 4.61 |
| catboost | 0.8419 | 0.7503 | 0.0857 | 0.9615 | 0.1574 | 0.8308 | 192 | 4.86 |
| catboost_balanced | 0.8278 | 0.7309 | 0.0879 | 0.9692 | 0.1612 | 0.8308 | 192 | 4.78 |
| amount rule | — | 0.1513 | 0.0740 | 0.7769 | 0.1351 | 0.5000 | 235 | 4.55 |

Model của lần benchmark lịch sử: **hist_gradient_boosting_tuned**.

Maximum validation Average Precision; ties use validation Recall@Top1%, then original baseline. Same three features and chronological split for all candidates. Test is reporting only.

Confusion matrix test của model đã chọn, theo thứ tự `[[TN, FP], [FN, TP]]`:

```json
[[28614, 1256], [3, 127]]
```

## Diễn giải và giới hạn

Kết quả tốt nhất ở đây chỉ áp dụng cho các ứng viên và split đã đo. Không khẳng định một thuật toán luôn tốt nhất cho mọi dữ liệu fraud. Không sửa lựa chọn theo bảng test sau khi chạy.

Trong benchmark lịch sử, class weighting được so sánh như một ứng viên riêng;
SMOTE trước khi chia thời gian hoặc ghép nhãn vào feature sẽ làm sai protocol nên
không dùng. Hợp đồng inference lúc đó chưa có token để xây lịch sử và chưa dùng
feature địa lý. Pipeline mới đã bổ sung context và lịch sử bền vững; score vẫn
chưa được hiệu chuẩn thành xác suất xác nhận fraud.

Review rate là workload theo ngưỡng validation, có thể thay đổi trên test. Quyết định analyst không tự động trở thành ground truth. Cần thêm full-data evaluation, nhiều cửa sổ thời gian và đánh giá theo review capacity trước khi thay protocol nghiệm thu.

Artifact kèm checksum SHA-256; worker xác minh trước deserialization và chỉ nhận việc sau khi nạp model/threshold hợp lệ. CatBoost inference dùng một thread. Việc thay artifact cần restart scoring worker; dữ liệu đã chấm giữ model/routing version cũ.

## Nguồn kỹ thuật

- [CatBoost: categorical features](https://catboost.ai/docs/en/features/categorical-features)
- [CatBoost: training parameters and class weights](https://catboost.ai/docs/en/references/training-parameters/common)
- [scikit-learn: average precision](https://scikit-learn.org/stable/modules/generated/sklearn.metrics.average_precision_score.html)

<!-- current-ml-model:start -->
## Current single-model evaluation

Model: `catboost`; features: `catboost-causal-account-v2`.

Full source by default; chronological 80/20 train/validation; later test file

History policy: `cold_start_each_split`. Each split starts with empty account history and replays shared online features before updating history. Context fallback uses shared defaults; no global statistics. Transaction IDs order ties and are not features.

Validation controls early stopping (50 rounds) and the q95/q99 routing thresholds. The amount rule uses train amount quantiles and trains no additional model. Existing production floors and champion comparisons still apply.

Thresholds (medium, high): `[0.01534700814105262, 0.3684402060579571]`.

| Split | Rows | Fraud | Start | End |
| --- | ---: | ---: | --- | --- |
| train | 1037340 | 5968 | 2019-01-01 00:00:18 | 2020-03-06 07:15:17 |
| validation | 259335 | 1538 | 2020-03-06 07:16:43 | 2020-06-21 12:13:37 |
| test | 555719 | 2145 | 2020-06-21 12:14:25 | 2020-12-31 23:59:34 |

| Evaluation | PR-AUC (trapezoidal) | AP | Precision | Recall | F1 | Recall@Top1% | FP@Top1% | Review % |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| CatBoost validation | 0.9630 | 0.9630 | 0.1185 | 0.9987 | 0.2118 | 0.9740 | 1096 | 5.00 |
| CatBoost test | 0.9365 | 0.9365 | 0.0834 | 0.9949 | 0.1538 | 0.9702 | 3477 | 4.61 |
| Amount rule test | 0.1368 | 0.1369 | 0.0605 | 0.7515 | 0.1119 | 0.4802 | 4528 | 4.80 |

PR-AUC uses trapezoidal integration of the Precision-Recall curve. AP is non-interpolated Average Precision, reported separately. A dash means the historical report did not measure PR-AUC. Promotion requires PR-AUC >= 0.70 and no PR-AUC regression against the champion; AP is reporting only.

Test confusion matrix `[[TN, FP], [FN, TP]]`:

```json
[[530109, 23465], [11, 2134]]
```

Fit time: 126.9 seconds. Data hash: `0649d4f9aaa3722846dd7ef12b68f890c0dee30db28f04aaac6855454234306e`.

`feature_code_sha256`: `caac328c2bcde984d9d72db15a87d28c168f5135965bdafe99e01737cf659604`.

Model parameters:

```json
{
  "allow_writing_files": false,
  "bagging_temperature": 0.8948273504276488,
  "border_count": 240,
  "cat_features": [
    "category",
    "state",
    "job",
    "age_group"
  ],
  "depth": 10,
  "eval_metric": "PRAUC",
  "gpu_ram_part": 0.65,
  "iterations": 600,
  "l2_leaf_reg": 7.976195410250031,
  "learning_rate": 0.037478113360623636,
  "random_seed": 42,
  "random_strength": 1.9947499470277128,
  "scale_pos_weight": 243.9498941564189,
  "task_type": "GPU",
  "thread_count": 4,
  "verbose": 100
}
```

Scores are uncalibrated. These measurements describe the recorded splits; repeated use of the test set for release decisions does not provide an independent estimate for real-world deployment.
<!-- current-ml-model:end -->

## Kiểm chứng tích hợp bản causal

- Tính lại metric từ model đã lưu trên cùng 555.719 giao dịch test, không train lại:

  | Model/luật | PR-AUC (hình thang) | Average Precision (AP) |
  | --- | ---: | ---: |
  | CatBoost causal hiện tại | 0,9365403598 | 0,9365484192 |
  | Amount rule | 0,1367878807 | 0,1369030158 |
  | Model v1 đã lưu | 0,7825365880 | 0,7803936009 |

  Bảng trên tách rõ hai phép tính; các giá trị làm tròn bốn chữ số có thể trùng nhau.
  Báo cáo JSON local và phần Current single-model evaluation đã được cập nhật.
- Artifact local mặc định: `catboost-b9bfa200fd9d`, được train trên GPU local.
  Job production train lại trên CPU; gate vẫn kiểm tra artifact thực tế của mỗi release.
- Cả lệnh `ml/train.py` và `ml/evaluate.py` cho Test AP **0,9365484192** trên cùng
  555.719 dòng, 2.145 fraud. Không lấy lại điểm số của bản public làm số đo bản causal.
- So với artifact v1: AP 0,7804 → 0,9365; Recall@Top1% 0,8853 → 0,9702;
  fraud bị bỏ sót tại ngưỡng review 41 → 11.
- Review tăng từ 25.218 lên 25.599 giao dịch (4,54% → 4,61%); cảnh báo sai
  tăng từ 23.114 lên 23.465. Ranking cải thiện, nhưng precision ở ngưỡng review
  vẫn khoảng 8,34%; không diễn giải AP cao thành precision vận hành cao.
- Cả 8 điều kiện gate đều đạt trên cùng SHA-256 test CSV. Báo cáo local:
  `reports/catboost_causal_evaluation.json`, `reports/pre_catboost_evaluation.json`
  và `reports/catboost_causal_gate.json`.
- Artifact/report v1 được giữ trong `artifacts/pre-catboost-v1/` trước khi thay
  model local. Chưa push/deploy, chưa đổi champion trên GCS.
- Bộ Python: 122 test pass, 5 skip (4 cần PostgreSQL test riêng; 1 cần artifact
  notebook cũ). Test chạy với model LLM/embedding mặc định của project trong
  process; không sửa `.env`. Docker daemon local chưa chạy nên chưa chạy lại
  integration stack RabbitMQ/PostgreSQL bằng Docker.
- Kiểm tra bổ sung 200 giao dịch CSV qua ingestion → scoring → projection với
  SQLite: điểm số batch/online trùng nhau đến sai số 1e-12, retry không nhân đôi
  lịch sử, và reload model/session giữa lượt chấm vẫn giữ kết quả nhất quán.
