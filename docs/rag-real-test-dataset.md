# Dataset RAG từ ML test

Dataset đang dùng duy nhất: `evaluation/datasets/real_test_31.json`.
Có 31 ca (13 fraud, 18 non-fraud), một ca mỗi tổ hợp có dữ liệu của
`(nhãn fraud offline, số nhóm đủ điều kiện, mức risk)`, chọn theo hash cố định.
Có 31 trong 36 tổ hợp lý thuyết; không chia dev/holdout.

Nguồn là `datasets/fraudTest.csv` gồm 555.719 giao dịch Sparkov mô phỏng.
Replay feature nhân quả từ lịch sử rỗng đầu test và chấm bằng artifact
`artifacts/model.joblib` đã đóng băng. Không train lại hoặc đổi ngưỡng để
lấy mẫu. `is_fraud` không đưa vào features, prompt hoặc LLM judge.

Năm nhóm là nhu cầu kiểm tra theo feature, không phải nhãn loại gian lận:
amount, frequency, geography, time, merchant/category. Phân bố trên toàn test:

| Số nhóm | Fraud | Non-fraud |
| --- | ---: | ---: |
| 0 | 33 | 75.088 |
| 1 | 280 | 245.605 |
| 2 | 708 | 192.307 |
| 3 | 773 | 39.213 |
| 4 | 350 | 1.345 |
| 5 | 1 | 16 |

Có 351/2.145 ca fraud có hơn ba nhóm, nên giữ tối đa năm nhóm đủ điều kiện;
context cuối vẫn tối đa sáu chunk. Số nhóm không xác nhận fraud, không thay
score. Không có nhóm thì dùng general_review.

Mỗi ca lưu case ID, vị trí dòng nguồn, nhãn offline và evidence chứa feature/
điểm thực. Không có reference answer, checklist chuẩn hoặc nhãn chunk được
kiểm chứng. Các nhãn tự gán và bộ 20/59/112 ca cũ đã xóa.

Mẫu chủ động tăng ca hiếm, không phản ánh tỷ lệ fraud toàn test; điểm macro
không phải ước lượng hiệu năng toàn quần thể. Đây là bộ đã được dùng trong
phát triển, không dùng để tuyên bố khả năng tổng quát hóa chưa thấy dữ liệu.

Để dựng lại: chạy `scripts/analyze_real_rag_topics.py`, rồi
`scripts/build_real_rag_dataset.py`. Cache tạm nằm trong `.cache/rag-evaluation/`.
Giữ dataset đóng băng hiện tại khi so sánh phiên bản. Xem
[cách chấm và giới hạn](rag-evaluation.md).
