# Fraud Investigation Playbook — demo-v3

Bộ tài liệu tự soạn cho FraudTriage, ngày 2026-10-30. Đây là quy trình mô phỏng
phục vụ phát triển và kiểm thử học phần, chưa phải Common Knowledge Base được
giảng viên phê duyệt, quy định ngân hàng, hay tài liệu pháp lý. Khi nhận bộ chung,
thay tài liệu, tăng PLAYBOOK_VERSION và chạy lại indexer. Brief cũ giữ nguyên
snapshot và nguồn đã dùng, không bị sửa theo tài liệu mới.

Lần bổ sung demo-v3 ngày 2026-11-09 mở rộng hướng dẫn theo năm chủ đề retrieval,
cách kiểm tra giả thuyết thay thế, lịch sử ít mẫu và tiêu chí ghi kết quả review.
Bộ tài liệu được biên soạn theo yêu cầu học phần và mã nguồn hiện có; không phải
bản dịch hay bản sao của manual ngân hàng bên ngoài.

Các quy tắc nghiệp vụ bên dưới được xây dựng từ yêu cầu trong
`docs/CHỦ ĐỀ 5.docx.md` và hợp đồng phần mềm của dự án. Không có ngưỡng rủi ro
mới trong tài liệu: Medium/High do scoring và cấu hình validation quyết định.
Các ví dụ là giả định hướng dẫn, không phải bằng chứng về một giao dịch thật.

| Document ID | Phạm vi |
| --- | --- |
| 01_intake | Đọc hồ sơ, kiểm tra chất lượng và đối chiếu đầu vào |
| 02_signals | Số tiền, danh mục, thời điểm, địa lý và giới hạn của risk score |
| 03_history | Dữ liệu lịch sử, thứ tự thời gian, các giả thuyết cần xác minh |
| 04_verification | Bằng chứng, xác minh và yêu cầu bổ sung thông tin |
| 05_workflow | Nhận việc, ghi chú, chuyển cấp và kết thúc mô phỏng |
| 06_brief | Checklist, trích dẫn, thiếu bằng chứng và chất lượng brief |

Chia đoạn theo mục, tối đa 1.200 ký tự, overlap 150 ký tự. Index ID là hash của
nội dung, phiên bản chunking, playbook và model embedding. Chỉ index hoàn tất mới
được kích hoạt. Tìm kiếm dùng cosine + lexical search, hợp nhất RRF; đây là cấu
hình khởi đầu, chưa có bằng chứng cho rằng tốt hơn mọi phương án retrieval.

Copilot chọn tối đa ba chủ đề bằng quy tắc feature và hợp nhất tối đa sáu chunk
cho một brief. Xem [quy tắc, phiên bản và cách đánh giá](../../docs/llm-retrieval.md).
Demo-v3 giữ hướng dẫn của demo-v2 và mở rộng nội dung xác minh theo nhóm;
tăng phiên bản và chạy lại indexer khi đổi bộ.

## Bao phủ chủ đề và yêu cầu

| Chủ đề | Hướng dẫn chính | Bước xác minh bổ sung |
| --- | --- | --- |
| `amount` | 02: đọc chênh lệch, lịch sử ít mẫu, giải thích thay thế | 04: đối chiếu số tiền, chứng từ, đơn vị nguồn |
| `frequency` | 03: số đếm trong ngày, thời gian, retry và ghi nhận trùng | 04: đối soát mã tham chiếu và trạng thái nguồn |
| `time` | 02: giờ nguồn, ban đêm, giới hạn so sánh thói quen | 04: xác minh timestamp và quy ước thời gian |
| `geography` | 02: ý nghĩa tọa độ, khoảng cách, vận tốc xấp xỉ | 04: kiểm tra nguồn vị trí, không suy ra hành trình |
| `merchant_category` | 03: merchant/danh mục mới trong lịch sử quan sát | 04: chứng từ và cách mã hóa, không suy ra danh tính |
| Giới hạn dữ liệu | 01: thiếu khác không; 03: cold start, lịch sử gián đoạn | 04: yêu cầu bổ sung có nguồn và mục đích |
| Workflow và con người | 05: bổ sung, chuyển cấp, outcome, audit | 06: checklist có điều kiện, giới hạn quyền LLM |
| Chất lượng brief | 06: evidence paths, nguồn đúng nghĩa, nhiều chủ đề | Đối chiếu rubric theo mục 4.2 của đề bài |

Độ dài và bảng bao phủ này chưa chứng minh chất lượng retrieval hoặc brief.
Trước nghiệm thu cần các case có nguồn/checklist kỳ vọng được người rà soát,
bao gồm cold start, lịch sử ít, nhiều tín hiệu, không có tín hiệu, dữ liệu mâu
thuẫn và lỗi dịch vụ. Đo riêng độ đầy đủ, groundedness và citation đúng nghĩa.

Tài liệu công khai để đọc thêm (không sao chép vào bộ mô phỏng):

- [OCC: credit/debit card fraud](https://www.occ.treas.gov/topics/consumers-and-communities/consumer-protection/fraud-resources/credit-card-and-debit-card-fraud.html)
- [FFIEC: suspicious activity reporting](https://bsaaml.ffiec.gov/manual/AssessingComplianceWithBSARegulatoryRequirements/04)

Các nguồn này thuộc bối cảnh Hoa Kỳ; không dùng chúng để áp đặt nghĩa vụ, thời hạn
hoặc quyết định pháp lý lên dữ liệu Sparkov hay người dùng Việt Nam.
