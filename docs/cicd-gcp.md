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

Pull request chạy lint, unit test, build FE và integration test Docker/Playwright. Merge vào `main`
kích hoạt `release.yml`. Workflow build hai image gắn commit, lưu digest, chạy Cloud Run Job.
Job tải dataset Sparkov vào bucket, train model, đánh giá candidate và champion trên cùng CSV,
ghi `gate.json`. Khi gate đạt, workflow kiểm tra champion chưa đổi từ lúc đánh giá,
chép gói cấu hình sang VM qua IAP và gọi `vm-deploy.sh`.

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
theo mô hình hiện tại. Gate còn yêu cầu AP, Recall@Top1%, Recall tại ngưỡng
review và khối lượng cảnh báo sai so với champion; các mức cụ thể và số liệu
neo ngưỡng nằm trong [đánh giá ML](ml-evaluation.md). Nếu một điều kiện không đạt,
Cloud Run Job thất bại và release dừng trước khi cập nhật VM hoặc champion.
`fraudTest.csv` hiện được dùng làm tập regression có nhãn; cần giữ tập nghiệm
thu cuối riêng khi bổ sung dữ liệu mới.
