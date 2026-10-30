# Tiếp nhận và đọc hồ sơ điều tra mô phỏng

Phiên bản demo-v1. Chủ sở hữu: nhóm FraudTriage. Tài liệu tự soạn cho học phần.
Áp dụng khi giao dịch đã có mã tiếp nhận và được phân luồng cần chuyên viên xem xét.

## Xác định trạng thái trước khi đọc điểm

Chuyên viên bắt đầu bằng việc xem trạng thái xử lý. Accepted có nghĩa dữ liệu đã
được tiếp nhận bền vững; trạng thái này chưa cung cấp kết quả đánh giá rủi ro.
Scored cho phép đọc score và routing đi kèm. Unscored có nghĩa hệ thống chưa có
kết quả mô hình sử dụng được; cần kiểm tra nguyên nhân kỹ thuật hoặc chuyển luồng
ngoại lệ. Không chuyển một hồ sơ unscored thành Low để làm ngắn hàng đợi. Khi
brief đang chờ hoặc thất bại, chuyên viên vẫn có thể xem dữ liệu và thực hiện review.

## Kiểm tra tính nhất quán của hồ sơ

Đối chiếu transaction ID trong màn hình với hồ sơ đang xử lý, thời điểm tiếp nhận,
phiên bản model và phiên bản routing. Các thông tin này mô tả đúng lần chấm điểm
đang được xem. Nếu có hai cửa sổ cùng mở, tải lại hồ sơ trước khi ghi quyết định.
Khi số phiên bản hồ sơ đã thay đổi, đọc thay đổi và audit mới rồi mới gửi lại thao
tác; không tự ghi đè bằng nội dung cũ. Một hồ sơ có thể chấm điểm xong trước khi
case được đồng bộ, nên cần phân biệt độ trễ truyền sự kiện với dữ liệu bị mất.

## Đối chiếu dữ liệu gốc

Kiểm tra số tiền có được cung cấp và có ý nghĩa theo schema; kiểm tra category là
danh mục trong dữ liệu nguồn, không phải tên riêng của merchant. Thời gian giao
dịch Sparkov được giữ theo đồng hồ nguồn và không có timezone. Không tự đổi sang
giờ Việt Nam hoặc coi nó là UTC. Tọa độ có thể xuất hiện trong hồ sơ gốc nhưng
baseline chỉ dùng số tiền, danh mục và giờ giao dịch. Một thuộc tính được hiển
thị không đồng nghĩa thuộc tính đó đã góp phần vào dự đoán của model.

## Xử lý lỗi chất lượng dữ liệu

Khi thấy thông tin thiếu, sai định dạng hoặc khác nguồn, ghi rõ trường dữ liệu,
giá trị quan sát và điều cần xác minh. Không thay một giá trị thiếu bằng một giả
định thuận tiện. Không đưa nhãn ground truth vào nội dung gửi scoring hoặc brief.
Trường hợp cùng transaction ID nhưng payload khác phải được xử lý như xung đột,
không coi là giao dịch mới. Việc sửa dữ liệu nguồn cần quy trình có chủ đích và
dấu vết; retry mạng phải giữ nguyên ID cùng nội dung để không tạo nhiều hồ sơ.

## Kết quả của bước tiếp nhận

Đầu ra mong đợi là hồ sơ đúng giao dịch, trạng thái rõ ràng, dữ liệu có thể đối
chiếu và danh sách điểm còn thiếu. Chưa cần kết luận có gian lận. Nếu không thể
xác định dữ liệu nào đáng tin, ghi nhận chưa đủ căn cứ và yêu cầu bổ sung trước
khi đánh giá sâu. Mọi mô tả trong brief cần phân biệt dữ liệu đã nhận, kết quả
scoring, giả thuyết cần kiểm tra và thông tin chưa có.
