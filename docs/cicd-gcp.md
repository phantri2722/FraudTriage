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
Workflow release build hai image gắn commit, lưu digest, chạy Cloud Run Job.
Job tải dataset Sparkov vào bucket, train model, đánh giá candidate và champion trên cùng CSV,
ghi `gate.json`. Khi gate đạt, workflow kiểm tra champion chưa đổi từ lúc đánh giá,
chép gói cấu hình sang VM qua IAP và gọi `vm-deploy.sh`.

Trong GitHub → Actions → workflow release → **Summary**, job `ml` hiển thị bảng
model cũ/mới (PR-AUC, AP, Recall@Top1%, Precision/Recall/F1 tại ngưỡng review, tỷ lệ review,
fraud bỏ sót, cảnh báo sai) và từng điều kiện gate. Bảng dùng báo cáo Cloud Run,
không dùng số đo GPU local, và vẫn được tạo khi gate fail. Nếu train lỗi trước
khi có báo cáo, Summary ghi rõ dữ liệu còn thiếu thay vì suy ra điểm số.
Các file `candidate_evaluation.json`, `baseline_evaluation.json`, `gate.json` và
`summary.md` được đính kèm trong artifact `ml-comparison-<commit_sha>` để tải xuống.
Gate PASS chưa đồng nghĩa deploy thành công; kiểm tra riêng job `deploy`.

Để hiện lại điểm của một release đã có mà không train/deploy lại, vào **Run workflow**,
điền full Git SHA vào `report_release_id`. Lượt chạy chỉ đọc báo cáo trên GCS và
hiển thị Summary/artifact; các job images/ML/deploy bị bỏ qua. Để trống input này
thì workflow vẫn thực hiện full release như trước. Thay đổi riêng renderer bảng
điểm hoặc test của renderer cũng không tự kích hoạt release production.

Script VM tải model theo commit, so checksum, pull image theo digest, chạy migration/setup,
khởi động stack và gửi giao dịch smoke. Sau khi VM khỏe, workflow ghi manifest vào
`releases/<commit>.json` rồi cập nhật `champion.json`. `champion.json` là con trỏ baseline
hiện hành cho pipeline này. Hiện chưa đăng ký artifact vào Vertex AI Model Registry.

## Quy tắc vận hành

Runtime `.env` được tạo một lần trên VM với mật khẩu ngẫu nhiên, không in ra CI và không
commit. Đọc mật khẩu ban đầu chỉ qua phiên SSH quản trị vào VM. Copilot dùng OpenAI
`gpt-4o-mini` và `text-embedding-3-small`, chỉ bật khi secret
`fraudtriage-openai-api-key` đã có phiên bản trong Secret Manager. Không in khóa vào log,
chat hoặc repository. VM chỉ được đọc secret này, lưu tạm trong `.provider.env` quyền
đọc của root. Mỗi release nạp phiên bản secret mới nhất, chạy indexer và kiểm tra một
Case Brief thật sau smoke test. Để đổi khóa, thêm phiên bản secret rồi chạy lại
`release.yml` trên `main`. Dashboard dùng HTTPS với hostname tạm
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
