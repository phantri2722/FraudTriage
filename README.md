# FraudTriage

Báo cáo ứng dụng: [nguồn LaTeX và hướng dẫn](docs/report/README.md), [bản PDF](output/pdf/fraudtriage-report.pdf).

Monitoring sau deploy: xem [hướng dẫn feedback, duyệt kết luận và dashboard chất lượng](docs/monitoring.md).

Hệ thống điều tra giao dịch mô phỏng, theo [kiến trúc nhóm](docs/architecture.md):
các service tách trách nhiệm, giao tiếp bất đồng bộ bằng RabbitMQ, một PostgreSQL
với schema tách quyền ghi. LLM không nằm trong đường scoring.

```text
Ingestion → RabbitMQ → Scoring → RabbitMQ → Cases
                                         Cases → RabbitMQ → Copilot
                                         Cases ← RabbitMQ ← Copilot
```

## Chạy Docker

```powershell
uv run python deploy/configure.py
docker compose build
docker compose run --rm download
docker compose run --rm trainer
docker compose up -d --wait postgres rabbitmq setup ingestion-api scoring-worker case-service dashboard
docker compose run --rm simulator
```

Bỏ download/trainer nếu đã có dataset và artifact/checksum tương thích.
Configure giữ nguyên credentials đã có trong .env, sinh giá trị còn thiếu.
Copilot dùng Vertex AI trong project `fraudtriage`, không cần Gemini API key.
VM dùng service account; chạy Python local có thể dùng tài khoản gcloud đã đăng nhập.
Xem [cấu hình Vertex và đánh giá RAG](docs/rag-evaluation.md) trước khi chạy indexer.

| Thành phần | Địa chỉ |
| --- | --- |
| Dashboard | http://localhost:8088 |
| Ingestion API / Swagger | http://localhost:8000/docs |
| Case/Auth API / Swagger | http://localhost:8001/docs |
| RabbitMQ Management | http://localhost:15672 |
| Prometheus, profile monitoring | http://localhost:9090 |

## Code và container

Bốn service nghiệp vụ dùng chung image, mỗi service một container:

- ingestion-api: API nhận giao dịch, consumer chiếu kết quả scoring, publisher.
- scoring-worker: ML scoring consumer và publisher.
- case-service: API case/auth, consumer scoring/brief và publisher.
- copilot-worker: retrieval/OpenAI consumer và publisher.

app.run giám sát process trong từng container; app.main tạo API theo SERVICE;
app.worker chọn consumer/publisher. Không có API HTTP riêng cho scoring/copilot.
Setup và indexer là job chạy xong thoát. Không cần container publisher riêng.

## Dữ liệu và sự kiện

Database fraudtriage có bốn schema ingestion/scoring/cases/copilot. Mỗi schema có
Outbox/Inbox riêng, mỗi role runtime chỉ ghi schema của mình. Không gọi hàm ghi
xuyên service. Các sự kiện transaction.accepted, scoring.completed/failed,
brief.requested, brief.completed/failed đều đi qua RabbitMQ.

API chỉ trả 202 sau commit yêu cầu + Outbox. ID/payload trùng trả record cũ,
ID trùng nhưng payload khác trả 409. Label hoặc dữ liệu sai trả 422.
GET /transactions/{id} đọc trạng thái chiếu từ sự kiện, có eventual consistency.
Low không mở case; medium/high mở case review; unscored vào luồng ngoại lệ.

Payload phải có `account_token` (bí danh, không gửi `cc_num`), `merchant_token`,
`city_token` (bí danh), `gender` (`M`/`F`), `state`, `job`, `dob` (ngày ISO),
`city_pop` (số nguyên không âm), cùng `transaction_id`, `trans_date_trans_time`,
`amt`, `category`, `lat`, `long`, `merch_lat`, `merch_long`.
Xem payload mẫu và quy tắc thời gian tại [hợp đồng](contracts/README.md).
Scoring lưu lịch sử theo account, sắp theo khóa `(trans_date_trans_time, transaction_id)`:
so thời gian trước, ID theo thứ tự từ điển khi trùng thời gian. Cùng thời gian nhưng
ID lớn hơn được chấm; khóa nhỏ hơn hoặc bằng mốc đã lưu thành `unscored` để xử lý
ngoại lệ, không gán Low và không sửa lịch sử. `transaction_id` chỉ dùng xác định
thứ tự/chống trùng, không bao giờ làm đầu vào đặc trưng ML.
Retry đúng ID/payload vẫn giữ kết quả cũ.

