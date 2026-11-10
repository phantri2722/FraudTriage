# Đánh giá RAG từ lần gọi model thực tế

`scripts/evaluate_rag.py` chạy cùng `event_handler` dùng trong pipeline. Bộ 31 giao dịch đóng băng nằm ở `evaluation/datasets/real_test_31.json`; nhãn fraud chỉ dùng phân tổ báo cáo, không đưa vào model hoặc judge.

## Dữ liệu chấm

Mỗi brief lưu nguyên `prompt`, `system_instruction` của lần sinh thành công và `raw_response`. `evaluation/inputs.py` tạo sample:

- `user_input`: JSON chứa nguyên `SYSTEM`, `EVIDENCE` và `TOPIC_QUERIES` lấy từ lần gọi thật. `TOPIC_QUERIES` giữ topic, query, evidence_paths của tất cả nhóm được chọn trong RETRIEVAL_PLAN; không bổ sung câu yêu cầu từ file nhãn.
- `response`: nguyên `raw_response`, không viết lại summary/checklist, không thêm yêu cầu từ annotation.
- `retrieved_contexts`: nội dung DOCUMENTS theo đúng thứ tự gửi model. Nội dung chunk và ghi chú reranker không được ghép vào câu hỏi để chấm chính độ liên quan của chúng.
- Riêng Faithfulness nhận thêm EVIDENCE làm nguồn kiểm chứng vì brief mô tả cả dữ kiện giao dịch và hướng dẫn trong tài liệu. Context precision/relevance chỉ nhận các chunk truy xuất.

Trước khi gọi judge, evaluator kiểm tra toàn bộ brief: evidence khớp dataset/snapshot, documents khớp citations, topic plan khớp bản lưu, JSON câu trả lời gốc khớp nội dung brief. Hash sample ràng buộc cả lần gọi gốc, đầu vào chấm, câu trả lời và context. Điểm cache chỉ được dùng lại khi sample và cấu hình judge khớp. Đây là ánh xạ dữ liệu từ prompt thật sang các trường Ragas, không phải truyền toàn bộ prompt chứa tài liệu vào trường câu hỏi.

Brief cũ thiếu câu trả lời gốc bị từ chối; không tự dựng input mới để chấm câu trả lời cũ. Hai chế độ query `generic`/`requirements` và judge checklist tự bổ sung đã bị bỏ. Các báo cáo từng dùng query tự ghép đã bị xóa vì không dùng được để so sánh chính xác với cách chấm này.

## Các chỉ số và giới hạn

Dùng bốn metric Ragas: Faithfulness, Response Relevancy (strictness=3), Context Precision Without Reference, Context Relevance. Không chấm Context Recall vì chưa có reference đã được kiểm chứng.

Response Relevancy đo tương đồng giữa câu hỏi được tái dựng từ response và input. Với tác vụ sinh brief gồm chỉ thị, JSON và evidence dài, điểm chịu ảnh hưởng của độ dài/định dạng. Nó không xác nhận checklist đã đủ mọi bước nghiệp vụ. Context Precision Without Reference cũng dùng response được sinh ra nên không thay thế precision@6 theo nhãn chunk độc lập.

Nhãn chunk ở `evaluation/annotations/` là bản nháp đã dùng trong phát triển, chưa được chuyên gia thẩm định độc lập. Chấm nhãn bằng `scripts/score_chunk_retrieval.py`, tách khỏi Ragas; không đưa nhãn hoặc đáp án chunk vào prompt. Bộ 31 ca đã được xem xét trong phát triển, chưa phải tập nghiệm thu độc lập. Không bảo đảm điểm cao hoặc hiệu năng ngoài bộ này.

## Chạy

Kết quả lượt chạy ngày 10/11/2026 trên 31 ca, dùng retrieval đã lưu của phiên bản
`checklist-applicability-coverage-v7`: 30 brief hợp lệ được chấm đủ bốn metric;
một ca bị validator chặn vì `category_first_use_contradiction`. Trung bình trên
30 ca hợp lệ: Faithfulness **0.98120**, Response Relevancy **0.69295**, Context
Precision Without Reference **0.94275**, Context Relevance **1.00000**. Không còn
lỗi judge sau khi làm mới OAuth và chạy tiếp các chỉ số còn thiếu. Các điểm này
không so trực tiếp với báo cáo cũ dùng query tự ghép. Báo cáo chi tiết được sinh
tại `reports/rag_current_evaluation.json` và `.md`, thuộc thư mục Git bỏ qua.

Sinh brief trên retrieval đã lưu, kiểm tra lại với playbook/cấu hình hiện tại; không cần database PostgreSQL:

```powershell
uv run --group evaluation python scripts/evaluate_rag.py --frozen-retrieval-from reports/rag_applicability_coverage_v7_validation.json --skip-judge --output reports/rag_current_evaluation.json
```

Lệnh trên gọi model sinh brief, chưa gọi judge. Để sinh và chấm cùng lượt, bỏ `--skip-judge`. Để chỉ chấm lại các brief có capture hợp lệ:

```powershell
uv run --group evaluation python scripts/evaluate_rag.py --rejudge-from reports/rag_current_evaluation.json --output reports/rag_current_rejudged.json
```

Chạy cả retrieval/generation/judge trên PostgreSQL đánh giá riêng:

```powershell
uv run --group evaluation python scripts/evaluate_rag.py --init-db --output reports/rag_current_evaluation.json
```

Mặc định database `fraudtriage_rag_eval` tại localhost:55432, không phải database production. `--init-db` chỉ chấp nhận database mang tên này. `--resume` yêu cầu identity không đổi. `--skip-judge`/`--retrieval-only` phục vụ kiểm tra từng bước. Lỗi judge được lưu thành lỗi, không quy về điểm không.

Đối chiếu trước/sau chỉ có ý nghĩa khi cùng cách tạo sample, dataset, context và cấu hình chấm. Việc sửa evaluator không tạo ra điểm mới; các test tự động chỉ kiểm tra luồng dữ liệu, không chứng minh chất lượng đầu ra.
