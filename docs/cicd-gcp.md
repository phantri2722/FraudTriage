# CI/CD trên GCP

## Tài nguyên và quyền

- Project `fraudtriage`, vùng `asia-southeast1`.
- Artifact Registry `fraudtriage` lưu image `app` và `dashboard` theo digest.
- Bucket `fraudtriage-886585826488-ml` lưu dataset, model, báo cáo và manifest theo commit.
- Cloud Run Job `fraudtriage-ml` dùng service account `fraudtriage-ml` để train và đánh giá offline.
- VM `fraudtriage-demo` ở `asia-southeast1-a`, loại `e2-standard-2`, IP `34.124.164.201`.
- GitHub Actions dùng Workload Identity Federation, chỉ nhận token từ nhánh `main` của repository này.
- CI có quyền ghi Artifact Registry và bucket ML, cập nhật đúng Cloud Run Job, đăng nhập quản trị đúng VM qua IAP và OS Login.
- VM chỉ có quyền đọc image và artifact cần chạy.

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
commit. Đọc mật khẩu ban đầu chỉ qua phiên SSH quản trị vào VM. Không bật Copilot khi chưa
có Gemini API key. Dashboard dùng HTTPS với hostname tạm
`fraudtriage.34.124.164.201.sslip.io`. Khi có tên miền riêng, đổi `PUBLIC_HOSTNAME` và DNS.

Nếu deploy lỗi, script VM khôi phục image và model trước đó khi chúng tồn tại. Migration
cần được thiết kế tương thích ngược vì rollback code không đảo ngược dữ liệu. Nếu cập nhật
`champion.json` lỗi sau khi VM đã khỏe, workflow báo thất bại; chạy lại cùng commit để
đối chiếu và hoàn tất manifest. Không chạy hai release production đồng thời.

Giới hạn review dùng biến GitHub `ML_MAX_REVIEW_RATE`, hiện tạm đặt `0.05` theo chính sách
ngưỡng trong mã. Nhóm cần chốt lại mức này trước khi coi là tiêu chí nghiệm thu. Dataset
`fraudTest.csv` hiện được dùng làm tập regression có nhãn; cần giữ tập nghiệm thu cuối
riêng khi bổ sung dữ liệu mới.
