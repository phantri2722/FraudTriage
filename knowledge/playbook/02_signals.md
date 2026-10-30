# Đọc tín hiệu rủi ro và đầu vào mô hình

Phiên bản demo-v1. Tài liệu tự soạn. Áp dụng cho baseline dùng amt, category và
giờ giao dịch; nếu model thay đổi phải đọc feature snapshot và model version.

## Vai trò của score và mức ưu tiên

Score là đầu ra của mô hình học từ dữ liệu huấn luyện, được routing thành Low,
Medium hoặc High bằng ngưỡng đã chọn trên validation. High giúp ưu tiên điều
tra; Medium cần review thông thường. Cả hai đều không xác nhận giao dịch là gian
lận. Không diễn giải score như xác suất đã hiệu chỉnh khi chưa có đánh giá
calibration. Không tự thay ngưỡng bằng một con số xuất hiện trong brief, tài liệu
tham khảo hay cảm nhận của chuyên viên. Phiên bản routing phải đi cùng kết quả.

## Kiểm tra số tiền

Chuyên viên có thể đối chiếu số tiền trong transaction với feature snapshot để
phát hiện nhầm dữ liệu. Chỉ từ một giao dịch đơn lẻ không thể nói số tiền vượt
thói quen của khách hàng, vượt hạn mức cá nhân hoặc bất thường so với thu nhập.
Những nhận xét đó cần lịch sử hoặc hồ sơ được phép sử dụng. Khi yêu cầu bổ sung,
nêu rõ cần khoảng thời gian lịch sử và mục đích đối chiếu. Không tự gán loại tiền
tệ nếu payload không có trường currency. Giá trị amt trong dataset phải được
trình bày như số tiền theo đơn vị nguồn chưa được xác minh.

## Kiểm tra danh mục giao dịch

Category mô tả nhóm giao dịch trong dữ liệu Sparkov. Các nhãn shopping_net,
grocery_pos hoặc gas_transport không đủ để biết merchant cụ thể, phương thức xác
thực, thiết bị hay danh tính người mua. Có thể đề xuất kiểm tra thêm chứng từ và
thông tin merchant khi nguồn hỗ trợ. Không coi một danh mục là gian lận theo mặc
định. Danh mục chưa từng xuất hiện khi huấn luyện cũng không phải bằng chứng
gian lận; đó là lý do cần xem khả năng xử lý giá trị mới của model.

## Kiểm tra thời điểm

Giờ giao dịch là một đầu vào baseline. Một giao dịch vào thời điểm ít gặp có thể
là giả thuyết để kiểm tra, nhưng chưa thể gọi là khác thói quen khi không có
lịch sử khách hàng. Chưa biết timezone thì không suy ra khách hàng đang ngủ hay
merchant ở nước khác. Có thể yêu cầu xác minh thời điểm nguồn, nhưng phải giữ
nguyên giá trị được cung cấp trong phần dữ kiện của hồ sơ. Không dùng thời gian
hệ thống tiếp nhận để thay cho thời gian sự kiện trong phân tích giao dịch.

## Trình bày giới hạn giải thích

Danh sách feature đầu vào cho biết model đã đọc gì, không cho biết mỗi feature
tăng hay giảm score bao nhiêu. Muốn nói yếu tố nào đóng góp phải có phương pháp
attribution được kiểm chứng cho đúng model và đúng lần dự đoán. Khi chưa có,
viết rằng hệ thống sử dụng những đầu vào được hiển thị và cần chuyên viên đối
chiếu thêm. Không bịa phần trăm đóng góp, ngưỡng số tiền hay quy tắc về giờ.
