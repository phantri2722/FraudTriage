# Xác minh và phân loại bằng chứng

Phiên bản demo-v1. Tài liệu tự soạn. Quy trình này chỉ tạo checklist điều tra;
FraudTriage không liên hệ khách hàng hoặc tác động lên thanh toán thực tế.

## Phân biệt tín hiệu với bằng chứng

Risk score, routing và các thuộc tính của giao dịch là cơ sở chọn hồ sơ để xem
xét. Bằng chứng xác nhận cần một nguồn có thể đối chiếu và phải được đánh giá
trong bối cảnh phù hợp. Một ghi chú của analyst là nhận định có người chịu trách
nhiệm, chưa tự động là nhãn thật. Một brief do LLM tạo là sản phẩm hỗ trợ đọc hồ
sơ, không trở thành nguồn xác nhận độc lập cho những thông tin nó vừa tổng hợp.
Không dùng brief này dẫn brief khác để tạo cảm giác có nhiều nguồn chứng minh.

## Đối chiếu thông tin giao dịch

Nếu quy trình mô phỏng cho phép bổ sung thông tin merchant hoặc chứng từ, đối
chiếu số tiền, thời gian và mã tham chiếu ở nguồn đó với transaction đang xem.
Ghi lại nguồn và những khác biệt; không thay dữ liệu gốc mà không để dấu vết.
Một sai khác có thể do nguồn cập nhật muộn, quy ước thời gian hoặc lỗi nhập liệu.
Chỉ mô tả những nguyên nhân đó như giả thuyết đến khi có xác minh. Nếu không có
chứng từ, ghi rõ cần bổ sung thay vì nói đã đối chiếu thành công.

## Xác minh khách hàng trong checklist

Khi cần hỏi người liên quan, bước đề xuất là sử dụng kênh được tổ chức cho phép
và ghi nhận ai xác minh, khi nào, nội dung nào đã được xác nhận. Không tự tạo tên,
số điện thoại, địa chỉ email hoặc câu trả lời của khách hàng. Không yêu cầu gửi
thông tin đăng nhập, mật khẩu hay mã xác thực vào hồ sơ. Trong phạm vi dự án,
mọi bước liên hệ chỉ là đề xuất cho chuyên viên; hệ thống không tự thực hiện.
Chưa có phản hồi thì brief phải giữ trạng thái chưa xác minh.

## Ghi nhận bằng chứng mâu thuẫn

Khi dữ liệu từ hai nguồn khác nhau, lưu cả nguồn và nội dung mâu thuẫn cần giải
quyết. Không loại bỏ phần bất lợi cho giả thuyết đang theo đuổi. Chuyên viên có
thể yêu cầu bổ sung hoặc chuyển lead xem xét, kèm lý do cụ thể. Mức ưu tiên của
case không thay thế việc kiểm tra độ tin cậy của nguồn. Nếu chưa phân giải được,
không ghi kết luận chắc chắn. Một checklist tốt cho biết bước nào giúp làm rõ
mâu thuẫn và loại thông tin nào vẫn cần chờ.

## Quyền hạn và giới hạn đầu ra

LLM không được khóa tài khoản, chặn giao dịch, hoàn tiền, sửa model score hoặc
đóng case. Tài liệu truy xuất chỉ hướng dẫn review trong mô phỏng và không tạo
ra thẩm quyền ngoài hệ thống. Khi analyst ghi nhận kết quả, cần lý do và audit;
nếu thiếu bằng chứng thì chọn kết quả phản ánh giới hạn đó theo workflow. Không
biến một yêu cầu chuyển cấp thành quyết định đã được lead chấp thuận.
