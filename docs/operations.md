# Vận hành và kiểm chứng Docker

## Khởi động

Từ root repo, giữ `GEMINI_API_KEY` trong `.env` rồi chạy:

```powershell
uv run python deploy/configure.py
docker compose build
docker compose run --rm download
docker compose run --rm trainer
docker compose up -d
docker compose run --rm simulator
```

Bỏ download/trainer khi dataset và artifact tương thích đã có. Dashboard:
<http://localhost:8088>; ingestion API: <http://localhost:8000/docs>; case API:
<http://localhost:8001/docs>. Simulator, training, migration, indexing, API,
consumer, outbox publisher và dashboard đều có entrypoint Docker.

`configure.py` giữ nguyên Gemini key, tạo các khóa còn thiếu và token scrape
trong `deploy/local-secrets/`. Không commit thư mục này hoặc `.env`. Mỗi owner
ingestion/scoring/cases/copilot có database, role và mật khẩu riêng. Service
`database-setup` nâng cấp credentials trên volume đang có, không xóa dữ liệu.
Chỉ service provisioning nhận credentials admin PostgreSQL.

## Trạng thái và backlog

```powershell
docker compose ps
docker compose logs --tail 50 scoring-worker
docker compose exec -T ingestion-publisher python deploy/queue_status.py
docker compose --profile monitoring up -d prometheus
```

Prometheus ở <http://localhost:9090>, scrape owner APIs qua internal bearer token.
Các metric hiện có là số record, outbox chưa publish và tuổi outbox cũ nhất.
Worker healthcheck dùng heartbeat sau khi model/client/broker đã sẵn sàng; API
readiness kiểm tra DB và backlog. Ingestion có hạn mức lưu bền vững theo cửa sổ
thời gian; vượt `MAX_INGEST_PER_SECOND` trả 429. Backlog gồm cả yêu cầu đã vào
broker nhưng chưa có kết quả; vượt `MAX_BACKLOG` trả 503. Retry cùng ID/payload
vẫn nhận lại record cũ. Đây là giới hạn admission, không phải tuning ngưỡng ML.

Scoring result được chiếu về ingestion qua queue riêng. Reconciler đối chiếu các
yêu cầu còn accepted với API của scoring owner theo lô; nó không truy vấn bảng
private của scoring. Khi owner API tạm không truy cập được, client có thể nhận
503 để retry; kết quả đã có trong read model vẫn truy vấn được tại ingestion.

## Retry và cách ly

Queue quorum và message persistent; publisher confirm trước khi đánh dấu outbox,
consumer commit business result + inbox + next outbox trước ACK. Lỗi tạm thời có
backoff và số lần thử hữu hạn. Sai envelope/version được giữ ở `.dead`, không
tạo một scoring result giả cho transaction chưa tiếp nhận. Provider/model output
lỗi có thể đưa brief vào failed; analyst vẫn xử lý case được.

Kiểm tra queue và event ID trước khi xử lý DLQ. Inbox/business keys ngăn replay
cùng sự kiện tạo kết quả mới. Không dùng replay một terminal event để lén thay
score hoặc thay quyết định analyst. Một API re-score theo model mới cần run ID
và chính sách phiên bản riêng trước khi đưa vào sử dụng.

## Backup và restore kiểm chứng

```powershell
uv run python deploy/backup.py
uv run python deploy/verify_backup.py artifacts/backups/<timestamp>/cases.dump
```

Backup gồm snapshot từng database riêng; muốn snapshot đồng bộ qua nhiều owner
phải dừng tiếp nhận và drain queue theo cửa sổ bảo trì. `verify_backup.py` restore
vào database tên ngẫu nhiên riêng, đọc records rồi xóa đúng bản kiểm tra đó.
Model artifacts, `.env` và RabbitMQ cần chính sách backup riêng. Restart dùng
`docker compose stop/start` hoặc `up -d`; `down -v` sẽ xóa volume nghiệp vụ.

