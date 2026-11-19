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

Hợp đồng code mới yêu cầu context tài khoản/merchant/city và nhân khẩu học đầy đủ;
xem [các trường bắt buộc và payload mẫu](../contracts/README.md#required-transaction-context).
Giữ bí danh account ổn định trong cùng lịch sử, không gửi số thẻ gốc. Scoring lưu
lịch sử theo account với khóa `(trans_date_trans_time, transaction_id)`, so thời
gian trước rồi ID theo thứ tự từ điển. Cùng thời gian với ID lớn hơn mốc đã lưu
được chấm; khóa nhỏ hơn hoặc bằng mốc thành `unscored` (ngoại lệ, không Low),
không cập nhật lịch sử. Retry đúng ID/payload vẫn lấy kết quả cũ; giữ nguyên ID nguồn
khi retry. `transaction_id` chỉ phục vụ thứ tự/chống trùng, không là đặc trưng ML.
Dashboard tạo account giả mới cho mỗi lượt gửi, dùng chung account trong lượt và
tăng thời gian từng giao dịch; gửi lại form không đụng lịch sử lượt trước.
Smoke/fault check dùng account giả riêng để các lần chạy không xung đột thời gian.

Code ML mới dùng một CatBoost, 59 đặc trưng nhân quả, toàn bộ nguồn train chia
80/20 theo thời gian và toàn bộ test. Cần artifact/checksum tương thích khi chạy
code mới; artifact ba đặc trưng cũ không thay thế được. Đây là hướng dẫn cho thay
đổi mã nguồn, không xác nhận stack đang chạy đã được nâng cấp hoặc có số đo mới.

OpenAI lỗi không cản API/scoring; chỉ copilot đợi indexer. Dashboard đăng nhập
analyst/lead, mật khẩu từ .env. Đổi mật khẩu rồi chạy docker compose run --rm setup;
phiên cũ của user bị thu hồi. Cookie HttpOnly có CSRF/origin check.
SESSION_COOKIE_SECURE=true khi dùng HTTPS. API keys phục vụ automation.

```powershell
docker compose --profile monitoring up -d prometheus
```

Prometheus ở localhost:9090, scrape ingestion-api:8000/metrics và case-service:8000/metrics bằng internal bearer token.

## Recovery và backup

Outbox/Inbox bảo đảm commit trước ACK, retry hữu hạn. Kiểm tra scoring.dead, cases.dead, ingestion.dead hoặc copilot.dead và event ID trước replay. Scoring lỗi cuối tạo unscored; OpenAI lỗi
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

Copilot sinh Brief một lần, sau đó sửa tối đa ba lần nếu sai schema hoặc nguồn
tham chiếu. Mỗi lần sửa nhận lại bản trả lời trước và lý do bị từ chối. Log worker
ghi job ID, lần thử và trường gây lỗi; bản ghi Brief giữ lý do, lịch sử lỗi và usage.
Lỗi dịch vụ AI tiếp tục dùng retry có backoff của broker.
Nếu vẫn thất bại, chi tiết hồ sơ hiển thị lý do và nút **Tạo lại Brief** cho
analyst/lead. Thao tác gửi một sự kiện mới với evidence gốc, ghi audit và chuyển
Brief về pending; yêu cầu trùng hoặc phiên bản hồ sơ cũ bị từ chối.
