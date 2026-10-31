# Vận hành Docker

## Khởi động

```powershell
uv run python deploy/configure.py
docker compose build
docker compose up -d --wait
docker compose ps -a
docker compose logs --tail 50 ingestion-api scoring-worker case-service copilot-worker
docker compose exec -T ingestion-api python deploy/queue_status.py
```

Dashboard: http://localhost:8088. Ingestion: http://localhost:8000/docs; cases/auth: http://localhost:8001/docs.
Setup/indexer chạy xong thoát; bốn service nghiệp vụ chạy thường trực.
Mỗi service chứa consumer/publisher riêng; ingestion/cases có thêm API.

Mọi runtime service dùng database fraudtriage nhưng role/schema khác nhau,
credentials INGESTION/SCORING/CASES/COPILOT_DB_PASSWORD. Chỉ setup có admin và
APP_DB_PASSWORD của migration role. Không xóa volume/database cũ khi cutover. Xem [migration](migrations.md) trước khi nâng stack cũ.

## Model, simulator, auth

```powershell
docker compose run --rm download
docker compose run --rm trainer
docker compose restart scoring-worker
docker compose run --rm simulator
docker compose run --rm indexer
```

Bỏ download/trainer khi đã có dataset/artifact/checksum. Simulator nhận 202 rồi
polling terminal. ID/payload cũ lấy record cũ; dùng id-prefix mới cho lượt đo mới.
Latency client gồm HTTP/polling; không dùng latency trả 202 thay scoring latency.

Gemini lỗi không cản API/scoring; chỉ copilot đợi indexer. Dashboard đăng nhập
analyst/lead, mật khẩu từ .env. Đổi mật khẩu rồi chạy docker compose run --rm setup;
phiên cũ của user bị thu hồi. Cookie HttpOnly có CSRF/origin check.
SESSION_COOKIE_SECURE=true khi dùng HTTPS. API keys phục vụ automation.

```powershell
docker compose --profile monitoring up -d prometheus
```

Prometheus ở localhost:9090, scrape ingestion-api:8000/metrics và case-service:8000/metrics bằng internal bearer token.

## Recovery và backup

Outbox/Inbox bảo đảm commit trước ACK, retry hữu hạn. Kiểm tra scoring.dead, cases.dead, ingestion.dead hoặc copilot.dead và event ID trước replay. Scoring lỗi cuối tạo unscored; Gemini lỗi
cuối tạo brief failed. Replay không được âm thầm ghi đè kết quả terminal.

```powershell
uv run python scripts/smoke.py
uv run python scripts/check_briefs.py
uv run python deploy/backup.py
uv run python deploy/verify_backup.py artifacts/backups/<timestamp>/fraudtriage.dump
```

Backup snapshot database chung. verify_backup restore vào DB ngẫu nhiên riêng,
đọc transactions rồi xóa đúng bản kiểm tra. RabbitMQ, artifacts, .env cần backup
riêng. Không chạy down -v khi cần giữ dữ liệu.

Fault test có dừng broker/database/worker, chỉ chạy trên stack local cô lập:

```powershell
uv run python scripts/fault_check.py
```

Đây là kiểm chứng chức năng một máy, không phải chứng nhận HA/benchmark tải.
Báo cáo ở reports/, ảnh browser test ở artifacts/, không commit các dữ liệu này.
Brief kiểm tra schema/citation IDs chưa đủ chứng minh nội dung được nguồn hỗ trợ.
