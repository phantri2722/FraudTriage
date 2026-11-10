# Xác minh và phân loại bằng chứng

Phiên bản demo-v3. Tài liệu tự soạn. Quy trình này chỉ tạo checklist điều tra;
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

## Lập yêu cầu xác minh số tiền và chứng từ

Với nhóm số tiền, checklist cần nêu rõ đối chiếu transaction.amt với chứng từ
nguồn và thống kê lịch sử nào đang có. Yêu cầu làm rõ đơn vị tiền nếu chưa có;
không tự quy đổi hoặc gán loại tiền. Nếu phát hiện chênh lệch, ghi cả hai nguồn
và câu hỏi cần giải quyết. Tiêu chí hoàn tất bước đối chiếu là có nguồn, nội
dung đã kiểm tra và kết quả phù hợp hoặc sai khác; không phải việc cờ feature
đã bật. Khi chưa có chứng từ, viết bước yêu cầu bổ sung thay vì nói đã xác minh.

## Lập yêu cầu đối soát giao dịch liên tiếp

Với nhóm tần suất, đề xuất đối chiếu các giao dịch nguồn cùng tài khoản qua
cơ chế có quyền truy cập, mã tham chiếu và trạng thái xử lý. Mục đích là phân
biệt các lần mua riêng biệt, retry kỹ thuật và ghi nhận trùng nghiệp vụ. Nếu
chỉ có trans_today hoặc khoảng thời gian tổng hợp, nêu rõ chưa có bản ghi chi
tiết. Kết quả bước này cần ghi những giao dịch nào được xác minh là riêng biệt
và điểm nào còn chưa rõ. Không đề xuất hoàn tiền, hủy hoặc chặn thanh toán;
đó không phải quyền thực thi của hệ thống mô phỏng.

## Lập yêu cầu xác minh thời điểm và vị trí

Với nhóm thời điểm hoặc địa lý, yêu cầu đối chiếu timestamp nguồn, quy ước
múi giờ và ý nghĩa tọa độ được cung cấp. Dữ liệu merchant có thể chỉ là tọa
độ đăng ký trong nguồn; không mặc định đó là nơi chủ thẻ có mặt. Nếu kiểm tra
giao dịch trực tuyến là cần thiết, đặt thành câu hỏi yêu cầu bổ sung phương
thức thực hiện; category không tự xác nhận thiết bị hay cách xác thực. Khi
nguồn chưa làm rõ, giữ mô tả ở mức khoảng cách hoặc thời điểm cần xem xét,
không nói có hành trình bất khả thi hay giao dịch xuyên biên giới đã xác nhận.

## Lập yêu cầu xác minh merchant và danh mục

Với nhóm merchant hoặc danh mục, đối chiếu thông tin merchant và chứng từ qua
nguồn được phép, kiểm tra có khác cách mã hóa hay cách phân loại không. Không
yêu cầu LLM suy ra tên merchant từ token, category hoặc vị trí. Một merchant
chưa xuất hiện trong lịch sử hệ thống có thể là lựa chọn mua hàng hợp lệ;
điều này chỉ định hướng yêu cầu xác minh. Ghi nhận kết quả đối chiếu và thông
tin còn thiếu, không tự gán merchant vào nhóm lừa đảo hoặc suy ra khách hàng
đã bị phishing khi không có thông tin xác thực tương ứng.

## Đánh giá phản hồi và thông tin mâu thuẫn

Một phản hồi xác nhận hoặc phủ nhận giao dịch cần được chuyên viên ghi nguồn,
thời điểm và phạm vi kiểm chứng qua kênh được phép. Không coi bất kỳ văn bản
nào có chữ xác nhận là bằng chứng đã được thẩm định. Khi phản hồi mâu thuẫn
với chứng từ, giữ cả hai và chỉ rõ câu hỏi chưa giải quyết. Nếu cần lead đánh
giá, đề xuất chuyển cấp với lý do cụ thể. Không để mức risk quyết định nguồn
nào đáng tin hơn. Nếu phản hồi chưa có trong evidence, LLM chỉ được đề xuất
thu thập và phải giữ giới hạn chưa xác minh trong brief.
