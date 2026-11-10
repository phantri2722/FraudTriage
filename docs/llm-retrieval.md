# Chọn chủ đề retrieval bằng quy tắc feature

Phiên bản `feature-rules-v3-all-eligible` chọn tài liệu cho Case Brief từ snapshot đã scoring.
Không dùng SHAP, không train thêm model và không thay score/routing. Chủ đề là
vấn đề cần xác minh, không phải nhãn hay loại gian lận được xác nhận.

## Hợp đồng đầu vào

Scoring phát `feature_version` cùng snapshot; Cases chuyển tiếp vào evidence.
Chỉ phiên bản `catboost-causal-account-v2` với `processing=scored` được dùng để
kích hoạt quy tắc. Phiên bản cũ, thiếu/không biết phiên bản, unscored, thiếu
feature hoặc không có tín hiệu phù hợp đều dùng một query `general_review`.
Không suy ra phiên bản từ tên model. Event/brief cũ vẫn giữ nguyên snapshot.

## Năm nhóm và thứ tự ưu tiên

| Ưu tiên | Topic ID | Điều kiện |
| --- | --- | --- |
| 1 | `amount` | `unusual_amount` hoặc `very_unusual_amount` bằng 1; đủ lịch sử |
| 2 | `frequency` | `high_daily_activity` bằng 1, hoặc `is_rapid_succession` bằng 1 và có ít nhất một giao dịch trước |
| 3 | `geography` | `unusual_location` hoặc `is_impossible_travel` bằng 1; đủ lịch sử |
| 4 | `time` | `is_night` bằng 1; chỉ yêu cầu kiểm tra thời điểm, không khẳng định khác thói quen |
| 5 | `merchant_category` | `merchant_first_use` hoặc `category_first_use` bằng 1; đủ lịch sử |

Đủ lịch sử nghĩa là `has_history=1` và `trans_num_per_card >= 6`: snapshot đếm
cả giao dịch hiện tại, do đó có ít nhất năm giao dịch trước. Đây là chính sách
retrieval ban đầu, chưa được xác nhận tối ưu. Không thay công thức/ngưỡng feature
đã train. Cờ phải là số hữu hạn bằng 1; chuỗi, boolean và giá trị thiếu không
được coi là cờ bật. Không suy ra lịch sử cả đời từ lịch sử hệ thống quan sát.

Giữ tất cả nhóm đủ điều kiện, tối đa năm theo thứ tự cố định trên. Không ép đủ
năm. Giới hạn ba trước đây bỏ bớt nhóm ở 351/2.145 ca fraud trong tập test;
xem [thống kê và dataset từ ML test](rag-real-test-dataset.md). Query là các mẫu
tiếng Việt theo nhóm; không chèn token tài khoản, định danh hoặc nhãn thật.
Query chỉ chứa yêu cầu theo chủ đề, bỏ đoạn hướng dẫn chung lặp lại của v1 để
tránh làm loãng truy xuất. Các giới hạn về dữ kiện, bằng chứng, xác minh khách
hàng và quyền quyết định vẫn được kiểm soát bởi system prompt và validator.
Chưa có đảm bảo mọi bước bắt buộc được
retrieval bao phủ; cần chấm checklist theo rubric trước khi nghiệm thu.

## Retrieval và truy vết

Mỗi query dùng hybrid retrieval (embedding + BM25, weighted RRF). Nhánh lexical
đã thay `ts_rank` bằng thư viện `bm25s` (Lucene variant). Mặc định BM25 dùng
`k1=1.2`, `b=0.75`; vector weight `0.8`, BM25 weight `0.2`, không cộng hằng số
vào thứ hạng.
Đây là trọng số của các đóng góp theo **thứ hạng**, không cộng trực tiếp điểm
BM25 và cosine, cũng không chia quota chunk 80/20.

