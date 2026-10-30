# Nhận việc, chuyển cấp và ghi nhận quyết định

Phiên bản demo-v1. Tài liệu tự soạn theo API workflow FraudTriage. Áp dụng cho
Analyst và Risk Lead của môi trường mô phỏng.

## Sắp xếp hàng đợi và nhận việc

High được ưu tiên trước, tiếp theo là hồ sơ ngoại lệ chưa chấm điểm được và
Medium; trong cùng mức ưu tiên xem tuổi hồ sơ. Chuyên viên nhận việc trước khi
ghi chú hoặc thay trạng thái. Kiểm tra assignee để tránh hai người cùng xử lý
trùng. Nếu case đã thuộc người khác, cần thẩm quyền phù hợp để thay người phụ
trách. Việc nhìn thấy case trong dashboard không có nghĩa người xem đã nhận việc
hay đã xác minh dữ kiện. Audit ghi rõ thao tác thực hiện cùng người chịu trách nhiệm.

## Ghi chú có thể kiểm tra lại

Một ghi chú hữu ích trình bày dữ kiện đã xem, nguồn, vấn đề còn thiếu và lý do
của bước tiếp theo. Tránh ghi những cụm từ chung chung như đã kiểm tra đầy đủ
khi không nêu được điều đã đối chiếu. Không sao chép toàn bộ brief vào ghi chú
rồi coi đó là bằng chứng bổ sung. Khi có thông tin ngoài evidence của LLM, ghi
rõ đó là dữ liệu bổ sung của analyst. Không đưa secrets hay thông tin nhận dạng
không cần thiết vào lý do thao tác.

## Yêu cầu điều tra thêm

Chuyển awaiting_info khi cần thông tin để trả lời câu hỏi cụ thể. Lý do phải nêu
thông tin đang thiếu, mục đích sử dụng và nguồn dự kiến nếu biết. Không tự đặt
thời hạn pháp lý hay cam kết phản hồi khi dự án chưa có quy định đó. Hồ sơ vẫn
có thể được chuyên viên và lead theo dõi trong lúc chờ. Brief thất bại không đủ
để nói đã hoàn tất điều tra; có thể review thủ công bằng dữ liệu hiện có cùng
playbook và ghi nhận giới hạn.

## Chuyển cấp cho lead

Chuyển escalated khi cần thẩm quyền hoặc đánh giá vượt phạm vi analyst, gặp bằng
chứng mâu thuẫn chưa giải quyết, hoặc không xác định được bước tiếp theo trong
quy trình mô phỏng. Lý do cần đủ để lead biết câu hỏi cần quyết định. Không viết
rằng chuyển cấp xác nhận gian lận. Case đã escalated chỉ được lead đóng. Việc
chuyển cấp không thay score, routing hoặc bằng chứng đã lưu, và không tự tạo
thêm một case khác cho cùng giao dịch.

## Kết thúc xử lý và giữ lịch sử

Khi đóng case, chọn confirmed_fraud, legitimate hoặc inconclusive dựa trên đánh
giá có căn cứ của người có thẩm quyền và ghi lý do. Từ confirmed_fraud là nhãn
quyết định mô phỏng của analyst, không tự động là ground truth huấn luyện.
Không cho LLM chọn outcome. Case đóng không nhận thêm thao tác workflow thông
thường; brief đến muộn chỉ cập nhật phần hỗ trợ và không đổi quyết định analyst.
Mỗi thao tác gửi expected_version; gặp xung đột phải tải lại và đọc audit mới.
