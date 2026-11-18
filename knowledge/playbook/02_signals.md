# Đọc tín hiệu rủi ro và đầu vào mô hình

Phiên bản demo-v3. Tài liệu tự soạn. Áp dụng cho model có feature snapshot được
lưu theo phiên bản. Cờ feature là quy tắc tính đầu vào, không phải attribution
hoặc nhãn gian lận; khi model thay đổi phải đọc snapshot và model version.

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

Giờ giao dịch là một đầu vào model. Một giao dịch vào thời điểm ít gặp có thể
là giả thuyết để kiểm tra, nhưng chưa thể gọi là khác thói quen khi không có
lịch sử khách hàng. Chưa biết timezone thì không suy ra khách hàng đang ngủ hay
merchant ở nước khác. Có thể yêu cầu xác minh thời điểm nguồn, nhưng phải giữ
nguyên giá trị được cung cấp trong phần dữ kiện của hồ sơ. Không dùng thời gian
hệ thống tiếp nhận để thay cho thời gian sự kiện trong phân tích giao dịch.

## Xác minh địa lý và khoảng cách

Khi snapshot có unusual_location hoặc is_impossible_travel, kiểm tra định nghĩa
feature, khoảng cách merchant và khoảng thời gian giữa các giao dịch trước khi
diễn giải. Tọa độ merchant không xác nhận vị trí thực tế của chủ thẻ. Cờ tốc độ
trong model là phép xấp xỉ, không phải bằng chứng khách hàng đã di chuyển với
tốc độ đó. Kiểm tra thứ tự sự kiện, độ chính xác tọa độ, múi giờ nguồn và giao
dịch trực tuyến nếu có thông tin được xác minh. Nếu chỉ có thống kê khoảng cách,
yêu cầu dữ liệu nguồn thay vì khẳng định giao dịch ở quốc gia khác. Khi lịch sử
ít hoặc thiếu, nêu giới hạn so sánh vị trí với hành vi trước đây.

## Giới hạn attribution

Danh sách feature đầu vào cho biết model đã đọc gì, không cho biết mỗi feature
tăng hay giảm score bao nhiêu. Muốn nói yếu tố nào đóng góp phải có phương pháp
attribution được kiểm chứng cho đúng model và đúng lần dự đoán. Khi chưa có,
viết rằng hệ thống sử dụng những đầu vào được hiển thị và cần chuyên viên đối
chiếu thêm. Không bịa phần trăm đóng góp, ngưỡng số tiền hay quy tắc về giờ.

## Số tiền: đọc chênh lệch so với lịch sử quan sát

Khi có amt_mean_card, amt_std_card và amt_zscore, đối chiếu với has_history và
số mẫu trước khi mô tả chênh lệch. Trung bình và độ lệch chuẩn là thống kê của
lịch sử hệ thống đã xử lý, không phải thu nhập, hạn mức hay mức chi tiêu được
khách hàng xác nhận. unusual_amount chỉ cho biết quy tắc feature đã bật. Nó
không giải thích mức đóng góp vào score và không xác định mục đích mua hàng.
Đề xuất kiểm tra chứng từ và phạm vi lịch sử; nếu có điều kiện, đối chiếu nhóm
danh mục tương ứng. Nếu lịch sử quá ít hoặc độ phân tán nhỏ, nêu độ nhạy của
phép so sánh thay vì gọi số tiền chắc chắn bất thường đối với khách hàng.

## Số tiền: kiểm tra các giải thích thay thế

Số tiền cao hơn các giao dịch trước có thể xuất phát từ mua hàng không thường
xuyên, thanh toán gộp hoặc khác biệt cách ghi nhận. Đây chỉ là giả thuyết để
xác minh, không được mô tả là lý do thực tế khi chưa có chứng từ. Yêu cầu đối
chiếu nội dung đơn hàng, số tiền nguồn và mã tham chiếu theo phạm vi được phép.
Nếu chứng từ phù hợp, ghi nó hỗ trợ điều gì và còn câu hỏi nào chưa được trả
lời; không tự hạ risk. Nếu không có chứng từ hoặc các nguồn mâu thuẫn, giữ
trạng thái chưa xác minh và đề xuất bổ sung hoặc chuyển cấp có lý do.

## Thời điểm: ban đêm không đồng nghĩa khác thói quen

is_night mô tả khoảng giờ theo công thức feature và đồng hồ nguồn. user_night_rate
chỉ có ý nghĩa khi có đủ lịch sử; night_anomaly có thể nhạy ở cold start vì tỷ
lệ mặc định không thay cho lịch sử đã quan sát. Không diễn giải múi giờ không
rõ thành giờ ngủ của chủ thẻ hoặc giờ đóng cửa merchant. Đề xuất kiểm tra thời
gian giao dịch gốc và quy ước nguồn, rồi mới xem có thể đối chiếu hành vi trước
đây hay không. Hoạt động ban đêm có thể hợp lệ; nếu không có dữ liệu xác minh,
chỉ ghi đây là thời điểm cần xem xét, không khẳng định đã lệch thói quen.

## Địa lý: giới hạn của tọa độ và phép tính tốc độ

distance_km là khoảng cách từ tọa độ đầu vào tài khoản đến tọa độ merchant;
dist_from_last_trans so sánh tọa độ merchant giữa các giao dịch. Hai giá trị
không phải cùng một đại lượng. Không suy ra quốc gia, chuyến đi hoặc nơi ở
hiện tại từ khoảng cách. km_per_hour và is_impossible_travel của phiên bản
feature hiện tại dùng thời gian được xấp xỉ, không đo vận tốc di chuyển thực.
Yêu cầu đối chiếu thứ tự, thời gian nguồn và ý nghĩa tọa độ trước khi lập giả
thuyết. Nếu chưa có danh sách giao dịch gốc, ghi chưa đủ căn cứ dựng hành trình.

## Phối hợp nhiều tín hiệu trong cùng case

Khi số tiền, thời điểm và vị trí cùng cần xem xét, tách câu hỏi xác minh cho mỗi
nhóm nhưng dùng lại các bước chung như đối chiếu chứng từ. Không cộng số cờ bật
thành xác suất gian lận. Các feature như high_amt_night hoặc rapid_high_amt có
thể dùng lại thông tin của các feature thành phần, nên không coi chúng là các
bằng chứng độc lập. Ưu tiên các bước có thể làm rõ nhiều giả thuyết cùng lúc,
ghi giới hạn còn lại và giữ nguyên score/routing. Không suy ra một loại thủ
đoạn cụ thể chỉ từ việc nhiều cờ cùng xuất hiện.
