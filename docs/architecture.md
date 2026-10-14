# Kiến trúc FraudTriage

## 1. Quyết định kiến trúc

FraudTriage dùng **Modular Monolith**, chia module theo chức năng. Trong mỗi module,
luồng xử lý là **Router → Service → Repository**. Một worker riêng tạo Case Brief và
Investigation Checklist bất đồng bộ. Training và evaluation chạy offline.

Thiết kế dành cho nhóm 4 người, ưu tiên tích hợp sớm, kiểm thử được và demo trên
một máy. Backend và worker dùng chung source; module giao tiếp bằng lời gọi Python.
Frontend, backend và ML nằm trong một monorepo.

## 2. Các thành phần

```mermaid
flowchart LR
    S[Simulator] --> API[FastAPI Backend]
    UI[React Dashboard] --> API
    API --> T[Transactions: validation, features, scoring, routing]
    API --> C[Cases: review, escalation, decisions]
    API --> B[Copilot: brief status and results]
    T --> ML[Versioned model artifact]
    T --> DB[(PostgreSQL)]
    C --> DB
    B --> DB
    DB --> W[Brief worker: durable jobs]
    W --> R[Hybrid search: BM25 + vector + RRF]
    R --> LLM[LLM: grounded brief]
    W --> DB
    TRAIN[Offline training and evaluation] --> ML
```

| Thành phần | Công nghệ | Trách nhiệm |
| --- | --- | --- |
| Backend | FastAPI, Pydantic | API, validation, scoring, routing, workflow |
| Database | PostgreSQL, SQLAlchemy, Alembic | Lưu dữ liệu, migration, durable jobs |
| Frontend | React, TypeScript, Vite | Dashboard, queue, hồ sơ và thao tác analyst |
| ML | scikit-learn, pandas | Baseline, mô hình thứ hai, features, evaluation |
| Copilot worker | Python, dùng chung package backend | Retrieval, LLM, grounding, retry |
| Retrieval | Hybrid search: BM25 + vector similarity, hợp nhất bằng RRF | Truy xuất playbook theo từ khóa và ngữ nghĩa, giữ nguồn từng đoạn |
| Demo | Docker Compose | Chạy các thành phần cùng nhau |

Đây là kiến trúc đích. Setup ban đầu chỉ tạo uv workspace, package backend, package ML
và API liveness `/health`. Database, worker, frontend và các module nghiệp vụ sẽ được
triển khai theo từng mốc; `/health` chưa chứng minh database hay model sẵn sàng.

## 3. Tổ chức source

```text
FraudTriage/
├── pyproject.toml                 # uv workspace và công cụ phát triển
├── uv.lock                        # Lockfile chung, commit vào Git
├── .python-version                # Python 3.12
├── backend/
│   ├── pyproject.toml
│   ├── app/
│   │   ├── main.py
│   │   ├── worker.py
│   │   ├── core/                 # Config, database, security, logging
│   │   ├── auth/
│   │   ├── transactions/
│   │   ├── cases/
│   │   ├── copilot/
│   │   └── monitoring/
│   ├── migrations/
│   └── tests/
├── frontend/
├── ml/
│   ├── pyproject.toml
│   ├── fraud_ml/                  # Features/pipeline/predictor dùng chung
│   ├── train.py
│   ├── evaluate.py
│   ├── select_thresholds.py
│   ├── notebooks/
│   └── tests/
├── simulator/
├── knowledge/playbook/
├── configs/                      # Training, routing, retrieval, prompts có phiên bản
├── datasets/                     # Không commit dữ liệu lớn
├── artifacts/                    # Model, preprocessing, metadata
├── reports/
├── deploy/
├── docs/
├── compose.yaml
└── .github/workflows/ci.yml
```

Cây trên là cấu trúc đích; chỉ tạo file/module khi có chức năng để triển khai.

Một module thông thường gồm:

```text
cases/
├── router.py          # HTTP, dependency xác thực, request/response
├── schemas.py         # Pydantic schemas
├── models.py          # SQLAlchemy models
├── service.py         # Quy tắc nghiệp vụ, điều phối transaction
└── repository.py      # Truy vấn database; không tự commit
```

Service điều phối commit/rollback qua session hoặc unit of work dùng chung. Module
khác gọi service công khai, không tự sửa bảng hoặc import ORM nội bộ của module.
`core` chỉ chứa hạ tầng dùng chung, không chứa logic routing hoặc workflow.
Không bắt buộc tạo interface cho mọi class; tách client bên ngoài để có thể thay thế
và giả lập lỗi khi kiểm thử. Khi module lớn, tách file theo use case.

