# FraudTriage

Hệ thống hỗ trợ điều tra giao dịch: **ingestion → RabbitMQ → ML scoring → case →
Gemini copilot → dashboard chuyên viên**. API, consumer và outbox publisher chạy
thành process/container riêng. PostgreSQL có database và credentials riêng cho
từng owner. Hệ thống không tự chặn thanh toán hoặc thay quyết định của analyst.

## Chạy toàn bộ bằng Docker

Giữ `GEMINI_API_KEY` sẵn có trong `.env`, chạy từ root repo:

```powershell
uv run python deploy/configure.py
docker compose build
docker compose run --rm download
docker compose run --rm trainer
docker compose up -d
docker compose run --rm simulator
```

Bỏ download nếu đã có `datasets/fraudTrain.csv` và `datasets/fraudTest.csv`. Bỏ
trainer nếu đã có artifact tương thích cùng file checksum. `configure.py` giữ
nguyên Gemini key và các giá trị đã có, tạo credentials còn thiếu và token scrape
trong `deploy/local-secrets/`. `.env`, secrets, dataset và artifacts không commit.
Sau khi kéo cập nhật có cấu hình mới, chạy lại configure trước Compose.

| Thành phần | Địa chỉ |
| --- | --- |
| Dashboard | <http://localhost:8088> |
| Ingestion API / OpenAPI | <http://localhost:8000/docs> |
| Case API / OpenAPI | <http://localhost:8001/docs> |
| RabbitMQ Management | <http://localhost:15672> |
| Prometheus, khi bật profile monitoring | <http://localhost:9090> |

Đăng nhập dashboard bằng tài khoản/mật khẩu demo được tạo khi chạy configure:

| Tài khoản | Mật khẩu ban đầu | Vai trò |
| --- | --- | --- |
| `analyst` | `Analyst@123` | Fraud Analyst |
| `lead` | `Lead@123` | Risk Lead |

Đổi `ANALYST_PASSWORD` / `LEAD_PASSWORD` trong `.env`, rồi chạy
`docker compose up -d auth-setup case-api` để cập nhật mật khẩu; phiên cũ của
tài khoản được đổi mật khẩu sẽ bị thu hồi. Database lưu salted password hash,
phiên đăng nhập dùng cookie HttpOnly có thời hạn tám giờ, có thể đăng xuất và
thu hồi; trình duyệt không lưu API key. Các API key vẫn phục vụ simulator,
monitoring và kiểm thử tự động. RabbitMQ dùng user `fraud` và `RABBITMQ_PASSWORD`.
Có thể đổi cổng dashboard bằng `DASHBOARD_PORT`.

## API bất đồng bộ và workflow

- `POST /transactions`: bearer `INGEST_API_KEY` hoặc Lead; trả **202 + Location**
  sau khi commit transaction/outbox. Cùng ID/payload trả record cũ, khác payload
  trả 409. Dữ liệu sai hoặc có nhãn ground truth bị từ chối bằng 422.
- `GET /transactions/{id}`: trạng thái accepted/scored/unscored và kết quả/version
  khi có. Read model được cập nhật bằng sự kiện; reconciler sửa trạng thái chậm
  qua scoring owner API. Lỗi lưu trữ/backlog trả 503, rate limit trả 429.
- `GET /cases`: phân trang và lọc priority/status/assignee. High ưu tiên trước;
  Low thông thường không tạo case, unscored vào hàng đợi ngoại lệ.
- `GET /cases/{id}`: dữ liệu gốc, scoring, brief, phiên bản và audit.
- `POST /cases/{id}/actions`: claim, note, request_info, escalate, close; cần
  `expected_version` và lý do. Close cần outcome; case escalated chỉ Lead đóng.
  Ghi workflow và audit trong cùng transaction; phiên bản cũ trả 409.

Dashboard hiển thị dữ kiện, nguồn brief và lịch sử; hồ sơ đang mở không bị polling
ghi đè form. Đọc dữ liệu mới trước khi gửi lại sau xung đột. Quyết định analyst
không tự động trở thành ground truth của ML.

```powershell
uv run python simulator/replay.py --limit 200 --concurrency 16 --rate 20 --id-prefix my-run-
```

Simulator dùng 202 + polling, retry hữu hạn cùng ID/payload. Dùng prefix mới cho
phép đo tải mới; retry ID cũ lấy lại kết quả cũ. Báo cáo `reports/replay.json`
tách latency scoring ghi ngay trước commit và latency client quan sát kết quả
bền vững, gồm polling. Thời gian brief được đo riêng.

