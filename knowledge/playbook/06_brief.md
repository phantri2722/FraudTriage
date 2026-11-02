# Soạn Case Brief và kiểm tra chất lượng

Phiên bản demo-v1. Tài liệu tự soạn cho worker copilot và chuyên viên kiểm tra
đầu ra. Brief hỗ trợ đọc hồ sơ và không thay thế quyết định của con người.

## Nội dung tối thiểu của brief

Brief cần có tóm tắt giao dịch, quan sát dựa trên evidence, checklist hành động
cần thực hiện và các giới hạn thông tin. Số tiền, danh mục, thời điểm, score,
routing cùng model version phải lấy từ snapshot của lần tạo brief. Không ghép
thông tin của một hồ sơ khác chỉ vì nó có cùng category. Không tự bổ sung tiền
tệ, tên khách hàng, merchant, thiết bị, số giao dịch trước hoặc kết quả xác minh.
Nếu một trường không có, nêu thiếu dữ liệu và chỉ đề xuất bước kiểm tra phù hợp.

## Tạo checklist có hành động rõ ràng

Mỗi mục bắt đầu bằng việc có thể thực hiện như đối chiếu, kiểm tra, yêu cầu bổ
sung, ghi nhận hoặc chuyển cấp theo thẩm quyền. Nêu mục đích của bước đó và dữ
liệu cần có. Tránh các câu giả dạng hành động nhưng thực chất kết luận như xác
nhận đây là giao dịch gian lận chỉ từ score. Phân biệt cần đối chiếu lịch sử
với đã thấy lịch sử bất thường. Khi evidence thiếu lịch sử và xác minh khách
hàng, checklist cần phản ánh hai giới hạn này mà không tạo thêm bằng chứng.

## Trích dẫn quy trình

Mỗi hướng dẫn điều tra phải dẫn document ID và chunk ID từ bộ tài liệu thực sự
đã truy xuất trong lần tạo brief. Chỉ dẫn nguồn chung chung hoặc dẫn một chunk
không có trong snapshot đều không đủ để tái kiểm tra. Nguồn hỗ trợ hướng dẫn
phải chứa nội dung phù hợp với hành động; có ID hợp lệ chưa chứng minh nội dung
được hỗ trợ. Chuyên viên cần đọc đoạn trích trước khi dựa vào nó. Không dùng
tài liệu quy trình để chứng minh một dữ kiện riêng của giao dịch đang điều tra.

## Thông tin chưa đủ và lỗi dịch vụ

Khi thiếu căn cứ để kết luận, ghi rõ điều chưa biết và bước nào có thể giúp bổ
sung. Nếu OpenAI timeout, hết quota hoặc trả cấu trúc không hợp lệ, hệ thống có
thể retry có giới hạn rồi ghi brief failed. Scoring và case review vẫn tiếp tục.
Không thay một brief lỗi bằng văn bản giả giống kết quả thành công. Một hồ sơ
không có brief vẫn phải truy vấn được dữ liệu gốc, score và audit để chuyên viên
làm việc. Việc tạo lại cần có dấu vết và không ghi đè quyết định của analyst.

## Rubric đánh giá thủ công

Người review kiểm tra riêng tính đúng số liệu, mức đầy đủ của giới hạn, độ liên
quan của checklist, khả năng đọc lại trích dẫn và việc tránh kết luận vượt dữ
kiện. Đầu ra JSON đúng schema chỉ vượt qua kiểm tra cấu trúc. Cần kiểm tra cả
brief ở case High, Medium và unscored, cùng các trường hợp không có lịch sử hoặc
tài liệu không liên quan. Lưu nhận xét và ví dụ thất bại để cải thiện prompt;
không tuyên bố chất lượng cao chỉ vì một lần gọi model đã trả lời thành công.
