# Soạn Case Brief và kiểm tra chất lượng

Phiên bản demo-v3. Tài liệu tự soạn cho worker copilot và chuyên viên kiểm tra
đầu ra. Brief hỗ trợ đọc hồ sơ và không thay thế quyết định của con người.

## Nội dung tối thiểu của brief

Brief cần có tóm tắt giao dịch, quan sát dựa trên evidence, checklist hành động
cần thực hiện và các giới hạn thông tin. Số tiền, danh mục, thời điểm, score,
routing cùng model version phải lấy từ snapshot của lần tạo brief. Không ghép
thông tin của một hồ sơ khác chỉ vì nó có cùng category. Không tự bổ sung tiền
tệ, tên khách hàng, merchant, thiết bị, số giao dịch ngoài snapshot hoặc kết quả xác minh.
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

## Viết quan sát từ feature và topic được chọn

Mỗi quan sát cần trỏ đến evidence_paths hỗ trợ đúng nội dung câu. Nhóm amount,
frequency, time, geography hoặc merchant_category chỉ xác định chủ đề nên
kiểm tra, không phải kết quả điều tra. Nếu chưa tính attribution, không dùng
nhóm này để nói nguyên nhân model chấm điểm cao. Khi có feature lịch sử,
chỉ mô tả trong phạm vi thống kê được cung cấp; không dựng danh sách giao
dịch gốc. Các giới hạn về lịch sử và xác minh phải phản ánh case thực tế,
không sao chép một câu thiếu lịch sử cho mọi hồ sơ.

## Checklist khi case có nhiều chủ đề

Gộp các bước giống mục đích và nguồn, như yêu cầu cùng một chứng từ cho nhóm
số tiền và merchant, để tránh lặp. Giữ các bước riêng khi chúng trả lời câu
hỏi khác nhau, như kiểm tra retry và kiểm tra ý nghĩa tọa độ. Không bỏ bước
xác minh chỉ vì một nhóm không nằm trong giới hạn nhóm được truy xuất. Khi
nguồn chưa hỗ trợ bước cần thiết, nêu giới hạn thay vì gắn citation gần nghĩa
cho đủ. Checklist phải thể hiện dữ liệu cần có, mục đích và điều kiện chuyển
cấp; không biến nó thành danh sách kết luận hoặc thao tác tài chính.

## Phân biệt nguồn quy trình với dữ kiện của case

Một đoạn playbook giải thích cách kiểm tra giao dịch ban đêm không chứng minh
case đang xét xảy ra ban đêm. Dữ kiện đó phải đến từ evidence. Ngược lại,
feature is_night không thay cho nguồn hướng dẫn quy trình. Khi một câu vừa
mô tả dữ kiện vừa đề xuất bước làm, kiểm tra riêng hai phần. Tài liệu tham
khảo, tình huống giả định hoặc brief khác không được dùng để lấp trường thiếu
của case. Không sao chép số liệu, merchant hay kết quả xác minh từ ví dụ vào
nhận định. Chỉ cite các chunk thực sự được đưa vào lần tạo brief đó.

## Rà soát thiếu sót và kiểm soát thiên lệch kết luận

Người chấm cần kiểm tra cả nhận định thiếu căn cứ lẫn bước cần thiết bị bỏ
sót. Brief ngắn, không nói sai nhưng thiếu các bước xác minh vẫn chưa đủ hữu
ích. Tìm các khả năng giải thích thay thế đã được giữ ở mức giả thuyết, thay
vì chỉ tìm chi tiết ủng hộ gian lận. Đọc lại giới hạn về lịch sử ít mẫu, dữ
liệu vị trí và thời gian nguồn. Đánh dấu riêng citation tồn tại nhưng không
hỗ trợ nội dung. Lưu lỗi cụ thể với evidence và đoạn nguồn đối chiếu; không
gọi bộ ví dụ hoặc đầu ra do LLM tự tạo là gold đã được kiểm chứng.