## 4. Phạm vi module

Ở đây, **sở hữu** nghĩa là module chịu trách nhiệm chính về dữ liệu và quy tắc của
chức năng đó. Module khác muốn sử dụng hoặc thay đổi dữ liệu phải gọi qua service
công khai của module sở hữu.

| Module | Vai trò | Công việc cụ thể | Ví dụ trong hệ thống |
| --- | --- | --- | --- |
| `auth` | **Xác định ai đang sử dụng hệ thống và được làm gì.** | Quản lý tài khoản, kiểm tra đăng nhập, cung cấp thông tin người dùng hiện tại và vai trò Analyst/Risk Lead. Cung cấp kiểm tra quyền cho API; service nghiệp vụ vẫn kiểm tra quyền trên hồ sơ/thao tác cụ thể. | Khi một analyst gửi yêu cầu đóng case, hệ thống xác minh người đó đã đăng nhập; module `cases` tiếp tục kiểm tra người đó có quyền đóng hồ sơ và hồ sơ có thể đóng hay không. |
| `transactions` | **Tiếp nhận giao dịch và xác định mức ưu tiên xem xét.** | Kiểm tra dữ liệu hợp lệ; tránh xử lý lại cùng giao dịch; lấy lịch sử đúng thời điểm; gọi `fraud_ml` để tính features và score; áp dụng ngưỡng Low/Medium/High. Lưu kết quả, gọi `cases` để tạo hồ sơ nếu cần và gọi `copilot` để tạo job brief. | Simulator gửi một giao dịch: module kiểm tra số tiền/thời gian, lấy lịch sử trước đó, gọi model rồi phân luồng. Nếu inference lỗi, ghi `unscored` và đưa vào xử lý ngoại lệ, không coi là Low Risk. |
| `cases` | **Quản lý công việc điều tra của chuyên viên.** | Quản lý hàng đợi hồ sơ, mức ưu tiên và người phụ trách; hiển thị dữ liệu hồ sơ; lưu ghi chú, yêu cầu điều tra thêm, chuyển cấp và quyết định đóng case. Kiểm tra chuyển trạng thái hợp lệ, ghi ai đã làm gì, lúc nào và vì sao. | Analyst nhận một case High Risk, bổ sung nhận định rồi chuyển cấp cho Risk Lead. Mỗi thao tác được lưu để xem lại; AI không tự đóng case. |
| `copilot` | **Chuẩn bị bản tóm tắt và gợi ý kiểm tra có nguồn cho analyst.** | Quản lý job tạo brief; chọn dữ liệu được phép gửi LLM; truy xuất playbook bằng BM25 + vector và hợp nhất RRF; tạo brief/checklist; kiểm tra số liệu và nguồn trích dẫn; lưu kết quả, xử lý timeout/retry. | Khi case được tạo, worker lấy các tín hiệu đã có, tìm hướng dẫn phù hợp trong playbook và tạo checklist kèm nguồn. Nếu LLM lỗi, case và kết quả scoring vẫn còn để analyst xử lý. |
| `monitoring` | **Theo dõi hệ thống có hoạt động ổn định và tạo ra khối lượng công việc phù hợp không.** | Tổng hợp số giao dịch lỗi, phân bố score/risk, thời gian xử lý, lỗi ML/LLM, số case chờ và tuổi case. Theo dõi thay đổi phân bố dữ liệu. Phần evaluation có quyền riêng đối chiếu prediction với nhãn thật đến trễ để đo chất lượng mô hình. | Dashboard cho biết hàng đợi đang tăng, p95 scoring vượt mục tiêu hoặc tỷ lệ dữ liệu thiếu tăng. Khi nhãn thật có sẵn, evaluation tính precision/recall; không đưa nhãn vào scoring hay brief. |
| `fraud_ml` | **Cung cấp bộ xử lý features và model dùng chung cho training và chạy thực tế.** | Định nghĩa và tính features từ input/history được cung cấp; xây preprocessing pipeline; load artifact, kiểm tra feature schema và tạo score. Không tự lấy lịch sử từ database hoặc quyết định tạo case. Các script training/evaluation nằm bên ngoài package này trong `ml/`. | Cùng một hàm tính số giao dịch trước đó trong một khoảng thời gian được dùng khi huấn luyện và khi backend xử lý giao dịch, giúp tránh hai bên tính features khác nhau. |

