# FraudTriage

Transaction Fraud Detection & Investigation Copilot hỗ trợ chuyên viên phát hiện,
ưu tiên và điều tra giao dịch thẻ có dấu hiệu gian lận trong môi trường mô phỏng.

## Kiến trúc

Modular Monolith với Router → Service → Repository, worker tạo brief bất đồng bộ
và pipeline ML offline. Retrieval cho copilot dùng hybrid search (BM25 + vector,
hợp nhất bằng RRF). Xem [docs/architecture.md](docs/architecture.md) để biết cấu
trúc đích, ranh giới module, luồng xử lý và phân công nhóm.

Hiện repo có uv workspace, package backend, package ML dùng chung, API scoring
và simulator. Database, case workflow, worker và frontend chưa được triển khai.

## Setup Python bằng uv

Cài [uv](https://docs.astral.sh/uv/getting-started/installation/), rồi chạy tại root repo:

```powershell
uv python install 3.12
uv sync --locked
```

Workspace gồm `backend` (`fraudtriage-backend`) và `ml` (`fraud-ml`), dùng chung
`.venv` và `uv.lock`. Dependency nội bộ được cài editable, không cần chỉnh `PYTHONPATH`.
Không cần activate môi trường khi dùng `uv run`.

Chạy API:

```powershell
uv run --locked --package fraudtriage-backend uvicorn app.main:app --reload
```

- Liveness: <http://127.0.0.1:8000/health>
- API docs: <http://127.0.0.1:8000/docs>

Liveness chỉ xác nhận API process hoạt động, chưa kiểm tra database hoặc model.
API loads `artifacts/baseline.joblib` at startup. Use the same environment as the
saved baseline; startup fails if the artifact is missing or incompatible.

Kiểm tra source và import package:

```powershell
uv run --locked ruff check .
uv run --locked python -c "import app.main, fraud_ml; print('Workspace imports OK')"
```

Chạy tests bằng `uv run --locked pytest`.

Cài công cụ notebook tùy chọn:

```powershell
uv sync --locked --group notebooks
uv run --locked --group notebooks jupyter lab
```

Thêm dependency theo đúng package hoặc nhóm:

```powershell
uv add --package fraudtriage-backend ten-package
uv add --package fraud-ml ten-package
uv add --dev ten-package
```

Thay `ten-package` bằng tên dependency thực tế. Sau khi thay dependency, commit cả
`pyproject.toml` liên quan và `uv.lock`. Không commit `.venv` hoặc `.env`.

## Dataset

Tải [Sparkov/Kaggle dataset](https://www.kaggle.com/datasets/kartik2112/fraud-detection),
đặt `fraudTrain.csv` và `fraudTest.csv` trong `datasets/` tại root (đã được gitignore).
Thống nhất protocol train/validation/test trước khi huấn luyện; tên file không thay thế
cho protocol chung. Nhãn `is_fraud` chỉ dùng cho training/evaluation, không gửi vào
scoring API hoặc LLM khi replay.

## Transaction stream simulation

From the repository root, using the existing virtual environment:

```powershell
.\venv\Scripts\python.exe simulator/replay.py
```

If you followed the uv setup above, use `.\.venv\Scripts\python.exe` instead
of `.\venv\Scripts\python.exe` in these commands.

This prints the first 20 test transactions in chronological order, waiting one
second between events. Each event is a JSON line with `trans_num`,
`trans_date_trans_time`, `amt`, and `category`. Original timestamps are preserved;
transactions with the same timestamp keep their CSV order. Fraud labels stay in
the source CSV for later evaluation. This script does not load or score the model.

Change the count and delay:

```powershell
.\venv\Scripts\python.exe simulator/replay.py --limit 100 --interval 0.2
```

Use `--limit 0` to replay the full dataset, `--interval 0` to skip waiting, and
`--csv path/to/file.csv` to use another CSV with the same event columns.
Press Ctrl+C to stop. The script reads and sorts the selected CSV before replaying;
the delay controls playback, not the original gaps between transactions.
Status messages go to stderr, leaving stdout as JSON lines.

Run the simulator check:

```powershell
.\venv\Scripts\python.exe -m pytest simulator -v
```

## Replay transactions through the baseline

Use two terminals at the repository root. In terminal 1, start the API with the
existing environment that was used to save the model:

```powershell
$env:PYTHONPATH = "$PWD\backend;$PWD\ml"
.\venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

The `PYTHONPATH` setting makes local packages available in the existing `venv`.
The uv workspace setup already installs those packages and does not need this
setting. The API loads the saved pipeline once and uses its saved threshold, 0.3.
Set `FRAUDTRIAGE_MODEL_PATH` to use another compatible local artifact.

In terminal 2, send 20 transactions:

```powershell
.\venv\Scripts\python.exe simulator/replay.py --url http://127.0.0.1:8000/transactions/score --limit 20 --interval 1
```

Each output line contains the transaction ID, `status`, `fraud_score`, `threshold`,
and `predicted_fraud`. The simulator waits for each response before sending the
next transaction. `--interval` is the pause after a response, so model/network
time also contributes to the replay duration. `--timeout` controls the HTTP
timeout in seconds (default 10). An HTTP error or timeout stops replay with an
error message; it does not silently skip transactions or retry them.

`POST /transactions/score` accepts `trans_num`, `trans_date_trans_time`, `amt`,
and `category`. Use a positive amount and the dataset's original timestamp
without a timezone. The shared ML code extracts its hour. Unknown categories
use the saved encoder's existing behavior. Extra fields, including `is_fraud`,
are rejected with HTTP 422. Inference failure returns HTTP 503 and `unscored`,
never a successful prediction with score zero.

This endpoint returns predictions only. It does not persist transactions, enforce
idempotency, or create cases. It has no authentication yet; the demo command binds
to localhost. The existing terminal-only simulator still works without `--url`.

Run the checks:

```powershell
.\venv\Scripts\python.exe -m pytest backend/tests ml/tests simulator -v
```
