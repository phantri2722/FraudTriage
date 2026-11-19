# Monitoring và phản hồi sau deploy

## Người dùng sử dụng như thế nào?

Trong hồ sơ có brief hoàn tất, chuyên viên đã nhận việc có thể:

- Đánh giá brief hữu ích hay chưa, chọn lỗi và ghi nhận xét.
- Chấm từng nguồn: phù hợp trực tiếp, liên quan một phần hoặc không phù hợp. Có thể báo thiếu hướng dẫn.
- Đóng case với kết luận và tham chiếu bằng chứng. Kết luận được gửi cho người khác xác minh, chưa tính ngay vào chất lượng.

Lead mở **Monitoring & Đánh giá → Duyệt kết luận** để xem bằng chứng và chấp nhận, yêu cầu làm rõ hoặc từ chối. Không tự duyệt kết luận của mình. Nếu Lead là người đóng case thì cần một Lead khác xác minh; có thể để Analyst điều tra và đóng, Lead kiểm tra lại.

Nếu có bằng chứng mới sau khi đóng case, mở **Bổ sung bằng chứng / điều chỉnh kết luận**. Kết luận mới chờ duyệt; kết luận đã được xác minh trước đó vẫn được dùng đến khi bản mới được chấp nhận. Kết luận trong hồ sơ gốc và score không bị ghi đè.

Tab **Kiểm định Low** chứa mẫu Low được lấy ngẫu nhiên. Nhận kiểm định, đối chiếu dữ kiện và gửi kết luận có bằng chứng. Không mở case điều tra hoặc thay risk của các giao dịch này.

## Dashboard có gì?

- **Fraud:** số giao dịch, số nhãn đã xác minh, cảnh báo đúng/sai, fraud trong mẫu Low, phân tổ theo model/routing version.
- **Retrieval & Brief:** brief hữu ích, nguồn phù hợp, loại lỗi và hướng dẫn bị thiếu; kết quả judge nếu đã chạy.
- **Vận hành:** unscored, brief failed, scoring/brief p95, outbox Cases và token đã ghi nhận.
- **Duyệt kết luận**, **Kiểm định Low**, **Phản hồi:** danh sách thao tác và lịch sử, có phân trang.

Bộ lọc 7/30/90 ngày áp dụng cho báo cáo tổng hợp theo thời điểm Cases nhận kết quả scoring. Danh sách thao tác hiển thị toàn bộ thời gian và có ghi chú riêng. Nhãn đến muộn sẽ cập nhật lại các báo cáo còn trong cửa sổ. Thời gian lưu UTC, hiển thị giờ Việt Nam.

Tỷ lệ luôn đi cùng số mẫu. Không có nhãn thì hiện “chưa có đánh giá”. `inconclusive` không tính là hợp lệ. Chưa công bố recall toàn hệ thống, PR-AUC hoặc retrieval recall khi chưa có tập nhãn đại diện/gold đủ tốt. Tỷ lệ nguồn phù hợp hiện tính trên các lượt chấm; chưa phải Precision@6 đầy đủ. Không dùng click làm nhãn đúng/sai.

## Cấu trúc triển khai đơn giản

Dùng PostgreSQL, Cases API, dashboard và Prometheus hiện có. Không thêm database, dịch vụ tìm kiếm, Grafana, Alertmanager hoặc exporter riêng.

Migration `0007` thêm sáu bảng thuộc schema Cases: snapshot scoring, snapshot brief, feedback, đề xuất/xác minh nhãn, lượt kiểm định Low và báo cáo tổng hợp. Cases nhận snapshot từ sự kiện hiện tại; không đọc/ghi chéo schema. Feedback giữ grade từng chunk trong JSON, không cần bảng con.

`app.monitoring.worker` là một process nhỏ được giám sát bởi `app.run` trong container Cases, tổng hợp mỗi 5 phút. API đọc báo cáo đã tổng hợp; `/metrics` cũng đọc cache, không tính lại toàn bộ dữ liệu khi scrape. Lead có thể bấm **Tổng hợp ngay** sau khi cần xem kết quả mới.

Mỗi phản hồi gắn với đúng brief job/index/chunk đã phục vụ. Cập nhật tạo bản mới; chỉ bản hiện hành của mỗi người trên mỗi brief được tính. Snapshot của brief cũ vẫn được giữ khi sinh lại. Nhận xét người dùng không được đưa ngược vào system prompt hoặc tự dùng để train.

## Bật trên môi trường deploy

Build image mới, chạy setup để migration và cấp quyền cho bảng mới, rồi cập nhật runtime theo quy trình deploy của môi trường. Với Docker local đã có artifact/index tương thích:

```powershell
docker compose build
docker compose run --rm setup
docker compose up -d --no-deps ingestion-api scoring-worker case-service copilot-worker dashboard
docker compose --profile monitoring up -d prometheus
```

Không cần train lại chỉ vì thêm monitoring. Cần kiểm tra artifact, feature version, embedding và playbook của stack hiện tại trước khi thay image, theo `docs/operations.md`. Không tự thay `.env`, chạy indexer hoặc thay model trong luồng monitoring.

Chỉ giao dịch mới được chiếu sang monitoring mặc định. Nếu muốn đưa các case cũ vào dashboard:

```powershell
docker compose exec -T case-service python scripts/backfill_monitoring.py
docker compose exec -T case-service python -c "from app.core.config import settings; from app.core.db import database; from app.monitoring.service import refresh_reports; refresh_reports(database(settings().database_url)[1])"
```