**Phân biệt `transactions` và `fraud_ml`:** `transactions` điều phối toàn bộ quá
trình xử lý một giao dịch trong ứng dụng, bao gồm database, chống trùng và routing.
`fraud_ml` là package tính toán được `transactions` gọi để tạo features/score; nó
không biết người dùng, hồ sơ điều tra hoặc API.

**Phân biệt `cases` và `copilot`:** `cases` quản lý công việc và quyết định của con
người; `copilot` bổ sung thông tin hỗ trợ đọc hồ sơ. Brief không thay đổi score,
mức ưu tiên hay quyết định xử lý của chuyên viên.

### 4.1. Quy ước file trong module backend

| File | Trách nhiệm | Ranh giới |
| --- | --- | --- |
| `router.py` | Khai báo endpoint, nhận dependency xác thực/session, gọi service và trả HTTP response | Không trực tiếp tính score, chuyển trạng thái case hoặc viết truy vấn |
| `schemas.py` | Định nghĩa request/response, kiểu dữ liệu và validation cấu trúc bằng Pydantic | Không chứa ORM hoặc truy vấn database; không để lộ trường nội bộ qua response |
| `models.py` | Định nghĩa bảng SQLAlchemy, quan hệ, index và unique constraints | Thay schema qua Alembic; không chứa HTTP/LLM calls |
| `service.py` | Thực hiện use case, kiểm tra quy tắc nghiệp vụ, điều phối repository/client và transaction | Chỉ tầng điều phối ngoài cùng commit/rollback; service được gọi bên trong không tự commit |
| `repository.py` | Truy vấn, lọc, phân trang, thêm/cập nhật dữ liệu của module; có thể flush khi cần | Không tự commit hoặc cập nhật bảng thuộc module khác |

Các file dưới đây là **dự kiến**, không yêu cầu tạo đủ ngay từ đầu. Logic ít có thể
nằm trong `service.py`; chỉ tách file khi có trách nhiệm rõ ràng hoặc cần kiểm thử riêng.

### 4.2. File dự kiến theo từng module