## Kiểm thử đã chạy ngày 2026-10-30

| Kiểm tra | Kết quả |
| --- | --- |
| Unit/integration Python ở feature reliability | 39 passed, 1 baseline parity test skipped |
| Browser desktop/mobile | 2 Playwright tests passed; claim/close/audit/citations |
| 200 giao dịch mới, target 20/s, concurrency 16 | Không lỗi; p95 client quan sát terminal 125 ms; khoảng 10 giây |
| Broker dừng trong khi nhận giao dịch | 202 sau DB commit; retry cùng ID; scoring phục hồi |
| Worker thoát sau commit trước ACK | Redelivery an toàn; chỉ một lần tạo business case |
| PostgreSQL dừng | API trả 503; cùng ID được tiếp nhận và scoring sau phục hồi |
| Envelope version không hỗ trợ | DLQ; không tạo false scoring record |
| Phân quyền DB | Owner đọc DB của mình, bị từ chối connect DB owner khác |
| Backup case → database kiểm tra riêng | Restore thành công và đọc được records |
| Gemini thực | Embedding 36 chunks; 21/21 brief của mẫu hoàn tất, citation IDs hợp lệ |
| Prometheus | Bốn target owner APIs đều up |
| Sau triển khai HGB được chọn bằng validation | 42 Python tests passed, 1 skipped; 2 browser tests passed |
| Model mới, 200 giao dịch mới ở 20/s | Không lỗi; p95 client quan sát terminal khoảng 156 ms |
| Simulator chạy trong Docker, 50 giao dịch mới | Không lỗi; p95 client quan sát terminal khoảng 150 ms |

Các báo cáo đầy đủ nằm trong `reports/`, ảnh giao diện trong `artifacts/` và đều
được gitignore. Số đo scoring lưu trong record lấy ngay trước commit; metric
client terminal bao gồm nhận HTTP, polling và việc quan sát kết quả bền vững.
Không dùng latency trả 202 thay cho latency scoring. Brief có thời gian generation
và thời gian gồm chờ queue riêng. Rubric nội dung vẫn cần người review vì dẫn đúng
ID không chứng minh nhận định đúng về mặt ngữ nghĩa.

Đây là cấu hình PostgreSQL/RabbitMQ một node trên Docker Desktop. Các giả định
HA, 200 giao dịch/s trong mười phút và dung lượng 90 ngày trong architecture chưa
được nghiệm thu bằng các phép thử ngắn này. Cần deployment nhiều miền lỗi,
replication/backup, partition/archive theo dung lượng và thử tải dài trước khi
cam kết các mục tiêu đó. Dashboard đăng nhập bằng tài khoản/mật khẩu `analyst`
và `lead`; vai trò lấy từ database, không do client tự chọn. Mật khẩu bootstrap
lấy từ `ANALYST_PASSWORD` / `LEAD_PASSWORD` trong `.env`; auth-setup lưu hash và
thu hồi phiên cũ khi mật khẩu thay đổi. API keys dành cho automation, không cần
nhập trên dashboard. Phiên cookie HttpOnly hết hạn sau tám giờ, có CSRF token
cho thao tác ghi và giới hạn đăng nhập sai. Đăng xuất xóa phiên phía server.

Mật khẩu hash bằng PBKDF2-HMAC-SHA256 với salt riêng và 600.000 vòng; xem
[OWASP Password Storage](https://cheatsheetseries.owasp.org/cheatsheets/Password_Storage_Cheat_Sheet.html).
Local HTTP dùng cookie SameSite=Lax; khi đặt sau HTTPS có thể cấu hình
`SESSION_COOKIE_SECURE=true` cho case-api.

Dashboard dùng Docker DNS resolver cho upstream API, tự cập nhật địa chỉ khi
container được thay trong rollout. Model worker yêu cầu artifact cùng checksum;
phần so sánh ML và đánh đổi của model đã chọn nằm ở [ml-evaluation.md](ml-evaluation.md).
