# Fraud Investigation Playbook — demo-v1

Bộ tài liệu tự soạn cho FraudTriage, ngày 2026-10-30. Đây là quy trình mô phỏng
phục vụ phát triển và kiểm thử học phần, chưa phải Common Knowledge Base được
giảng viên phê duyệt, quy định ngân hàng, hay tài liệu pháp lý. Khi nhận bộ chung,
thay tài liệu, tăng PLAYBOOK_VERSION và chạy lại indexer. Brief cũ giữ nguyên
snapshot và nguồn đã dùng, không bị sửa theo tài liệu mới.

Các quy tắc nghiệp vụ bên dưới được xây dựng từ yêu cầu trong
`docs/CHỦ ĐỀ 5.docx.md` và hợp đồng phần mềm của dự án. Không có ngưỡng rủi ro
mới trong tài liệu: Medium/High do scoring và cấu hình validation quyết định.
Các ví dụ là giả định hướng dẫn, không phải bằng chứng về một giao dịch thật.

| Document ID | Phạm vi |
| --- | --- |
| 01_intake | Đọc hồ sơ, kiểm tra chất lượng và đối chiếu đầu vào |
| 02_signals | Số tiền, danh mục, thời điểm và giới hạn của risk score |
| 03_history | Dữ liệu lịch sử, thứ tự thời gian, các giả thuyết cần xác minh |
| 04_verification | Bằng chứng, xác minh và yêu cầu bổ sung thông tin |
| 05_workflow | Nhận việc, ghi chú, chuyển cấp và kết thúc mô phỏng |
| 06_brief | Checklist, trích dẫn, thiếu bằng chứng và chất lượng brief |

Chia đoạn theo mục, tối đa 1.200 ký tự, overlap 150 ký tự. Index ID là hash của
nội dung, phiên bản chunking, playbook và model embedding. Chỉ index hoàn tất mới
được kích hoạt. Tìm kiếm dùng cosine + lexical search, hợp nhất RRF; đây là cấu
hình khởi đầu, chưa có bằng chứng cho rằng tốt hơn mọi phương án retrieval.

Tài liệu công khai để đọc thêm (không sao chép vào bộ mô phỏng):

- [OCC: credit/debit card fraud](https://www.occ.treas.gov/topics/consumers-and-communities/consumer-protection/fraud-resources/credit-card-and-debit-card-fraud.html)
- [FFIEC: suspicious activity reporting](https://bsaaml.ffiec.gov/manual/AssessingComplianceWithBSARegulatoryRequirements/04)

Các nguồn này thuộc bối cảnh Hoa Kỳ; không dùng chúng để áp đặt nghĩa vụ, thời hạn
hoặc quyết định pháp lý lên dữ liệu Sparkov hay người dùng Việt Nam.