| Module / thư mục | File dự kiến | Nhiệm vụ cụ thể |
| --- | --- | --- |
| `auth` | `router.py`, `schemas.py` | Endpoint đăng nhập, thông tin người dùng hiện tại; schema credentials, token và user response |
| `auth` | `models.py`, `repository.py` | Lưu và truy vấn user, password hash, vai trò, trạng thái tài khoản; không lưu mật khẩu dạng rõ |
| `auth` | `service.py`, `dependencies.py` | Xác minh đăng nhập; lấy current user; kiểm tra Analyst/Risk Lead và quyền theo từng thao tác; gọi tiện ích hash/token từ `core/security.py` |
| `transactions` | `router.py`, `schemas.py` | Tiếp nhận giao dịch, xem kết quả processing/scoring; schema đầu vào không chứa ground truth và từ chối trường ngoài contract |
| `transactions` | `models.py`, `repository.py` | Lưu transaction, input fingerprint, trạng thái, feature snapshot và scoring record; unique transaction ID, truy vấn lịch sử theo tài khoản/thời gian |
| `transactions` | `service.py` | Điều phối validation → kiểm tra trùng → lấy history → features → inference → routing; gọi service cases/copilot để lưu case/job trong cùng transaction |
| `transactions` | `validation.py`, `idempotency.py` | Kiểm tra ràng buộc nghiệp vụ, dữ liệu thiếu/sai và thời gian; chuẩn hóa payload/fingerprint, phân biệt retry cùng payload với xung đột ID |
| `transactions` | `history.py` | Đọc/cập nhật history với giới hạn thời điểm dữ liệu sẵn có, quản lý thứ tự và đồng bộ theo tài khoản; cung cấp history cho `fraud_ml` |
| `transactions` | `scoring.py`, `routing.py` | Load/cache predictor, kiểm tra artifact/feature schema tương thích và chuẩn hóa lỗi inference; áp dụng ngưỡng Low/Medium/High có phiên bản |
| `cases` | `router.py`, `schemas.py` | API queue, chi tiết case, phân công, nhận định, chuyển cấp và đóng case; validate payload quyết định của analyst |
| `cases` | `models.py`, `repository.py` | Lưu case, assignee, notes, quyết định và audit events; truy vấn queue theo risk/score/trạng thái, phân trang và lịch sử xử lý |
| `cases` | `service.py`, `workflow.py` | Tạo case, kiểm tra quyền/trạng thái, điều phối thao tác; xác định các chuyển trạng thái hợp lệ và yêu cầu lý do/người quyết định |
| `cases` | `audit.py` | Ghi actor, action, timestamp, lý do và thay đổi trạng thái cùng transaction nghiệp vụ; analyst decision được lưu riêng với ground truth |
| `copilot` | `router.py`, `schemas.py` | API trạng thái/kết quả brief và yêu cầu retry có phân quyền; schema brief/checklist, factual evidence và citations |
| `copilot` | `models.py`, `repository.py` | Lưu durable jobs, brief versions, evidence/citation metadata; claim job nguyên tử, lease, số lần retry và lưu kết quả idempotent |
| `copilot` | `service.py`, `jobs.py` | Tạo job, điều phối tạo brief và lưu kết quả; xử lý lease, timeout, retry/backoff và job thất bại; không giữ transaction mở khi gọi LLM |
| `copilot` | `evidence.py` | Chuẩn bị snapshot giao dịch, score và tín hiệu đã có căn cứ; che định danh, loại ground truth và giới hạn payload gửi ra ngoài |
| `copilot` | `indexing.py` | Chia playbook thành chunks có ID/section/version; tạo BM25 index và document embeddings từ cùng tập chunks, lưu index manifest |
| `copilot` | `retrieval.py` | Tạo query từ evidence, tìm BM25 và vector candidates, hợp nhất bằng RRF, loại trùng và chọn Top-K; ghi metadata và chế độ degraded |
| `copilot` | `embedding_client.py`, `llm_client.py` | Adapter gọi embedding model/provider và LLM; quản lý timeout, response format và lỗi; không ghi log secrets/payload nhạy cảm |
| `copilot` | `grounding.py` | Kiểm tra schema output, citation IDs, số liệu đối chiếu evidence và các kết luận ngoài phạm vi; lưu giới hạn kiểm tra, không coi validation tự động là bảo đảm mọi nhận định đúng |
| `monitoring` | `router.py`, `schemas.py`, `service.py` | API tổng hợp sức khỏe vận hành, chất lượng dữ liệu, phân bố score/routing, workload và latency; giới hạn quyền xem metrics |
| `monitoring` | `metrics.py`, `repository.py` | Thu thập counters/timers và đọc các thống kê đã được module sở hữu cho phép cung cấp; truy vấn qua giao diện công khai/read model, không tự sửa dữ liệu module khác |
| `monitoring` | `drift.py` | So sánh phân bố features/scores với reference có phiên bản, tạo tín hiệu cần đánh giá; drift không tự chứng minh chất lượng ML suy giảm |
| `monitoring` | `evaluation.py`, `labels.py` | Join ground truth đến trễ với prediction để tính chất lượng; phần đọc/ghi nhãn chạy trong evaluation process có quyền riêng, không đăng ký endpoint nhãn hoặc load label store vào API/brief worker |
| `core` | `config.py`, `database.py` | Đọc settings từ environment, kiểm tra cấu hình; tạo engine/session và cung cấp lifecycle database, không chứa nghiệp vụ |
| `core` | `security.py`, `logging.py` | Hash password, tạo/xác minh token và tiện ích bảo mật; structured logs, correlation ID, masking; quyền nghiệp vụ cụ thể nằm trong auth/service |
| Entry points | `main.py`, `worker.py` | Khởi tạo API/register routers/load model và giải phóng tài nguyên; khởi tạo worker loop, nhận job, graceful shutdown và thu hồi lease |

### 4.3. ML, simulator và frontend

