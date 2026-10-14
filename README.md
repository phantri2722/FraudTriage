# FraudTriage

Transaction Fraud Detection & Investigation Copilot hỗ trợ chuyên viên phát hiện,
ưu tiên và điều tra giao dịch thẻ có dấu hiệu gian lận trong môi trường mô phỏng.

## Kiến trúc

Modular Monolith với Router → Service → Repository, worker tạo brief bất đồng bộ
và pipeline ML offline. Retrieval cho copilot dùng hybrid search (BM25 + vector,
hợp nhất bằng RRF). Xem [docs/architecture.md](docs/architecture.md) để biết cấu
trúc đích, ranh giới module, luồng xử lý và phân công nhóm.

Hiện repo có uv workspace, package backend, package ML dùng chung và API liveness.
Các module nghiệp vụ, database, worker và frontend chưa được triển khai.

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

Kiểm tra source và import package:

```powershell
uv run --locked ruff check .
uv run --locked python -c "import app.main, fraud_ml; print('Workspace imports OK')"
```

Khi đã có tests, chạy `uv run --locked pytest`. Repo hiện chưa có test nghiệp vụ.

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
