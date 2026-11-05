# Migration và quyền dữ liệu

Alembic quản lý schema tại backend/migrations/versions/; cấu hình ở alembic.ini.
Kiến trúc đích theo [bản nhóm cung cấp](architecture.md): một PostgreSQL/database
fraudtriage, bốn schema và role tách quyền ghi.

| Schema | Role runtime | Bảng chính |
| --- | --- | --- |
| ingestion | ft_ingestion | transactions, outbox, inbox |
| scoring | ft_scoring | scoring_results, feature_history, outbox, inbox |
| cases | ft_cases | cases, case_audit, auth_*, outbox, inbox |
| copilot | ft_copilot | brief_jobs, knowledge_*, outbox, inbox |

Role runtime chỉ có quyền dữ liệu trên schema của mình, không có quyền DDL hoặc
quyền ghi schema khác. Search path cấu hình theo role tại database. Role migration
fraudtriage và admin chỉ truyền vào setup; không truyền vào container runtime.
Copilot có USAGE schema public để dùng type/functions pgvector, không có quyền
bảng public.

## Chạy migration

```powershell
docker compose run --rm setup
docker compose exec -T postgres psql -U admin -d fraudtriage -c "SELECT * FROM public.alembic_version"
```

Setup provision database/roles/extension, chạy upgrade head,
cấp quyền schema và seed user. Indexer chạy riêng; chỉ copilot phụ thuộc indexer.
Không chạy Alembic bằng role runtime vì không có quyền DDL xuyên schema.

Để tạo revision mới, dùng DATABASE_URL development của role migration từ root:

```powershell
$env:DATABASE_URL = "postgresql+psycopg://fraudtriage:<APP_DB_PASSWORD>@localhost:5432/fraudtriage"
uv run alembic revision --autogenerate -m "change case schema"
uv run alembic upgrade head
```

PostgreSQL Compose không mở port host mặc định. CLI local cần một URL truy cập
được từ host. Autogenerate đọc cả bốn schema; phải kiểm tra revision trước khi
chạy. Knowledge/pgvector và partial/expression indexes được quản lý SQL explicit,
không sinh tự động. Setup cấp lại quyền bảng/sequence sau mỗi lần nâng revision.

## Các revision

- `0001_core`: tạo bốn schema, bảng nghiệp vụ và Outbox/Inbox riêng cho từng service.
- `0002_case_audit`: tạo audit trong schema Cases.
- `0003_knowledge`: tạo kho playbook và chỉ mục pgvector trong schema Copilot.
- `0004_query_indexes`: tạo chỉ mục cho outbox, trạng thái giao dịch và bộ lọc case.
- `0005_auth`: tạo user, session và dữ liệu giới hạn đăng nhập trong schema Cases.
- `0006_feature_history`: lưu state JSON, phiên bản cập nhật và mốc thứ tự nguồn
  theo `account_token` trong schema Scoring; lịch sử tồn tại qua restart worker.
  Mốc thứ tự là `(trans_date_trans_time, transaction_id)`, so thời gian trước rồi
  ID theo thứ tự từ điển; cùng thời gian với ID lớn hơn vẫn hợp lệ. ID không là
  đặc trưng ML. Cần lưu đủ cả hai thành phần để kiểm tra khóa đến muộn.

Các revision tạo trực tiếp cấu trúc đích; không có bước gộp bảng vào public rồi
chuyển ngược về schema. Head trong mã nguồn là `0006`; đây không phải xác nhận
database đang chạy đã được migrate. Chạy setup trước khi bật worker dùng lịch sử.

Downgrade cũng phải dừng writer, drain outbox và backup; DDL downgrade có thể xóa
các bảng theo revision. Thử trên database development trước.

## Kiểm tra

```powershell
uv run pytest backend/tests/test_migrations.py -q
```

Mặc định dùng SQLite cho phần tương thích. Đặt TEST_MIGRATION_DATABASE_URL đến
PostgreSQL development để kiểm tra pgvector, schema, phân quyền, giao event giữa
các service và transactional DDL. Test tạo/xóa database tạm riêng; cần user có
quyền tạo database/role và extension vector. Không dùng credentials production.