| Thư mục | File dự kiến | Nhiệm vụ cụ thể |
| --- | --- | --- |
| `ml/fraud_ml` | `features.py` | Định nghĩa feature schema và phép tính features từ giao dịch/history được cung cấp; không truy vấn database hoặc đọc nhãn |
| `ml/fraud_ml` | `pipeline.py` | Xây preprocessing/model pipeline; training fit trên train, inference chỉ transform/predict |
| `ml/fraud_ml` | `predictor.py` | Load artifact tin cậy, kiểm tra metadata/schema, xuất score và model version; dùng chung cho offline evaluation và backend |
| `ml` | `prepare.py`, `split.py` | Kiểm tra dataset, tách input/label, tạo temporal splits và manifest đúng protocol chung |
| `ml` | `rule_baseline.py`, `train.py` | Chạy rule baseline và huấn luyện baseline ML/model thứ hai, xuất artifact cùng metadata |
| `ml` | `select_thresholds.py`, `evaluate.py` | Chọn ngưỡng trên validation; báo cáo classification, Top1%, routing workload và false positives trên test |
| `ml` | `evaluate_retrieval.py`, `evaluate_briefs.py` | Đánh giá BM25/vector/hybrid trên tập truy vấn gán nguồn; kiểm tra grounding và rubric hữu ích của brief; ghi phiên bản dữ liệu/config đánh giá |
| `simulator` | `replay.py`, `faults.py`, `delayed_labels.py` | Replay theo thời gian/tốc độ chỉ định; tiêm lỗi dữ liệu/dịch vụ; chuyển nhãn trễ tới evaluation store qua luồng riêng, không gửi nhãn vào scoring |
| `frontend/src/api` | `client.ts`, `transactions.ts`, `cases.ts`, `briefs.ts`, `monitoring.ts` | HTTP client chung và hàm gọi API theo chức năng; xử lý auth/error, không chứa ngưỡng routing hoặc kết luận ML |
| `frontend/src/pages` | `LoginPage.tsx`, `DashboardPage.tsx`, `CaseDetailPage.tsx`, `MonitoringPage.tsx` | Đăng nhập, queue/filter, hồ sơ và quyết định analyst, hiển thị brief/citations/trạng thái lỗi, dashboard metrics |
| `frontend/src/components` | `RiskBadge.tsx`, `CaseTable.tsx`, `BriefPanel.tsx`, `DecisionForm.tsx` | UI tái sử dụng; trình bày score đúng ý nghĩa, hiển thị nguồn và thu thập quyết định có lý do |

Các script retrieval/brief evaluation có thể dùng dependency group riêng khi triển khai,
để package `fraud_ml` dùng cho inference không bắt buộc cài SDK của LLM hoặc notebook.

### 4.4. File cấu hình và kiểm thử

| Vị trí | File dự kiến | Mục đích |
| --- | --- | --- |
| `configs` | `training.yaml`, `routing_v1.yaml`, `retrieval_v1.yaml`, `prompts/brief_v1.txt` | Tham số train, ngưỡng validation, tham số hybrid search và prompt có phiên bản; không lưu secrets |
| `knowledge/playbook` | Tài liệu nguồn, `manifest.json` | Playbook chung được thống nhất, source IDs, phiên bản và checksum phục vụ indexing/truy vết |
| `backend/tests` | `test_transactions.py`, `test_cases.py`, `test_copilot.py` | Kiểm tra nghiệp vụ, quyền, routing, human oversight, citations và idempotency |
| `backend/tests` | `test_failures.py`, `test_worker_recovery.py` | Validation/inference errors, LLM timeout, retry và khôi phục job khi worker dừng |
| `ml/tests` | `test_temporal_features.py`, `test_feature_parity.py`, `test_split_protocol.py` | Chặn future leakage, so sánh features offline/online và xác minh ranh giới split |
| `migrations` | Alembic revisions | Thay đổi schema có lịch sử và kiểm soát; nằm trong `backend/migrations/` |
| Root / CI | `compose.yaml`, `.env.example`, `.github/workflows/ci.yml` | Chạy demo, mô tả biến môi trường và chạy lint/kiểm thử đã có bằng lockfile |

## 5. Luồng giao dịch và xử lý lỗi

1. Simulator gửi payload scoring không chứa `is_fraud`. Nhãn được giữ ở luồng
   evaluation riêng, có thể phát trễ.
2. API kiểm tra quyền, schema, kiểu dữ liệu, giá trị thiếu và ràng buộc nghiệp vụ.
3. Kiểm tra transaction ID/idempotency. Gửi lại cùng payload trả kết quả đã có;
   cùng ID nhưng khác payload bị từ chối. Không tăng history hoặc tạo case hai lần.
4. Tính features chỉ từ dữ liệu sẵn có trước thời điểm dự đoán; gọi model đã load
   sẵn trong tiến trình, áp dụng routing config đã chọn trên validation.
5. Lưu transaction, feature snapshot/version, score, model/config version và routing.
   Medium/High tạo case và brief job trong cùng database transaction.
6. Trả kết quả mà không chờ retrieval hoặc LLM.
7. Worker claim job, lấy evidence tối thiểu cần thiết, hybrid search trên playbook
   bằng BM25 và vector similarity, hợp nhất bằng RRF, tạo brief, kiểm tra grounding
   và lưu kết quả kèm nguồn. Dashboard đọc trạng thái/kết quả qua API.

Validation lỗi phải được ghi nhận có giới hạn dữ liệu nhạy cảm và phản hồi rõ ràng.
Inference lỗi đưa vào trạng thái unscored và luồng xử lý ngoại lệ/manual fallback.
Nếu database chưa lưu thành công, API trả lỗi; không thông báo đã tiếp nhận bền vững.

