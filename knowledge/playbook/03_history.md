# Đối chiếu lịch sử và quản lý thông tin chưa có

Phiên bản demo-v3. Tài liệu tự soạn. Evidence có thể chứa thống kê lịch sử trong
features, nhưng không có danh sách giao dịch gốc. Kiểm tra has_history và số mẫu
trước khi diễn giải; lịch sử quan sát chưa chắc bao phủ toàn bộ hoạt động tài khoản.

## Xác định có dữ liệu lịch sử hay chưa

Trước khi so sánh với hành vi trước đây, kiểm tra hồ sơ có danh sách giao dịch
lịch sử được cung cấp hợp lệ hay không. Không suy ra lịch sử từ một transaction
ID, từ vị trí địa lý hoặc từ risk score. Không xem các giao dịch bất kỳ trong
dataset là cùng khách hàng chỉ vì chúng có category hoặc số tiền giống nhau.
Việc ghép tài khoản do scoring thực hiện bằng token; Copilot không cần nhận
token để đọc thống kê đã có trong snapshot. Không tự ghép thêm giao dịch từ
dataset. Phân biệt có thống kê tổng hợp với có danh sách giao dịch gốc và ghi
đúng phần còn thiếu thay vì luôn nói không có lịch sử.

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

## Đối soát tần suất và merchant mới

Cờ is_rapid_succession hoặc high_daily_activity là lý do đối soát, không tự chứng
minh có nhiều giao dịch gian lận. trans_today là số đếm trong ngày nguồn, không
phải cửa sổ hai mươi bốn giờ trượt. Yêu cầu mã tham chiếu, trạng thái và thời
điểm nguồn để phân biệt retry, ghi nhận trùng và các giao dịch riêng biệt. Không
coi các giao dịch này đã được cung cấp nếu evidence chỉ có số đếm tổng hợp.

merchant_first_use và category_first_use chỉ cho biết merchant hoặc danh mục
chưa xuất hiện trong lịch sử hệ thống quan sát. Khi has_history bằng không,
không gọi merchant là mới đối với khách hàng. Ngay cả khi có lịch sử, kiểm tra
độ dài và số mẫu, đối chiếu chứng từ hoặc thông tin merchant được phép bổ sung.
Không suy ra danh tính merchant hay phương thức xác thực từ category.

## Giới hạn khi chưa thể bổ sung dữ liệu

Nếu không nhận được lịch sử hoặc quyền truy cập, chuyên viên có thể ghi nhận
awaiting_info, chuyển cấp để được hướng dẫn hoặc kết thúc mô phỏng với kết quả
inconclusive theo thẩm quyền. Nêu rõ câu hỏi còn bỏ ngỏ và ảnh hưởng của chúng
đến kết luận. Thiếu dữ liệu không chứng minh giao dịch hợp lệ, cũng không chứng
minh gian lận. Giữ nguyên model score đã lưu và tách quyết định analyst khỏi nhãn
ground truth dùng đánh giá mô hình.

## Cold start và lịch sử ít mẫu

has_history bằng không nghĩa là chưa có giao dịch trước trong trạng thái hệ
thống dùng cho lần scoring. Nó không khẳng định khách hàng chưa từng giao dịch.
trans_num_per_card trong phiên bản hiện tại tính cả giao dịch đang xét; cần
phân biệt với số mẫu trước đó khi đọc thống kê. Với lịch sử ít, không mô tả
trung bình hay tỷ lệ là thói quen ổn định. Đề xuất bổ sung khoảng lịch sử phù
hợp với câu hỏi điều tra và kiểm tra nguồn ghép tài khoản ở hệ thống có quyền.
Nếu chưa bổ sung được, ghi giới hạn và tiếp tục xác minh bằng chứng độc lập;
không biến các giá trị mặc định thành chứng cứ hợp lệ hay gian lận.

## Tần suất: khoảng cách thời gian và số đếm trong ngày

time_since_last_min là khoảng thời gian so với giao dịch trước đã được hệ
thống ghi nhận; is_rapid_succession là cờ từ khoảng thời gian đó. trans_today
tính cả giao dịch hiện tại theo ngày nguồn. Không gọi số đếm này là tổng giao
dịch trong một cửa sổ thời gian khác. Đề xuất đối chiếu các mã tham chiếu,
thời điểm, số tiền và trạng thái nguồn để xác định có nhiều giao dịch riêng
biệt hay chỉ là thông điệp được gửi lại. Nếu evidence chỉ có thống kê, không
tự lập danh sách giao dịch hoặc nói đã phát hiện một chuỗi giao dịch cụ thể.

## Tần suất: phân biệt retry, trùng dữ liệu và mua nhiều lần

Retry truyền thông điệp của cùng giao dịch phải giữ nguyên định danh và nội
dung; không xem số lần giao thông điệp là số lần mua hàng. Các giao dịch có
định danh khác vẫn có thể cần đối soát với nguồn để biết có trùng nghiệp vụ
hay không. Ngược lại, hai lần mua giống số tiền chưa đủ để kết luận là bản sao.
Yêu cầu chứng từ và trạng thái xử lý được phép truy cập; ghi rõ điều kiện nào
sẽ ủng hộ từng giả thuyết. Không khẳng định tiền đã bị trừ nhiều lần khi
snapshot không có thông tin hạch toán hoặc xác nhận từ nguồn tương ứng.

## Merchant và danh mục mới trong lịch sử quan sát

merchant_first_use và category_first_use so sánh với tập merchant hoặc danh
mục từng xuất hiện trong trạng thái lịch sử, không phải danh sách merchant
rủi ro hay danh sách cấm. category_switch chỉ phản ánh thay đổi so với danh
mục của giao dịch trước; đổi danh mục là hành vi có thể bình thường. Đề xuất
đối chiếu chứng từ, loại hàng hóa hoặc dịch vụ nếu có, và cách token merchant
được tạo ở nguồn. Không suy ra merchant cụ thể từ tên category. Nếu token hóa
hoặc phạm vi lịch sử thay đổi, ghi giới hạn so sánh trước khi gọi merchant là mới.

## Lịch sử có thể bị gián đoạn hoặc khác phạm vi

Trạng thái tài khoản có thể bắt đầu từ thời điểm hệ thống được khởi tạo hoặc
từ ranh giới split trong đánh giá offline. Không mặc định đó là toàn bộ lịch
sử khách hàng. Nếu model hoặc chính sách lịch sử thay đổi, đối chiếu phiên
bản trước khi so thống kê giữa hai lần chạy. Khi tài khoản có giao dịch đến
muộn hoặc không chấm được, kiểm tra khoảng trống dữ liệu ở luồng có thẩm quyền.
Không đưa giao dịch tương lai vào lịch sử của case để làm lời giải thích có
vẻ đầy đủ hơn. Dữ liệu bổ sung về sau phải giữ thời điểm và nguồn riêng.