Cases có claim/note/request_info/escalate/close; action cần expected_version và
lý do. Close cần outcome, case escalated chỉ Lead đóng. Brief không sửa score,
không đóng case và không tự xác nhận gian lận. Mọi quyết định có audit.

## Auth, ML, Vertex AI

Dashboard đăng nhập analyst/lead, mật khẩu lấy từ .env (mặc định Analyst@123/Lead@123).
Mật khẩu lưu salted PBKDF2; cookie HttpOnly tám giờ có CSRF/origin check. Đổi mật khẩu
rồi chạy docker compose run --rm setup để thu hồi phiên cũ và cập nhật account.
API keys dành cho automation.

Pipeline ML dùng LightGBM 24 đặc trưng nhân quả với cấu hình đã chọn cố định;
huấn luyện thường không chạy Optuna. Nguồn train chia theo thời gian 80/20;
đặc trưng lịch sử chỉ dùng giao dịch trước. Validation đặt High khoảng 0,5% và
tổng Medium+High khoảng 4%, ngưỡng được đóng băng trước khi chấm test. Trên
benchmark Sparkov đã biết: PR-AUC 0,9673; Recall@Top1% 98,41%; quota review 4%
bỏ sót 11 fraud. Xem [đánh giá ML](docs/ml-evaluation.md). Thay đổi chưa được
push/deploy; cần đánh giá trên dữ liệu thời gian mới trước khi triển khai.
Vertex AI dùng `gemini-3.1-flash-lite` để soạn Brief và `gemini-embedding-2` 768 chiều để tìm playbook;
playbook ở knowledge/playbook/. Brief giữ snapshot/prompt/citations/versions.
Copilot giữ các nhóm đủ điều kiện theo quy tắc feature (tối đa năm), truy xuất theo từng nhóm và
hợp nhất tối đa sáu chunk; xem [thiết kế retrieval và đánh giá](docs/llm-retrieval.md).
Provider lỗi chỉ ảnh hưởng brief, không cản scoring/analyst.

## Migration và kiểm tra

Alembic 0001–0006 tạo trực tiếp bốn schema, các bảng theo service và lịch sử account
trong schema Scoring. Migration
chỉ chạy trong setup; quyền admin/migration không cấp cho runtime.
Xem [migration](docs/migrations.md), [vận hành](docs/operations.md),
[hợp đồng sự kiện](contracts/README.md) và [CI/CD GCP](docs/cicd-gcp.md).

```powershell
uv run ruff check .
uv run pytest -q
uv run python scripts/smoke.py
uv run python scripts/check_briefs.py
docker compose exec -T ingestion-api python deploy/queue_status.py
docker compose --profile monitoring up -d prometheus
```

Browser test: npm ci, npx playwright install chromium, npm test trong frontend/.
Không commit .env, dataset, reports hoặc artifacts.

### Thử tải scoring với Locust

Chạy từ thư mục gốc sau khi cấu hình `.env` và chuẩn bị
`datasets/fraudTest.csv`, `artifacts/model.joblib` và checksum của mô hình.

```powershell
$locustCompose = @('-p', 'fraudtriage-locust', '-f', 'compose.yaml', '-f', 'simulator/compose.locust.yaml')
docker compose @locustCompose build scoring-worker
docker compose @locustCompose build locust
docker compose @locustCompose up -d --no-build locust
```

Mở http://localhost:8089 để xem số yêu cầu, lỗi HTTP và độ trễ tới lúc API
trả `202`. Locust khởi động 5 giây rồi gửi 20 giao dịch/giây trong 60 giây.
Project thử tải chỉ chạy API tiếp nhận, scoring worker và các dịch vụ phụ thuộc.

Đọc `dispatch_to_postgres_commit_ms.p95` trong
`output/locust/scoring-20rps.json` để lấy p95 toàn luồng, từ lúc gửi yêu cầu
đến lúc PostgreSQL commit kết quả phân luồng. Khi xem xong, chạy
`docker compose @locustCompose down --volumes` để dọn project thử tải.
