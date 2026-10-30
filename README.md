# FraudTriage

## Event-driven Docker deployment

The new owner APIs and workers run with `app.event_api` and `app.worker`.
`app.main` remains the original synchronous demo for baseline regression tests.

```powershell
uv run python deploy/configure.py
docker compose build
docker compose run --rm download
docker compose run --rm trainer
docker compose up -d
```

Keep the existing `GEMINI_API_KEY` in `.env`. Configuration generates local DB,
broker and bearer credentials without displaying or committing them. Ingestion
on port 8000 accepts bearer `INGEST_API_KEY` and returns 202 + Location only after
its transaction/outbox commits. GET the Location to poll scoring from its owner
API. Duplicate IDs with changed content return 409. Each owner uses a separate
PostgreSQL database and role. The local single-node Compose topology verifies
functionality, not infrastructure HA. Do not delete volumes to restart services.

Wire contracts: [contracts](contracts/README.md). API schema: `/docs`.
Full [operations, monitoring, recovery and backup instructions](docs/operations.md).
After pulling updates, rerun `deploy/configure.py` before Compose to populate
distinct owner passwords. `docker compose run --rm simulator` replays through
the Docker network; `--profile monitoring up -d prometheus` enables monitoring.

Case API runs on `http://localhost:8001/docs`. Use `ANALYST_API_KEY` or
`LEAD_API_KEY` as a bearer token. `GET /cases` supports page, page_size,
priority, status and assignee filters. `POST /cases/{id}/actions` accepts
`action`, `expected_version`, `reason`, and `outcome` when closing. Claim before
editing; closing an escalated case requires the lead. Every change is audited
atomically. Stale writes return 409. These local tokens identify one demo user
per role; a production identity provider must supply individual user identities.

Replay uses 202 + polling and retries the same transaction ID safely:
`uv run python simulator/replay.py --limit 200 --concurrency 4`.
`reports/replay.json` measures acceptance-to-scoring latency separately from brief
generation. Low risk produces no case; unscored produces an exception case.

## Analyst dashboard

Open `http://localhost:8088` after `docker compose up -d --build`. Sign in with
`ANALYST_API_KEY` or `LEAD_API_KEY` from your local `.env`. The key stays in the
current browser tab's session storage and is never built into frontend assets.
The dashboard provides filtered/paginated queues, original transaction data,
brief/checklist with source text, evidence limitations, case workflow and audit.
The nginx container proxies owner APIs on the same origin. Refresh a selected
case explicitly before submitting again after a version conflict; polling does
not overwrite an analyst's open form.

```powershell
cd frontend
npm ci
npx playwright install chromium
npm test
```

Browser tests exercise the live Docker APIs and Gemini, create an isolated test
case and close it as inconclusive. They do not change existing analyst cases.

## Gemini copilot

Set `GEMINI_API_KEY` in the ignored `.env`; defaults are `gemini-3.5-flash-lite`
and `gemini-embedding-001` (768 dimensions). `docker compose up -d` runs the
owner migration, embeds the six original simulated playbooks and starts a
separate copilot worker. Indexing is content-addressed and cached across restarts;
changed content is activated atomically after a complete successful build.
Run `docker compose run --rm indexer` after updating playbooks/version, then
restart the copilot worker when changing model environment configuration.

Brief status and content arrive at the case API by events. Every checklist cites
retrieved chunk IDs; briefs retain evidence, prompt, model and index snapshots.
Schema, citation, evidence-path and numeric checks reject unsupported output;
semantic correctness still needs human review. Provider failure retries with
backoff, then records `brief_status=failed`; scoring/review continue independently.
Only transaction amount, category, source timestamp and scoring metadata reach
Gemini, without transaction ID, identity, coordinates or ground truth labels.

See [playbook provenance](knowledge/playbook/README.md). The authored demo corpus
must be replaced by the lecturer's Common Knowledge Base for course evaluation.
It is not an approved bank procedure. The retriever combines pgvector cosine
search with PostgreSQL lexical search using RRF and limits repeated documents.