| Trục trạng thái | Giá trị dự kiến |
| --- | --- |
| Processing | `invalid`, `unscored`, `scored` |
| Risk | `null`, `low`, `medium`, `high` |
| Case | `open`, `investigating`, `escalated`, `closed` |
| Brief job | `pending`, `running`, `ready`, `failed` |

`invalid`/`unscored` có risk bằng `null`; không dùng score 0 để biểu diễn lỗi.
Đóng case yêu cầu thao tác người dùng được xác thực và có quyền. ML/LLM không được
tự chặn giao dịch, khóa tài khoản hoặc quyết định kết quả điều tra.

### Hybrid search cho playbook

Luồng retrieval được thực hiện trong worker, ngoài luồng scoring:

```text
Evidence đã tối thiểu hóa → Search query
                            ├── BM25 → Top-N lexical candidates
                            └── Query embedding → Top-N vector candidates
                                      ↓
                         RRF fusion theo chunk ID → Top-K evidence
                                      ↓
                           LLM → Grounding validation → Brief
```

- Chia playbook theo mục/đoạn, giữ `document_id`, `chunk_id`, tiêu đề, section và
  `playbook_version`. Hai nhánh tìm kiếm dùng cùng tập chunks và cùng phiên bản.
- BM25 tìm từ khóa và thuật ngữ nghiệp vụ; vector similarity tìm nội dung gần nghĩa.
  Chọn embedding model hỗ trợ ngôn ngữ của playbook và truy vấn, dùng cùng model cho
  query và document, ghi lại model/version trong metadata của index.
- Hợp nhất bằng Reciprocal Rank Fusion (RRF): với mỗi chunk, cộng
  `1 / (rank_constant + rank)` trên các danh sách có chứa chunk đó, rank bắt đầu từ 1.
  Không cộng trực tiếp BM25 score với cosine similarity vì chúng khác thang đo.
- Loại trùng theo chunk ID, chỉ lấy Top-K trong giới hạn context. Version hóa
  tokenizer/chunking, embedding model, Top-N, Top-K và RRF rank constant trong
  `configs/retrieval_v1.yaml` khi triển khai. Chọn tham số trên tập truy vấn development.
- Với playbook nhỏ, BM25 và exact vector search có thể chạy trong bộ nhớ worker;
  lưu index tại `knowledge/index/` (đã gitignore). Chưa cần thêm search service.
  Đây là lựa chọn triển khai ban đầu; embedding provider sẽ được chốt khi tích hợp.
- Brief lưu chunk IDs, nội dung nguồn hoặc snapshot tham chiếu bất biến, thứ hạng
  từng nhánh, RRF score và retrieval/index version. Điểm retrieval không phải bằng
  chứng xác nhận gian lận, cũng không thay thế kiểm tra grounding.
- Nếu một nhánh lỗi, ghi nhận chế độ degraded và có thể dùng nhánh còn lại theo
  policy đã cấu hình. Nếu không có nguồn phù hợp, trả trạng thái thiếu căn cứ;
  không tạo hướng dẫn điều tra như thể có nguồn. Không ảnh hưởng scoring/routing.
- Đánh giá BM25-only, vector-only và hybrid trên cùng tập truy vấn được gán đoạn
  liên quan; báo cáo Recall@K, chất lượng trích dẫn và latency retrieval riêng.

Các file dự kiến trong `copilot`: `indexing.py` (chuẩn bị chunks/index),
`retrieval.py` (BM25, vector search và RRF), `llm_client.py` và `grounding.py`.
Hiện đây là thiết kế; chưa có retrieval implementation hoặc dependency embedding.

## 6. Durable jobs và concurrency

Job được lưu cùng case trong PostgreSQL. Worker claim job nguyên tử, có thể dùng
`FOR UPDATE SKIP LOCKED`, và lưu lease expiration để thu hồi job khi tiến trình chết.
Không giữ database transaction mở trong lúc gọi LLM. Có timeout, số lần retry tối đa,
backoff và trạng thái failed có thể quan sát/retry thủ công.

Worker có thể chạy lại một job sau lỗi, nên việc lưu kết quả phải idempotent theo
case/evidence/prompt version. LLM có thể bị gọi lại; không cam kết exactly-once hoặc
không phát sinh chi phí API trùng. Nếu thêm message broker sau này, dùng transactional
outbox thay vì lưu database rồi gửi message độc lập.