Backfill chạy lại được, không sửa case/score. Outcome cũ được đưa vào trạng thái chờ; phải bổ sung bằng chứng trước khi duyệt. Low lịch sử không có trong schema Cases nên không backfill được bằng công cụ này. Dữ liệu backfill cần đọc cùng giới hạn này khi so sánh chất lượng.

## Cấu hình

| Biến | Mặc định | Ý nghĩa |
| --- | --- | --- |
| `MONITORING_LOW_SAMPLE_RATE` | `0.01` | Xác suất chọn một giao dịch Low mới |
| `MONITORING_INTERVAL_SECONDS` | `300` | Khoảng tổng hợp báo cáo |
| `MONITORING_TOKEN_PRICES` | `{}` | JSON ánh xạ tên model sang `[giá input, giá output]`, USD/triệu token |
| `MONITORING_PRICE_VERSION` | `unconfigured` | Nhãn phiên bản bảng giá tự cấu hình |

MVP lấy mẫu Bernoulli, lưu xác suất chọn, chưa đặt trần số mẫu/ngày để giữ thiết kế lấy mẫu đơn giản. Chọn rate phù hợp khả năng kiểm định; 1% là cấu hình thử ban đầu. Chưa tự dùng trọng số để ước lượng recall vì còn thiếu điều kiện về nhãn và mẫu không hoàn thành.

Không có giá thì dashboard không bịa chi phí bằng 0. Chi phí có cấu hình chỉ là ước tính trên generation/rerank có usage: chưa gồm embedding, judge, cache discount, lỗi không có usage và các lần retry không lưu được. Thay giá sẽ tính lại ước tính của cửa sổ hiện tại theo bảng giá mới; đây không phải sổ kế toán lịch sử.

## Đánh giá tự động bằng judge

Phản hồi và báo cáo chạy tự động, không cần LLM judge. Chấm LLM là công cụ bổ sung, không tự bật gọi provider trả phí.

Export tối đa 20 brief trong ngày UTC đã hoàn tất gần nhất, không sinh lại brief:

```powershell
docker compose exec -T case-service python scripts/evaluate_production.py --output /tmp/production-evaluation.json
```

Trên môi trường có nhóm dependency `evaluation` và kết nối DB bằng role Cases, thêm `--judge`:

```powershell
uv run --group evaluation python scripts/evaluate_production.py --judge --output reports/production-evaluation.json
```

`DATABASE_URL` phải trỏ tới DB Cases của môi trường cần đánh giá; không dùng URL mặc định hoặc credential migration để tiện truy cập. Có thể đưa lệnh này vào lịch vận hành hằng ngày sau khi cấu hình provider và ngân sách. `--resume` chỉ dùng lại khi cửa sổ, tập snapshot và judge identity khớp. Dùng `--end` có timezone để cố định cửa sổ nếu chạy lại sau ngày khác.

Lần chấm dùng prompt/evidence/response/context đã lưu; không đưa outcome/feedback vào judge. Brief cũ thiếu capture được báo lỗi, không tự dựng lại. Lỗi chấm không thành điểm 0. Dashboard hiển thị kết quả judge riêng, nêu số mẫu, judge và thời điểm; không tự gộp vào điểm người dùng.

## Xử lý cảnh báo

Prometheus nạp `deploy/monitoring-alerts.yml`. Xem tại `http://localhost:9090/alerts`; chưa cấu hình gửi email/chat tự động.

- Endpoint metrics mất kết nối: xem container/API và DB.
- Outbox tồn lâu: xem publisher, RabbitMQ và `deploy/queue_status.py`; không replay trùng tùy tiện.
- Báo cáo chất lượng cũ: xem log `case-service`, lỗi DB và process tổng hợp.
- Scoring p95 cao: kiểm tra lưu lượng gần đây, backlog, worker và DB. Metric chất lượng là cửa sổ bảy ngày, không thay phép đo SLO theo phút.

Giữ healthcheck worker/broker và công cụ queue hiện có. Bản đơn giản chưa có HTTP throughput/error histogram riêng, drift detector, cảnh báo tự động về giảm chất lượng, hệ thống retrain hoặc tự động rollback. Các phần này chỉ nên thêm khi có baseline và nhu cầu thực tế.

Trước khi dùng dữ liệu khách hàng thật, chốt quyền đọc, retention và vị trí lưu bằng chứng. Không tự xóa feedback/snapshot; backup DB hiện tại đã bao gồm các bảng mới. Thư mục báo cáo có thể chứa prompt và dữ kiện, chỉ lưu nơi được phép.

## Kiểm tra

Backend kiểm tra quyền, CSRF, snapshot sai, gửi trùng, revision, kiểm định Low, self-approval, nhãn đến muộn và mẫu số. Migration được kiểm tra cả SQLite và PostgreSQL; PostgreSQL có kiểm tra retry feedback đồng thời bằng role Cases. Frontend có test dashboard, gửi/sửa feedback và mobile với API mô phỏng; không gọi provider.

```powershell
uv run ruff check .
uv run pytest -q
cd frontend
npm run build
npx playwright test tests/monitoring.spec.js
```

Playwright cần dashboard chạy đúng source mới; đặt `DASHBOARD_URL` nếu dùng cổng khác. Không dùng test giao diện có API mô phỏng để kết luận chất lượng fraud/RAG ngoài thực tế.
