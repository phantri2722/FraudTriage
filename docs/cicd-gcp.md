# CI/CD trên GCP

## Tài nguyên và quyền

- Project `fraudtriage`, vùng `asia-southeast1`.
- Artifact Registry `fraudtriage` lưu image `app` và `dashboard` theo digest.
- Bucket `fraudtriage-886585826488-ml` lưu dataset, model, báo cáo và manifest theo commit.
- Cloud Run Job `fraudtriage-ml` dùng service account `fraudtriage-ml` để train và đánh giá offline.
- Workflow cấu hình job train full-data với 4 CPU, RAM 8 GiB và timeout 1 giờ;
  chỉ train một CatBoost trên CPU. Máy local có thể chọn `--task-type GPU`.
- VM `fraudtriage-demo` ở `asia-southeast1-a`, loại `e2-standard-2`, IP `34.124.164.201`.
- GitHub Actions dùng Workload Identity Federation, chỉ nhận token từ nhánh `main` của repository này.
- CI có quyền ghi Artifact Registry và bucket ML, cập nhật đúng Cloud Run Job, đăng nhập quản trị đúng VM qua IAP và OS Login.
- VM chỉ có quyền đọc image và artifact cần chạy.

Các cờ CPU/RAM/timeout của job theo
[gcloud run jobs update](https://docs.cloud.google.com/sdk/gcloud/reference/run/jobs/update).

## Luồng phát hành

`ci.yml` chỉ chạy cho pull request vào `main` hoặc khi chạy thủ công. PR chạy lint,
unit test, build FE và integration test Docker/Playwright. Docker image chỉ build
trong job integration, không lặp lại ở các job Python/frontend. Integration train
model smoke với 30.000 dòng nguồn (24.000 train / 6.000 validation, điều chỉnh theo
mốc thời gian), đọc 5.000 dòng test, tối đa 60 vòng trên 2 thread và bỏ báo cáo test.
Model này chỉ kiểm tra luồng train → nạp artifact → scoring/API/UI; không dùng để
nghiệm thu chất lượng hoặc deploy.

Merge vào `main` chỉ kích hoạt `release.yml`, không chạy lại bộ `checks` của PR.
Nếu commit chỉ đổi `docs/**`, README, tài liệu contracts hoặc workflow, release
không tự chạy; vẫn có thể chạy thủ công khi cần. Thay đổi code/runtime hoặc
cấu hình deploy ngoài thư mục workflow vẫn kích hoạt release bình thường.
Workflow release build hai image gắn commit và lưu digest. Bước chọn model so sánh
commit hiện tại với **release ứng dụng đã deploy thành công gần nhất** trong
`champion.json`, không chỉ với commit trước lần push. Vì vậy thay đổi ML từ một
release lỗi trước đó vẫn được phát hiện.

Chỉ train khi đổi `ml/**` (trừ tests/notebooks/tài liệu), `backend/app/scoring/**`,
`scripts/download_data.py`, Dockerfile hoặc các file khai báo/khóa
dependency Python. Khi đó Cloud Run Job train và đánh giá candidate/champion trên
cùng CSV, ghi `gate.json`; chỉ deploy khi gate đạt. Thay đổi giao diện, Brief,
case hoặc monitoring dùng lại model hiện hành, bỏ qua train và gate mới. Lần đầu
chưa có champion phải train; Run workflow có cờ `force_train` để chủ động train lại.
Danh sách file được quản lý trong `deploy/release_plan.py`.
Thay đổi điều phối trong `deploy/ml_job.py` hoặc workflow không tự kích hoạt train;
nếu chủ động đổi tham số train trong script điều phối, dùng `force_train`.
Summary ghi rõ các file ML khiến pipeline chọn train.
Nếu đổi cấu hình ML trong GitHub Variables (ví dụ `ML_MAX_REVIEW_RATE`), chạy thủ công
với `force_train` vì thay đổi ngoài Git không có trong diff. Artifact đã có cho cùng
Git SHA vẫn được giữ để retry release an toàn; muốn train artifact mới cần commit mới.

Cả hai nhánh đều kiểm tra champion chưa đổi trước khi deploy, chép gói cấu hình
sang VM qua IAP và gọi `vm-deploy.sh` với phiên bản model được chọn.

Trong GitHub → Actions → workflow release → **Summary**, job `ml` hiển thị bảng
model cũ/mới (PR-AUC, AP, Recall@Top1%, Precision/Recall/F1 tại ngưỡng review, tỷ lệ review,
fraud bỏ sót, cảnh báo sai) và từng điều kiện gate. Bảng dùng báo cáo Cloud Run,
không dùng số đo GPU local, và vẫn được tạo khi gate fail. Nếu train lỗi trước
khi có báo cáo, Summary ghi rõ dữ liệu còn thiếu thay vì suy ra điểm số.
Các file `candidate_evaluation.json`, `baseline_evaluation.json`, `gate.json` và
`summary.md` được đính kèm trong artifact `ml-comparison-<commit_sha>` để tải xuống.
Gate PASS chưa đồng nghĩa deploy thành công; kiểm tra riêng job `deploy`.

Run workflow phát hành ứng dụng và tự chọn train hay dùng lại model; chỉ bật
`force_train` khi cần chạy ML dù không đổi đầu vào. Không còn job xem lại báo cáo
release cũ. Bảng so sánh và artifact vẫn được tạo trong những release có chạy ML.

Script VM tải model theo `model_release_id` đã chọn (có thể khác commit ứng dụng), so checksum, pull image theo digest, chạy migration/setup,
khởi động stack và gửi giao dịch smoke. Sau khi VM khỏe, workflow ghi manifest vào
`releases/<commit>.json` rồi cập nhật `champion.json`. `champion.json` là con trỏ baseline
hiện hành cho pipeline này. Manifest giữ riêng `release_id` của ứng dụng và
`model_release_id`/`model_uri`; manifest cũ được hiểu là hai phiên bản trùng nhau.
Job train dùng `model_release_id` để đánh giá champion sau các lần deploy chỉ đổi ứng dụng.
Hiện chưa đăng ký artifact vào Vertex AI Model Registry.

## Quy tắc vận hành

Runtime `.env` được tạo một lần trên VM với mật khẩu ngẫu nhiên, không in ra CI và không
commit. Đọc mật khẩu ban đầu chỉ qua phiên SSH quản trị vào VM. Copilot dùng Vertex AI
`gemini-3.5-flash-lite` và `gemini-embedding-2`, OAuth bằng service account gắn VM,
project `fraudtriage`, endpoint `global`; không cần Gemini API key. Service account
runtime cần quyền gọi Vertex AI, ví dụ `roles/aiplatform.user`, API aiplatform được
bật và scope cloud-platform. Mỗi release chạy indexer và kiểm tra một Case Brief thật
sau smoke test. Release ghi rõ model và playbook version để cấu hình cũ không ghi đè.
Giám khảo Ragas offline dùng `gemini-3.1-pro-preview`; xem
[cấu hình và đánh giá RAG](rag-evaluation.md). Dashboard dùng HTTPS với hostname tạm
`fraudtriage.34.124.164.201.sslip.io`. Khi có tên miền riêng, đổi `PUBLIC_HOSTNAME` và DNS.

Nếu deploy lỗi, script VM khôi phục image và model trước đó khi chúng tồn tại. Migration
cần được thiết kế tương thích ngược vì rollback code không đảo ngược dữ liệu. Nếu cập nhật
`champion.json` lỗi sau khi VM đã khỏe, workflow báo thất bại; chạy lại cùng commit để
đối chiếu và hoàn tất manifest. Không chạy hai release production đồng thời.

Giới hạn review dùng biến GitHub `ML_MAX_REVIEW_RATE=0.05`, đã được nhóm chốt
theo mô hình hiện tại. Gate yêu cầu PR-AUC ≥ 0,70 và không giảm so với champion;
AP chỉ dùng để báo cáo. Gate còn kiểm tra Recall@Top1%, Recall tại ngưỡng
review và khối lượng cảnh báo sai so với champion; các mức cụ thể và số liệu
neo ngưỡng nằm trong [đánh giá ML](ml-evaluation.md). Nếu một điều kiện không đạt,
Cloud Run Job thất bại và release dừng trước khi cập nhật VM hoặc champion.
`fraudTest.csv` hiện được dùng làm tập regression có nhãn; cần giữ tập nghiệm
thu cuối riêng khi bổ sung dữ liệu mới.

## Điều kiện model được phép deploy

Candidate là model mới; champion là model đang được dùng làm baseline của release.
Tất cả điều kiện áp dụng phải đạt thì `gate.json` mới có `passed: true`.

| Điều kiện | Ngưỡng bắt buộc | Phạm vi |
| --- | --- | --- |
| PR-AUC tối thiểu | ≥ 0,70, tính bằng tích phân hình thang đường cong Precision–Recall | Mọi candidate |
| Recall@Top1% tối thiểu | ≥ 85% fraud được tìm thấy trong nhóm 1% giao dịch có score cao nhất | Mọi candidate |
| Recall tại ngưỡng review | ≥ 95% fraud được đưa vào tập Medium + High | Mọi candidate |
| Tỷ lệ review | ≤ `ML_MAX_REVIEW_RATE`, hiện là 5% tổng số giao dịch | Mọi candidate |
| PR-AUC so với champion | Không giảm | Khi có champion |
| Recall@Top1% so với champion | Giảm tối đa 2% | Khi có champion |
| Recall review so với champion | Giảm tối đa 1% | Khi có champion |
| False positives tb trên 1.000 giao dịch | Không vượt quá 110% giá trị của champion | Khi có champion |

Ví dụ: champion có Recall@Top1% là 90% thì candidate phải đạt ít nhất 88%,
đồng thời vẫn phải đạt sàn 85%. Champion có 40 cảnh báo sai trên 1.000 giao dịch
thì candidate được phép có tối đa 44. Nếu chưa có champion, chỉ áp dụng bốn
điều kiện đầu. Các ngưỡng này là chính sách của dự án, không phải ngưỡng do
Chủ đề 5 quy định.

Trước khi xét gate, báo cáo phải có PR-AUC hợp lệ; các metric được kiểm tra phải
là số hữu hạn và các tỷ lệ phải nằm trong khoảng cho phép. Số đếm fraud, review,
false positives và các tỷ lệ tương ứng phải khớp. Candidate và champion phải được
đánh giá trên cùng test CSV theo SHA-256, cùng số dòng và số fraud. Báo cáo cũ
chỉ có AP phải được đánh giá lại từ artifact; không dùng AP thay cho PR-AUC.
Ngưỡng routing được chọn trên validation và giữ cố định khi đánh giá test.

AP, Precision, F1 và confusion matrix vẫn được báo cáo; AP, Precision và F1
chưa có ngưỡng chặn deploy riêng. Gate PASS cho phép bước deploy tiếp tục;
workflow còn kiểm tra champion chưa đổi kể từ lúc đánh giá. Chỉ sau khi triển
khai và kiểm tra VM thành công, workflow mới cập nhật `champion.json`.

Logic thực thi nằm tại [`ml/gate.py`](../ml/gate.py); bước đánh giá candidate và
champion nằm tại [`deploy/ml_job.py`](../deploy/ml_job.py).