Tham khảo [Claude Cookbook](https://platform.claude.com/cookbook/capabilities-contextual-embeddings-guide)
cho tỷ lệ semantic/BM25 80/20 và công thức `weight / (index + 1)` trong hàm
`retrieve_advanced`; `index` bắt đầu từ 0. Tham khảo
[tham số BM25](https://www.elastic.co/docs/reference/elasticsearch/index-settings/similarity)
cho `k1`, `b`. Bước fusion theo công thức Cookbook, không dùng mẫu số `60 + rank`
của v4 trước đó. Chưa sao chép toàn bộ Contextual Retrieval pipeline Anthropic
(contextualization, candidate budget, storage/reranker) hoặc tối ưu trọng số trên
playbook này.

```text
score(chunk) = 0.8 / vector_rank + 0.2 / bm25_rank
```

Nhánh không tìm thấy chunk đóng góp 0. Mỗi nhánh lấy tối đa 16 ứng viên. BM25
tính document frequency và độ dài trung bình trên **toàn bộ active index**;
không chỉ trên các chunk vector đã tìm thấy. Chỉ nhận BM25 score > 0, nên query
không khớp từ nào không tự thêm chunk ngẫu nhiên. Tokenizer chuẩn hóa Unicode
NFC + casefold, giữ dấu tiếng Việt, số và tên feature; không dùng stopword tiếng
Anh hoặc stemming. Chưa dùng bộ tách từ ghép tiếng Việt.

Với kho hiện tại 64 chunk, BM25 sparse index được dựng/cache trong tiến trình
worker; cache tối đa bốn corpus/cấu hình. PostgreSQL vẫn là nguồn dữ liệu, không
cần thêm dịch vụ tìm kiếm hoặc extension. Mỗi query đọc nội dung active corpus;
đây là thiết kế cho playbook nhỏ, cần đánh giá lại khi kho tăng lớn. Index ID,
nội dung corpus và `k1/b` nằm trong cache key để tránh dùng nhầm phiên bản.

Các biến `RAG_VECTOR_WEIGHT`, `RAG_BM25_WEIGHT`, `RAG_BM25_K1`,
`RAG_BM25_B` cấu hình được trong `.env`/Compose. Không chấp nhận weight âm, NaN,
hai weight cùng bằng 0, hoặc tham số BM25 ngoài miền hợp lệ. Có thể đặt một
weight bằng 0 để chạy ablation. Audit/evaluator lưu cấu hình đầy đủ và phiên bản
BM25S; `--resume` từ chối khi cấu hình thay đổi. Không cần rebuild embedding index
nếu chỉ đổi BM25 hoặc trọng số.

Khi `RAG_RERANK=true`
(mặc định), lấy tối đa 20 ứng viên mỗi query theo chủ đề, cộng một query riêng
cho xác minh khách hàng, phân biệt tín hiệu/bằng chứng, quyền hạn và chuyển cấp.
Vẫn tối đa năm nhóm nghiệp vụ, nhưng tổng lượt retrieval có thể là sáu. Không
trộn phần quy trình chung vào mọi query như v1.

Phiên bản `hybrid-bm25-vector-reciprocal-rank-v5` giữ việc bỏ quota hai chunk mỗi document:
một file Markdown có nhiều mục hướng dẫn khác nhau, nên quota theo file có
thể loại mất mục liên quan. Hợp nhất ứng viên theo chunk ID, sau đó dùng model
copilot (`gemini-3.5-flash-lite`) xếp hạng listwise và chọn đúng sáu chunk. Model
nhận query có topic/evidence paths, bằng chứng giao dịch được lọc và nội dung ứng viên.
Reranker `checklist-applicability-coverage-v7` lọc phạm vi nguồn trước khi gọi model,
chặn cold start ở ca đã đủ lịch sử và yêu cầu chọn ID câu nguồn có thật. Hậu xử lý
thay nguồn trùng mục đích để phủ scope còn thiếu khi candidate có nguồn phù hợp.
Cold start và đối chiếu dữ liệu đầu vào được kiểm tra riêng; scope metadata không
phải bảo đảm ngữ nghĩa/checklist hoàn chỉnh.
Không gửi nhãn relevance, reference answer, score/risk, nhãn fraud hoặc thông tin
nhân khẩu học vào reranker. ID đầu ra phải là số nguyên thuộc tập ứng viên, không lặp.

Nếu lỗi provider/JSON/ID, dùng kết quả RRF hợp nhất luân phiên làm dự phòng:
lấy từng vị trí từ mỗi query, bỏ chunk ID trùng, giữ
**sáu chunk tổng cộng**. Audit ghi trạng thái dự phòng, loại lỗi (không ghi body
provider), usage, latency và pool/selection IDs. Nếu tắt `RAG_RERANK=false`, quay
lại năm query chủ đề tối đa, mỗi query sáu ứng viên và không gọi reranker.
Đây là chính sách chia context,
không phải điểm similarity có thể so sánh trực tiếp giữa các query. Các nhóm có
thể cùng dùng một chunk; không bảo đảm có chunk riêng cho mọi nhóm.

Nếu active index thay đổi giữa các query, job thất bại để retry, không ghép nguồn
thuộc hai index. Retrieval kiểm tra embedding model và playbook version của
active index khớp cấu hình worker.

Brief lưu `retrieval_plan` gồm phiên bản quy tắc, feature version, ngưỡng lịch
sử, các nhóm đủ điều kiện trước khi giới hạn, nhóm/query được chọn, evidence
paths kích hoạt, chunk ID ứng viên, chunk ID cuối cùng và lý do fallback.
Prompt/evidence/hash/index ID hiện có vẫn được lưu. RETRIEVAL_PLAN là dữ liệu;
`retrieval_config` lưu BM25 variant/version, tokenizer, `k1/b`, trọng số, RRF constant
và candidate budget (`rrf_k=0` cố định để truy vết công thức hiện tại).
Brief lưu cả câu trả lời gốc để evaluator đối chiếu đúng lần gọi model.
LLM chỉ được trích dẫn chunk thực sự nằm trong DOCUMENTS cuối cùng. Reranker
thêm một lần gọi model và tăng chi phí/độ trễ; chưa có cache kết quả rerank.

## Cập nhật playbook

Bộ demo được tăng lên `demo-v3`, sửa mô tả model cũ và mở rộng hướng dẫn theo
năm chủ đề, giải thích thay thế, cold start, retry, bằng chứng mâu thuẫn và
checklist có điều kiện. Bảng bao phủ nằm trong `knowledge/playbook/README.md`.
Bộ này vẫn là tài liệu tự soạn chưa được giảng viên phê duyệt. Common
Investigation Playbook của giảng viên là căn cứ nghiệm thu.

Máy đang có `.env` cũ cần đặt `PLAYBOOK_VERSION=demo-v3` cho indexer và worker,
chạy lại indexer, sau đó khởi động lại copilot worker. Không sửa tự động `.env`.
Với Docker Compose:

```powershell
docker compose run --rm indexer
docker compose up -d --force-recreate copilot-worker
```

Không cần train lại ML. Các kết quả scoring/event trước thay đổi chưa có
`feature_version` sẽ fallback sang review chung; không tự suy diễn hoặc sửa event cũ.

## Kiểm tra và đánh giá

Kiểm tra BM25 v4 trước khi đổi fusion: backend 178 passed, 4 skipped. Sau khi đổi
sang weighted reciprocal rank không có offset (v5), 75 test liên quan qua;
Ruff toàn workspace qua. Có integration test kết hợp BM25 và vector trên PostgreSQL/pgvector thật
trong database đánh giá riêng, với embedding stub để kiểm soát thứ hạng.
Image Docker đã build và chạy smoke test BM25 thành công.

Lượt retrieval thực tế [31 ca](../reports/rag_bm25_retrieval_validation.json) dùng
embedding/reranker thật: 31/31 ca có sáu chunk khác nhau, reranker 31/31 completed,
audit xác nhận vector/BM25 0.8/0.2, `rrf_k=0`. Định danh metadata đã được đổi sang
tên kỹ thuật sau khi hoàn tất, có hash report trước đổi tên; không tính lại hoặc
thay kết quả retrieval. Đây là kiểm tra thực thi retrieval, chưa chấm
Ragas hoặc chứng minh retrieval tốt hơn về nghiệp vụ.

Không tự áp image mới vào worker đang chạy với playbook/embedding cũ. Worker cũ
`demo-v1` / `gemini-embedding-001` cần được đồng bộ cấu hình provider, build index
tương thích và recreate worker khi triển khai. Chỉ thay BM25 trên index đã tương
thích thì không cần tính lại embedding. Các brief cũ giữ nguyên index/audit cũ.

```powershell
uv run pytest backend/tests/test_copilot_topics.py backend/tests/test_copilot.py backend/tests/test_cases.py -q
uv run pytest backend/tests/test_copilot_bm25.py -q
uv run ruff check .
```

Test tự động kiểm tra từng nhóm, cold start, thiếu dữ liệu/phiên bản, giới hạn
năm query chủ đề, chia context và loại trùng, truy vết brief, từ chối ghép index khác nhau.
Các test provider/retrieval dùng stub; không phải số đo chất lượng RAG thực tế.

Đánh giá hiện dùng bộ 31 ca đóng băng, cùng context budget sáu chunk và bốn
metric Ragas không cần reference. Bộ nhãn chunk nháp được chấm bằng script
riêng, không đưa vào Ragas hoặc model; chưa có gold chuyên gia kiểm chứng để
tuyên bố recall toàn kho hoặc Context Recall. Xem
[cách chạy và giới hạn đánh giá](rag-evaluation.md). Các điểm Ragas từ query
tự ghép trước đây đã bị loại bỏ, chưa có điểm mới từ evaluator đã sửa.
Đây là bộ đã dùng trong phát triển; chưa kết luận đạt mục tiêu ít nhất 90%
nhận định có căn cứ hoặc hiệu năng trên tập nghiệm thu độc lập.