## Gemini và knowledge base

Mặc định dùng **gemini-3.5-flash-lite** cho brief và **gemini-embedding-001** cho
embedding 768 chiều. Compose chạy migration, indexer rồi copilot worker độc lập;
provider lỗi không chặn scoring hoặc review. Retry có backoff và DLQ; không có
brief thành công giả để che lỗi.

Bộ [playbook tự soạn](knowledge/playbook/README.md) gồm sáu tài liệu tiếng Việt,
được chia đoạn theo mục và truy xuất bằng pgvector cosine + lexical search/RRF.
Index có content hash và chỉ được kích hoạt sau khi build hoàn tất; khởi động lại
dùng cache. Thay playbook/version thì chạy `docker compose run --rm indexer`.
Thay model environment thì recreate worker. Đây là tài liệu mô phỏng cần thay bằng
Common Knowledge Base của giảng viên khi nghiệm thu học phần.

Evidence gửi Gemini chỉ có số tiền, category, thời gian nguồn và metadata scoring;
không gửi transaction ID, tọa độ, danh tính hoặc ground truth. Brief giữ snapshot
evidence, prompt/model/index version, chunk IDs và nội dung nguồn. Các kiểm tra
schema, evidence path, số liệu và citation IDs không thay thế review ngữ nghĩa.

## ML: so sánh và triển khai

`ml/train.py` so sánh Logistic Regression, HGB gốc, HGB cấu hình khác và hai
CatBoost với cùng amt/category/giờ giao dịch. Chia train/validation theo thời gian,
chọn model bằng validation Average Precision rồi mới báo cáo test. Hai ngưỡng
routing dựa trên validation; không điều chỉnh theo test hoặc thay từ LLM.

Lần đo Docker đã chọn **hist_gradient_boosting_tuned**. Xem [bảng kết quả và các
đánh đổi](docs/ml-evaluation.md). Default 150k train-source/30k test là subset;
tăng `--train-rows`/`--test-rows` theo protocol được thống nhất. Không khẳng định
một model luôn tốt nhất cho mọi dữ liệu fraud.

Trainer xuất `artifacts/model.joblib` và `.sha256`; worker xác minh tính toàn vẹn
trước khi deserialize. Chỉ nạp artifact do dự án tạo. Artifact cũ chưa có checksum
cần train lại. Sau khi đổi artifact, restart scoring worker; kết quả đã lưu giữ
model/routing version cũ. Artifact notebook `baseline.joblib` không phải artifact
triage ba mức. Model và thresholds không được train trong request.

```powershell
docker compose run --rm trainer
docker compose restart scoring-worker
uv run python scripts/write_ml_summary.py
```

## Kiểm tra và vận hành

```powershell
uv sync --locked
uv run ruff check .
uv run pytest -q
uv run python scripts/smoke.py
uv run python scripts/check_briefs.py
docker compose --profile monitoring up -d prometheus
docker compose exec -T ingestion-publisher python deploy/queue_status.py
```

Frontend dùng npm/Vite; kiểm thử trình duyệt dùng stack Docker thực:

```powershell
cd frontend
npm ci
npx playwright install chromium
npm test
```

Browser test kiểm tra đăng nhập, giữ phiên sau reload, đăng xuất, phân quyền,
tra cứu qua owner API và tạo case riêng để nhận việc/kết thúc inconclusive có audit.
[Hướng dẫn vận hành](docs/operations.md) có backup/restore, fault
tests và phạm vi số đo. Fault test dừng broker/DB/worker, chỉ chạy trên stack local
cô lập. Restart không cần xóa volume. Compose một máy kiểm chứng chức năng;
các mục tiêu HA, tải đỉnh và retention trong thiết kế cần nghiệm thu riêng.

## Demo đồng bộ cũ

`app.main` giữ demo local không database/LLM để kiểm tra hồi quy baseline:

```powershell
uv run python scripts/demo.py
```

API này trả score ngay và không dùng với simulator bất đồng bộ mới. Entrypoint
Docker của hệ thống đầy đủ là `app.event_api` và `app.worker`.

Tài liệu: [kiến trúc](docs/architecture.md), [hợp đồng sự kiện](contracts/README.md),
[yêu cầu học phần](docs/CHỦ%20ĐỀ%205.docx.md).