Provider API references: [embeddings](https://ai.google.dev/api/embeddings),
[structured output](https://ai.google.dev/gemini-api/docs/structured-output).

## Original synchronous ML demo

ML integration: uses `feature/baseline-model`'s three inputs (`amt`, `category`,
transaction hour), ordinal category encoding, and HistGradientBoosting pipeline.
The deployed model is retrained by `ml/train.py`; Logistic Regression remains a
comparison baseline. Low/Medium/High routing and the `/transactions` API are kept
from `core-feature`. Two routing thresholds are chosen on validation data and
versioned in the artifact. Retrain before starting the API: older artifacts use
an incompatible feature version. The notebook's binary `baseline.joblib` is not
a three-level routing artifact and cannot be used directly as `MODEL_PATH`.

Bản thử nghiệm ML chấm điểm và phân luồng giao dịch từ dataset Sparkov, không gọi
LLM và không lưu giao dịch vào database. Mỗi request được chấm điểm độc lập.

## Chạy thử

Python 3.12, chạy tại root repo:

```powershell
uv sync --locked
uv run --locked python scripts/download_data.py
uv run --locked python ml/train.py
uv run --locked python scripts/demo.py
```

Dataset tải khoảng 202 MB nén. Bỏ bước tải nếu `datasets/fraudTrain.csv` và
`datasets/fraudTest.csv` đã có; bỏ training nếu đã có `artifacts/model.joblib`.
Dataset là [Sparkov/Kaggle](https://www.kaggle.com/datasets/kartik2112/fraud-detection)
được tài liệu yêu cầu chỉ định.

Demo gửi 1.000 giao dịch thật qua FastAPI TestClient, kiểm tra validation, scoring,
routing và lỗi ML. Chỉ lưu báo cáo tổng hợp vào `reports/demo_run.json`, không lưu
từng giao dịch. Training xuất artifact vào `artifacts/` và metrics đánh giá vào
`reports/ml_metrics.json`.

## API và simulator

```powershell
uv run --locked --package fraudtriage-backend uvicorn app.main:app --reload
```

Mở <http://127.0.0.1:8000/docs>. Terminal thứ hai:

```powershell
uv run --locked python simulator/replay.py --limit 1000
```

- `POST /transactions`: nhận dữ liệu và trả score, risk, features, phiên bản và
  `review_required`. Medium/High được đánh dấu cần review; chưa tạo case.
- `GET /health`: API còn hoạt động.
- `GET /ready`: model đã load thành công; không kiểm tra database.

ML lỗi trả `processing: unscored`, `score: null`, `risk: null` và
`review_required: true`. Không thay lỗi bằng Low Risk.
Gửi lại ID vẫn chấm lại; chưa có idempotency, lịch sử, case workflow hoặc audit.
Không tự cho phép/chặn thanh toán. API hiện chỉ phục vụ demo local, chưa có auth.

Biến `MODEL_PATH` đổi đường dẫn artifact. Khởi động lại API sau khi training lại để
nạp model mới. Chỉ dùng artifact do nhóm tạo.

Nếu replay báo `unscored` hoặc model chưa sẵn sàng: xem `/ready` và terminal chạy
API để biết lỗi load model. Dùng cùng môi trường `uv run --locked` cho training và
API; sau training phải khởi động lại API. Đường dẫn model tương đối được tính từ
root repo. Simulator mặc định kiểm tra readiness trước khi gửi giao dịch;
`--allow-unscored` bỏ kiểm tra này để chủ động thử fallback khi ML không khả dụng.

## Kiểm tra

```powershell
uv run --locked pytest -q -p no:cacheprovider
uv run --locked ruff check .
```

Workspace gồm `backend` và `ml`, dùng chung `.venv` và `uv.lock`; backend phụ thuộc
package `fraud-ml` qua workspace editable dependency.

Xem [hướng dẫn và đánh giá kiến trúc](docs/core-demo.md),
[kiến trúc đích](docs/architecture.md) và [tài liệu yêu cầu](docs/CHỦ%20ĐỀ%205.docx.md).
