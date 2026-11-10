# Tiếp nhận và đọc hồ sơ điều tra mô phỏng

Phiên bản demo-v3. Chủ sở hữu: nhóm FraudTriage. Tài liệu tự soạn cho học phần.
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
model hiện tại có cả đặc trưng lịch sử và khoảng cách; phải đối chiếu feature
snapshot và phiên bản thực tế. Một thuộc tính được hiển thị không đồng nghĩa
thuộc tính đó đã góp phần vào dự đoán của model.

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

## Đọc evidence theo nguồn và thời điểm

Tách dữ liệu transaction, kết quả scoring, feature snapshot và giới hạn thông
tin trước khi viết nhận định. Feature snapshot là các giá trị đã tính tại lần
scoring được lưu, không phải kết quả truy vấn lịch sử hiện tại. Đối chiếu phiên
bản feature khi giải thích tên trường; cùng tên nhưng khác công thức không mặc
nhiên tương đương. Thông tin analyst bổ sung sau khi giao dịch được chấm phải
ghi là dữ liệu điều tra đến sau. Không đưa nó ngược vào mô tả đầu vào model.
Nếu không xác định được nguồn hoặc thời điểm dữ liệu sẵn có, ghi câu hỏi cần
làm rõ và tránh ghép các snapshot thành một hồ sơ có vẻ đầy đủ hơn thực tế.

## Phân biệt giá trị thiếu với giá trị không

Một trường không xuất hiện, null hoặc không đọc được không tương đương giá trị
không. Khi cờ feature không có trong snapshot, không viết rằng tín hiệu tương
ứng đã được kiểm tra và không xuất hiện. Khi có số không, vẫn cần hiểu định
nghĩa và giá trị mặc định: z-score bằng không ở cold start có thể phản ánh chưa
đủ dữ liệu để tính, không chứng minh giao dịch giống hành vi trước đây. Kiểm
tra trạng thái lịch sử cùng feature phụ thuộc lịch sử. Nếu phiên bản chưa được
hỗ trợ, dùng quy trình review chung, nêu giới hạn và yêu cầu làm rõ cấu hình.

## Xử lý chênh lệch giữa transaction và snapshot

Nếu số tiền hoặc danh mục trong transaction khác giá trị tương ứng ở feature
snapshot, ghi rõ hai đường dẫn và phiên bản liên quan. Không tự chọn một giá
trị thuận tiện rồi tiếp tục như không có mâu thuẫn. Đề xuất đối chiếu bản ghi
nguồn, lần scoring và sự kiện chiếu vào case; sai khác có thể cần xử lý kỹ thuật
trước khi diễn giải hành vi. Không tự chấm lại hoặc sửa score trong brief. Kết
quả bước này là mô tả sai khác, nguồn cần kiểm tra và người có thẩm quyền xử lý,
không phải một bản dữ liệu đã được LLM tự sửa.

## Tiếp tục review khi brief hoặc nguồn chưa sẵn sàng

Brief pending không có nghĩa giao dịch chưa scoring; brief failed không làm
score đã hợp lệ trở thành vô hiệu. Chuyên viên kiểm tra riêng trạng thái từng
phần và sử dụng dữ liệu có thể đối chiếu. Nếu kho playbook chưa được nạp hoặc
nguồn truy xuất không phù hợp, ghi thiếu hỗ trợ quy trình thay vì dẫn một nguồn
khác nghĩa. Với unscored, ưu tiên xác định nguyên nhân và luồng ngoại lệ; không
diễn giải một score giả định. Trong mọi trường hợp, giữ khả năng truy vết hồ sơ
và phân biệt bước được đề xuất với bước chuyên viên đã thực hiện.
