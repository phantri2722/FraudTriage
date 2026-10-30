# Đối chiếu lịch sử và quản lý thông tin chưa có

Phiên bản demo-v1. Tài liệu tự soạn. Lịch sử tài khoản không có trong evidence
mặc định của copilot; các mục dưới đây là hướng dẫn yêu cầu và xác minh bổ sung.

## Xác định có dữ liệu lịch sử hay chưa

Trước khi so sánh với hành vi trước đây, kiểm tra hồ sơ có danh sách giao dịch
lịch sử được cung cấp hợp lệ hay không. Không suy ra lịch sử từ một transaction
ID, từ vị trí địa lý hoặc từ risk score. Không xem các giao dịch bất kỳ trong
dataset là cùng khách hàng chỉ vì chúng có category hoặc số tiền giống nhau.
Nếu không có account token cùng cơ chế ghép dữ liệu đáng tin, ghi rõ chưa có cơ
sở đối chiếu theo tài khoản. Brief cần nói thiếu lịch sử thay vì tự điền hành vi.

## Yêu cầu bổ sung có mục đích

Yêu cầu dữ liệu phải nêu câu hỏi cần trả lời: số tiền có khác khoảng giao dịch
thường gặp, thời gian có phù hợp hoạt động đã biết, hay có giao dịch lặp cần đối
soát. Chỉ yêu cầu thông tin cần cho câu hỏi đó và qua kênh được phép. Ghi lại
nguồn, khoảng thời gian, thời điểm dữ liệu sẵn có và hạn chế chất lượng. Dữ liệu
đến sau có thể hữu ích cho điều tra nhưng không được mô tả như một feature đã
có lúc scoring. Tách rõ đánh giá mô hình tại thời điểm giao dịch với review sau đó.

## Thứ tự sự kiện và dữ liệu đến muộn

Khi có lịch sử, sắp xếp theo thời gian sự kiện và xem tính trùng lặp. Việc nhận
thông điệp trước không bảo đảm giao dịch xảy ra trước. Các bản sao do retry phải
được nhận diện trước khi tính tần suất, tổng tiền hoặc khoảng cách thời gian.
Không đưa một giao dịch trong tương lai vào đặc trưng lịch sử của giao dịch quá
khứ. Khi chưa thống nhất timezone hoặc không phân giải được thứ tự, đánh dấu
giới hạn đó; không tạo ra một chuỗi hành vi chính xác giả tạo.

## Các giả thuyết cần kiểm tra độc lập

Các lần thanh toán tương tự có thể là mua sắm thông thường, ghi nhận trùng,
retry ở hệ thống thanh toán hoặc hoạt động đáng ngờ. Một cụm giao dịch gần nhau
chỉ trở thành cơ sở điều tra sau khi xác minh cùng tài khoản, trạng thái và nguồn.
Không đặt số lượng giao dịch giả định vào brief để minh họa rồi coi đó là dữ
kiện. Trong báo cáo, trình bày mỗi giả thuyết cùng bằng chứng cần bổ sung và điều
kiện có thể bác bỏ nó. Không chọn giả thuyết gian lận chỉ vì case có ưu tiên High.

## Khi dữ liệu không được bổ sung

Nếu không nhận được lịch sử hoặc quyền truy cập, chuyên viên có thể ghi nhận
awaiting_info, chuyển cấp để được hướng dẫn hoặc kết thúc mô phỏng với kết quả
inconclusive theo thẩm quyền. Nêu rõ câu hỏi còn bỏ ngỏ và ảnh hưởng của chúng
đến kết luận. Thiếu dữ liệu không chứng minh giao dịch hợp lệ, cũng không chứng
minh gian lận. Giữ nguyên model score đã lưu và tách quyết định analyst khỏi nhãn
ground truth dùng đánh giá mô hình.