Phiên bản đầu replay tuần tự và scoring bằng một API process để dễ kiểm soát history.
Cần quy định thứ tự giao dịch cùng timestamp, event time/received time và xử lý dữ liệu
đến muộn. Một API process vẫn có thể xử lý request đồng thời; phải serialize cập nhật
history theo tài khoản, hoặc từ chối concurrency trong chế độ replay đầu tiên. Trước
khi mở rộng nhiều process, bổ sung cơ chế đồng bộ/partition theo tài khoản.

## 7. ML và evaluation

- Dùng train/validation/test protocol chung được thống nhất; không tự mặc định hai
  file CSV tải về đã tương ứng hoàn toàn với protocol yêu cầu.
- Rule baseline, Logistic Regression và ít nhất một model khác dùng cùng split.
- Chỉ fit preprocessing/resampling trên training. Dùng chung `fraud_ml` để giảm
  sai lệch features giữa training và inference; kiểm tra parity bằng replay.
- Historical features chỉ đọc các bản ghi có thể biết trước giao dịch. Mỗi split
  cần policy khởi tạo history rõ ràng; không truyền trạng thái test vào training.
- Chọn classification/routing thresholds trên validation; lưu cấu hình có phiên bản.
- Đánh giá PR-AUC (ghi rõ cách tính), Precision, Recall, F1, confusion matrix và
  Recall/Precision@Top1%. Top1% là benchmark offline, độc lập với routing online.
- Artifact gồm model, preprocessing, feature schema/version, split/data version,
  routing config tương thích, metrics và phiên bản môi trường huấn luyện.
- Phân biệt model score và xác suất đã calibration; không gọi score là xác suất thật.

## 8. Privacy, traceability và monitoring

Ground truth dùng cho evaluation có quyền truy cập riêng; API scoring và worker brief
không được đọc. Nhận định analyst được lưu riêng, không tự trở thành ground truth.
Token hóa định danh phục vụ nhóm lịch sử; không dùng số thẻ/tên/địa chỉ làm feature
mặc định. UI/log che định danh, LLM chỉ nhận evidence đã tối thiểu hóa.

Lưu transaction ID, data/feature/model/config version, score/routing, case history,
người thao tác và thời gian. Brief lưu evidence snapshot, prompt/LLM/playbook version,
document/chunk IDs, retrieval/index/embedding version và kết quả kiểm tra grounding.
Worker chỉ được cập nhật job/brief;
không được thay score/routing hoặc đóng case.

Secrets lấy từ biến môi trường hoặc secret store; không commit `.env`. Metrics gồm
validation failure, inference failure, routing distribution, queue size, tuổi case,
job retries, LLM errors và latency. Đo p95 validation → scoring → routing riêng với
latency brief, theo môi trường kiểm thử chung; mục tiêu scoring là ≤ 500 ms.

## 9. Phân công và lộ trình

Phân công theo **4 gói công việc có mục tiêu tương đương về effort**. Mỗi người chịu
trách nhiệm phát triển, kiểm thử, tài liệu và demo phần mình; integration được chia
cụ thể, không dồn cho một người ở cuối dự án. Thành viên 3 làm cả backend cases và
frontend nên được thành viên 2 hỗ trợ phần xác thực/database dùng chung và thành viên 4 cung
cấp component hiển thị brief. Theo dõi effort thực tế ở từng mốc để điều chỉnh task.

| Thành viên | Gói công việc chính | Phạm vi triển khai và tích hợp | Kết quả bàn giao / kiểm thử |
| --- | --- | --- | --- |
| **Thành viên 1** | **ML, dữ liệu và simulator** | Package `fraud_ml`; chuẩn bị dữ liệu, temporal split, rule baseline, baseline ML và model thứ hai, chọn ngưỡng; replay theo thời gian, điều chỉnh tốc độ, tiêm lỗi và nhãn trễ. Phụ trách metrics chất lượng ML/data drift và evaluation có quyền riêng. | Artifact + feature schema + routing config có phiên bản; báo cáo classification/Top1%/routing; simulator; kiểm thử leakage và parity offline/online cùng thành viên 2. |
| **Thành viên 2** | **Backend giao dịch và nền tảng chạy** | `transactions`, `auth`, `core`; validation, idempotency, history, tích hợp predictor và routing; auth/RBAC, database/session, API lifecycle. Thiết lập Compose và CI ban đầu, tổng hợp migrations do từng owner viết; metrics latency/lỗi scoring. | API giao dịch và đăng nhập; luồng scoring lưu bền vững; môi trường chạy chung; kiểm thử dữ liệu lỗi, giao dịch trùng, inference failure và phân quyền. |
| **Thành viên 3** | **Case workflow và giao diện analyst** | Backend `cases` và frontend chính: đăng nhập, dashboard/queue, chi tiết case, phân công, ghi chú, chuyển cấp, đóng case và audit. Tích hợp brief panel do thành viên 4 cung cấp; API/thống kê workload và màn hình monitoring dùng metrics từ các owner. | Luồng review đầy đủ từ UI tới database; queue/filter/pagination; kiểm thử chuyển trạng thái, human oversight, audit và thao tác UI quan trọng. |
| **Thành viên 4** | **Copilot, hybrid retrieval và worker** | `copilot`, `worker.py`; durable jobs, lease/retry, evidence minimization, indexing, BM25 + vector + RRF, LLM client và grounding. Làm component `BriefPanel` hiển thị checklist/citations/trạng thái và metrics lỗi/latency brief. | Brief có nguồn và rubric đánh giá; bộ đánh giá retrieval; worker khôi phục sau lỗi; kiểm thử timeout/retry, chống ghi brief trùng, bảo vệ dữ liệu và component brief. |

**Phối hợp để tránh chồng chéo:**

- Thành viên 1 sở hữu công thức features và artifact; thành viên 2 sở hữu đọc/cập nhật history
  trong database và tích hợp inference. Cùng chốt input/output contract trước khi code.
- Thành viên 2 thiết lập kết nối và cơ chế migration; mỗi owner tự viết migration cho
  bảng mình sở hữu. Thành viên 2 và thành viên 3 cùng chốt transaction tạo scoring/case; thành viên 4
  cung cấp hàm enqueue job dùng chung transaction, không tự commit.
- Thành viên 3 sở hữu khung frontend và HTTP client; thành viên 4 phát triển brief panel theo
  props/API contract đã thống nhất. Thành viên 2 cung cấp auth endpoints/dependencies.
- `monitoring` có một người tích hợp là thành viên 3; thành viên 1, thành viên 2 và thành viên 4 tự triển khai metrics
  thuộc phần mình, cung cấp giao diện đọc thống nhất và không sửa file tích hợp cùng lúc.
- Mỗi owner tự viết Dockerfile/cấu hình chạy phần mình; thành viên 2 ghép Compose và CI.
  Mỗi người cung cấp lệnh kiểm thử và hướng dẫn demo cho phần phụ trách.

Mỗi mốc đều có demo tích hợp chung. Nếu effort lệch, chuyển các task độc lập như
UI monitoring, fault scenarios hoặc CI checks cho người còn năng lực; không đổi
quyền sở hữu module hoặc sửa đồng thời cùng file mà chưa thống nhất.

**Lộ trình chung:**

1. Chốt data protocol, API schemas, trạng thái và artifact contract.
2. Hoàn thành luồng nhỏ: replay → scoring → case → analyst decision → audit.
3. Bổ sung worker/brief có nguồn và workflow UI đầy đủ.
4. Đánh giá ML/capacity, grounding, latency, privacy và các tình huống lỗi.

Kiểm thử ưu tiên: leakage, parity offline/online, giao dịch trùng, validation/inference
failure, LLM timeout, worker restart, phân quyền và yêu cầu thao tác người dùng khi đóng
case. Chưa tạo test giả khi chưa có nghiệp vụ triển khai.

## 10. uv workspace

Root điều phối hai member `backend` và `ml`, dùng một `uv.lock` và `.venv` tại root.
Backend phụ thuộc `fraud-ml` qua workspace editable dependency. Root phụ thuộc backend
để `uv sync --locked` cài đủ dependency chạy API và ML. Frontend quản lý riêng bằng npm.
Python thống nhất 3.12; commit lockfile, không commit virtual environment.

Xem lệnh setup và chạy ở [README](../README.md).

## Tham khảo

- [uv workspaces](https://docs.astral.sh/uv/concepts/projects/workspaces/)
- [FastAPI: Bigger Applications](https://fastapi.tiangolo.com/tutorial/bigger-applications/)
- [AWS: Transactional Outbox](https://docs.aws.amazon.com/prescriptive-guidance/latest/cloud-design-patterns/transactional-outbox.html)
- [Reciprocal Rank Fusion: hợp nhất kết quả lexical và vector](https://www.elastic.co/docs/reference/elasticsearch/rest-apis/reciprocal-rank-fusion)
