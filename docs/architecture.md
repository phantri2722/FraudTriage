# Kiến trúc FraudTriage

> Kiến trúc đích thống nhất: hướng sự kiện, xử lý bất đồng bộ qua message broker.

Tài liệu xác định yêu cầu và các giả định vận hành của FraudTriage để lựa chọn kiến trúc hệ thống. Các giả định mô tả tải đầu vào, thời gian đáp ứng, tính nhất quán, mức chịu lỗi và tăng trưởng dữ liệu. Chúng là cơ sở để so sánh phương án thiết kế, không phải mô tả giới hạn của một bản chạy thử. Các con số ngoài đề bài là giả định thiết kế cần được các bên thống nhất và kiểm chứng, không phải năng lực đã được đo.

## 1. Bài toán và phạm vi hệ thống

FraudTriage hỗ trợ chuyên viên nhận biết giao dịch đáng chú ý, sắp xếp thứ tự điều tra và đọc nhanh thông tin liên quan. Giá trị của hệ thống nằm ở việc đưa đúng giao dịch vào diện xem xét trong điều kiện số người điều tra có hạn. Vì vậy, chỉ dự đoán fraud hoặc không fraud là chưa đủ; hệ thống còn phải quản lý mức ưu tiên, hồ sơ điều tra và quyết định của người sử dụng.

Trong phạm vi dự án, hệ thống không kết nối ngân hàng thật, không tự chặn thanh toán, khóa tài khoản hoặc hoàn tiền. Điểm rủi ro cao là lý do để kiểm tra thêm, không phải bằng chứng khẳng định khách hàng gian lận. Quyết định kết luận và đóng hồ sơ thuộc về chuyên viên.

## 2. Yêu cầu cần đáp ứng

### 2.1. Tiếp nhận dữ liệu, chấm điểm và phân luồng

Giao dịch được gửi từ dataset hoặc simulator qua API. Trước khi gọi mô hình, hệ thống phải kiểm tra cấu trúc, kiểu dữ liệu, giá trị thiếu và các ràng buộc như số tiền, thời gian, tọa độ. Dữ liệu sai phải được trả về với trạng thái rõ ràng. Giao dịch chưa chấm điểm được không được mặc định là Low Risk.

Bài toán ML có hai nhãn đích: is_fraud bằng 0 hoặc 1. Mô hình trả về điểm rủi ro, sau đó hệ thống dùng hai ngưỡng để phân Low, Medium và High. Low được ghi nhận kết quả nhưng thông thường không tạo hồ sơ cần review; Medium được đưa vào hàng đợi xem xét; High được ưu tiên điều tra và có thể chuyển cấp. Hai ngưỡng phải chọn trên validation set, cân nhắc chất lượng phát hiện cùng năng lực review và được lưu kèm phiên bản cấu hình.

Năng lực xử lý case mỗi analyst là tham số nhóm cần xác nhận; ngưỡng Medium chọn theo tham số này, không theo throughput của ML.

### 2.2. Điều tra và hỗ trợ bằng LLM

Dashboard phải cho chuyên viên xem hàng đợi, mức ưu tiên, dữ liệu gốc, điểm rủi ro và trạng thái hồ sơ. Chuyên viên có thể ghi nhận nhận định, yêu cầu điều tra thêm, chuyển cấp hoặc kết thúc xử lý mô phỏng. Hệ thống cần lưu người thực hiện, thời gian, lý do và lịch sử thay đổi.

LLM kết hợp truy xuất tài liệu để tạo bản tóm tắt hồ sơ và danh sách bước kiểm tra. Số liệu phải lấy từ dữ liệu giao dịch đã cung cấp; hướng dẫn điều tra phải dẫn được về playbook. Khi thiếu thông tin, bản tóm tắt phải nói rõ giới hạn. LLM không được sửa kết quả ML, tự quyết định nhãn hoặc tự đóng hồ sơ. Việc tạo bản tóm tắt phải chạy tách khỏi đường xử lý scoring để lỗi hoặc độ trễ của dịch vụ LLM không làm mất kết quả phân luồng.

### 2.3. Chất lượng, truy vết và an toàn dữ liệu

Đề bài yêu cầu báo cáo PR-AUC, Precision, Recall, F1 và confusion matrix; Accuracy không phải chỉ số chính vì dữ liệu mất cân bằng. Khả năng xếp hạng được đánh giá thêm bằng Recall@Top1%, Precision@Top1% và số cảnh báo sai trong nhóm 1% giao dịch có điểm cao nhất. Đây là đánh giá offline, không có nghĩa hệ thống online luôn phải đưa đúng 1% giao dịch vào review.

Mục tiêu độ trễ là p95 không quá 500 ms cho validation, ML scoring và routing trong môi trường kiểm thử chung; thời gian tạo brief được đo riêng. Các case trong kiểm thử tích hợp phải truy vết được dữ liệu, phiên bản model và ngưỡng, kết quả phân luồng, nguồn của brief và quyết định của chuyên viên.

## 3. Giả định hệ thống làm cơ sở lựa chọn kiến trúc

### 3.1. Tải đầu vào và mức tăng trưởng

Giả định tải tăng từ 20 lên 200 giao dịch/giây trong đỉnh ngắn. Đây là giả định thiết kế, không phải số liệu thực tế do đề bài cung cấp. Khi tải tăng, có thể bổ sung worker cho từng luồng xử lý.

Tải có đỉnh ngắn hạn khiến việc nối trực tiếp mỗi request với một lần inference dễ bị phụ thuộc vào số kết nối và CPU tại thời điểm đó. Vì vậy hệ thống cần hàng đợi bền vững, cơ chế điều tiết tiếp nhận và các worker có thể tăng độc lập. Dung lượng hàng đợi phải tính theo chênh lệch giữa tốc độ đến và tốc độ xử lý trong suốt đợt tải, không chỉ theo số giao dịch trung bình.

### 3.2. Thời gian đáp ứng và cách sử dụng kết quả

Giả định bên gửi chấp nhận hợp đồng bất đồng bộ: nhận mã xác nhận sau khi yêu cầu được lưu bền vững, sau đó lấy kết quả qua API. Hệ thống hỗ trợ điều tra, không nằm trong đường quyết định cho phép thanh toán. Mục tiêu p95 từ lúc tiếp nhận đến lúc lưu kết quả scoring và routing là không quá 500 ms, bao gồm thời gian chờ hàng đợi. Thời gian tạo brief được đo riêng; brief chậm không được cản trở review.

Giả định này cho phép tách scoring khỏi kết nối HTTP và tách copilot khỏi scoring. Hàng đợi chỉ hấp thụ biến động ngắn hạn; để vẫn đạt 500 ms, năng lực worker và database phải đủ ở tải đỉnh nghiệm thu. Nếu tải vượt dải đã cấp tài nguyên, hệ thống phải công bố trạng thái quá tải hoặc giới hạn tiếp nhận, không âm thầm nhận việc rồi bỏ qua mục tiêu thời gian.

### 3.3. Tính độc lập, thứ tự và dữ liệu lịch sử

Giả định mỗi giao dịch có ID ổn định do nguồn gửi cấp; nguồn có thể retry và thông điệp có thể trùng hoặc đến muộn. Không cần thứ tự toàn cục giữa các tài khoản. Nếu đặc trưng sử dụng lịch sử, hệ thống cần bảo toàn quy tắc cập nhật trong phạm vi một tài khoản và chỉ đọc thông tin đã sẵn có tại thời điểm cần dự đoán. Cần phân biệt thời gian giao dịch với thời gian hệ thống tiếp nhận.

Vì vậy thiết kế dùng khóa chống trùng, dấu vân tay payload và account token khi cần lịch sử. Phân vùng công việc theo tài khoản phải đi cùng cơ chế đồng bộ và chính sách cho dữ liệu đến muộn; không suy ra thứ tự hoàn tất chỉ từ thứ tự thông điệp trong broker. Giả định này loại bỏ sự phụ thuộc vào một worker duy nhất cho toàn bộ hệ thống.

### 3.4. Tính nhất quán và phạm vi giao dịch dữ liệu

Giả định một yêu cầu đã được xác nhận tiếp nhận phải truy vấn lại được. Kết quả scoring và phiên bản model phải nhất quán trong kho scoring; case và audit phải nhất quán trong kho case. Giữa scoring, case và brief có thể có độ trễ đồng bộ ngắn, nhưng trạng thái trung gian phải hiển thị rõ và có thể đối soát. Chỉ được có một case nghiệp vụ cho một giao dịch theo chính sách tạo case, dù sự kiện được giao lại nhiều lần.

Đây là cơ sở chọn transaction cục bộ, transactional outbox và consumer idempotent thay cho giả định giao sự kiện đúng một lần. Không cần transaction phân tán bao trùm LLM, broker và mọi database. Đổi lại, cần theo dõi sự kiện chưa hoàn tất và tiến trình đối soát để tránh trạng thái chờ kéo dài không được phát hiện.

### 3.5. Chịu lỗi và phục hồi

Outbox cùng consumer idempotent xử lý khoảng trống giữa commit và gửi sự kiện, cũng như thông điệp bị giao lại, nên restart không buộc client đoán giao dịch đã đi tới đâu. Độ bền còn phụ thuộc replication, backup và phục hồi của broker và database; các cấu hình này phải được kiểm thử.

Vì vậy không dùng bộ nhớ của API làm nơi giữ công việc duy nhất. Broker và database phải có bản sao, xác nhận ghi phù hợp, backup và kiểm thử phục hồi. Worker xử lý lại được sau restart, retry có giới hạn và có nơi giữ thông điệp lỗi. Việc mất phản hồi sau commit được giải quyết bằng gửi lại an toàn, không bằng tạo thêm giao dịch mới.

### 3.6. Người dùng, phân quyền và năng lực điều tra

Chuyên viên thao tác qua API có phân quyền. Năng lực điều tra hữu hạn và tăng chậm hơn số giao dịch, nên không giả định mọi case đều được xử lý ngay khi tạo.

Vì vậy dịch vụ đọc cần phân trang và khả năng tăng replica, thao tác cập nhật cần kiểm tra phiên bản để tránh ghi đè, còn audit cần lưu cùng thay đổi nghiệp vụ. Hàng đợi case phải ưu tiên theo mức rủi ro, tuổi hồ sơ và quy tắc đã thống nhất. Workload và chất lượng phát hiện là căn cứ đánh giá ngưỡng, không chỉ throughput của ML.

### 3.7. Dịch vụ ngoài và cô lập lỗi

Scoring, case và copilot dùng queue và quota riêng. LLM timeout chỉ làm brief chờ hoặc lỗi, không chạm score và routing. LLM không được tự quyết định nhãn hoặc đóng case.

## 4. Quyết định kiến trúc

FraudTriage sử dụng kiến trúc xử lý bất đồng bộ qua hàng đợi bền vững, với các dịch vụ được tách theo trách nhiệm ngay từ đầu. Các thành phần gồm API tiếp nhận, broker, nhóm worker scoring, dịch vụ quản lý case và truy vấn, nhóm worker copilot, kho dữ liệu nghiệp vụ và môi trường ML offline. Scoring và tạo brief đều là công việc nền, nhưng đi qua các hàng đợi riêng vì thời gian xử lý và cách mở rộng khác nhau. Dashboard theo dõi trạng thái qua API thay vì yêu cầu một kết nối HTTP phải chờ toàn bộ quy trình.

Các service nằm trong một monorepo, mỗi service một container. Khi tải tăng, có thể bổ sung worker cho từng luồng xử lý và tăng tài nguyên database.

Không kiến trúc nào bảo đảm tăng tải vô hạn mà không điều chỉnh. Cam kết của thiết kế ở đây là giữ nguyên ranh giới thành phần và cơ chế trao đổi khi mở rộng trong một dải tải được kiểm chứng. Thay đổi nghiệp vụ, yêu cầu đồng bộ tức thời hoặc mức tải vượt năng lực của lớp lưu trữ vẫn có thể buộc phải xem lại thiết kế. Do chưa có con số tải mục tiêu từ đề bài, tài liệu không đưa ra cam kết giao dịch mỗi giây thiếu cơ sở.

### 4.1. Sơ đồ thành phần

```mermaid
flowchart LR
    SIM[Simulator] --> API[Ingestion API]
    API --> IDB[(Ingestion DB + outbox)]
    IDB --> IP[Outbox publisher]
    IP --> MQ[RabbitMQ]
    MQ --> SW[Scoring workers]
    ART[Versioned model artifact] --> SW
    SW --> SDB[(Scoring DB + outbox)]
    SDB --> SP[Outbox publisher]
    SP --> MQ
    MQ --> CC[Case event consumer]
    CC --> CDB[(Case DB + audit + outbox)]
    CDB --> CP[Outbox publisher]
    CP --> MQ
    MQ --> CW[Copilot workers]
    CW --> KB[Playbook retrieval]
    CW --> LLM[LLM provider]
    CW --> BDB[(Brief DB + outbox)]
    BDB --> BP[Outbox publisher]
    BP --> MQ
    UI[Analyst dashboard] --> Q[Query and case APIs]
    Q --> OWN[Owner APIs / event-fed read models]
    OFF[Offline training and evaluation] --> ART
```

Scoring, case và copilot sử dụng các queue và loại sự kiện riêng, không cùng nhận
mọi thông điệp. API đọc truy cập qua dịch vụ sở hữu hoặc read model đã được cập nhật
bằng sự kiện; không đọc tùy tiện bảng nội bộ bằng credentials của dịch vụ khác.
Các kho có thể đặt trên cùng cụm PostgreSQL ban đầu nhưng có schema/database và
quyền sở hữu riêng. Chuyển kho sang tài nguyên riêng không thay hợp đồng nghiệp vụ.


## 5. Thành phần và trách nhiệm

### 5.1. API tiếp nhận và hợp đồng bất đồng bộ

API kiểm tra schema và các ràng buộc đầu vào, xác thực bên gửi, áp dụng hạn mức rồi ghi yêu cầu vào kho tiếp nhận. Cùng một transaction ghi thêm bản ghi outbox để chuyển công việc sang broker. Sau khi dữ liệu đã commit bền vững, API trả HTTP 202 cùng transaction ID và địa chỉ tra cứu trạng thái. HTTP 202 chỉ có nghĩa đã tiếp nhận, không có nghĩa đã chấm điểm hoặc giao dịch hợp lệ về mặt gian lận.

Mỗi yêu cầu có khóa chống trùng và dấu vân tay nội dung. Nếu client gửi lại cùng khóa và cùng payload, API trả về bản ghi đã tồn tại; nếu cùng khóa nhưng payload khác thì báo xung đột. Unique constraint trong database xử lý trường hợp trùng đồng thời. Một outbox publisher chuyển các bản ghi đã commit sang broker và thử lại khi broker gián đoạn. Chỉ đánh dấu đã gửi sau khi nhận xác nhận bền vững từ broker; nếu gửi lại do mất xác nhận, consumer vẫn phải xử lý an toàn.

API không giữ hàng đợi nghiệp vụ chỉ trong RAM. Khi kho tiếp nhận không ghi được hoặc hệ thống đã vượt hạn mức lưu trữ và backlog được phép, API không trả xác nhận thành công giả. Phản hồi lỗi tạm thời cần chỉ rõ chính sách retry để simulator không gửi lặp vô hạn. Các replica API nằm sau bộ cân bằng tải và dùng cùng hợp đồng chống trùng.

### 5.2. Broker và các hàng đợi công việc

Broker được chọn là RabbitMQ. Scoring, case và copilot dùng các queue và quota riêng. Độ bền phụ thuộc replication, backup và phục hồi của broker và database; các cấu hình này phải được kiểm thử.

Thông điệp chứa ID, phiên bản schema, thông tin tương quan và snapshot tối thiểu cần thiết. Consumer xác nhận hoàn tất sau khi đã ghi kết quả bền vững. Thiết kế chấp nhận thông điệp được giao ít nhất một lần, vì vậy mọi consumer phải có cơ chế chống xử lý trùng. Retry có backoff, giới hạn số lần thử và phân biệt lỗi tạm thời với dữ liệu không hợp lệ. Thông điệp lỗi được giữ để truy vết và phát lại có kiểm soát.

Hàng đợi scoring không xếp ưu tiên theo mức High trước khi có score, vì lúc đó hệ thống chưa biết mức rủi ro. Ưu tiên High được áp dụng cho case và công việc hỗ trợ điều tra sau scoring. Khi một queue gần đạt giới hạn throughput đã đo, có thể chia các queue cùng loại theo khóa phân vùng được định nghĩa sẵn; không thay đổi vai trò của API, broker hoặc worker.

### 5.3. Worker chấm điểm và phân luồng

Mỗi scoring worker nạp artifact tin cậy khi khởi động, kiểm tra phiên bản đặc trưng và cấu hình ngưỡng rồi nhận công việc từ broker. Worker dùng package fraud_ml chung cho biến đổi đặc trưng và inference. Kết quả gồm score, mức Low/Medium/High, feature snapshot, phiên bản model, phiên bản ngưỡng và thời gian xử lý. Những metadata này phải đi theo kết quả để việc thay model không làm mất khả năng giải thích lần chấm điểm cũ.

Thay đổi code dùng một CatBoost với 59 đặc trưng nhân quả. Training dùng toàn bộ
nguồn train, chia theo thời gian 80/20 train/validation, và toàn bộ test để báo cáo;
ngưỡng chọn trên validation. Đây không phải xác nhận triển khai hay kết quả đo mới;
các bảng đánh giá cũ giữ nguyên phạm vi protocol/artifact của lần đo đó.
Context bắt buộc được ghi trong [hợp đồng](../contracts/README.md#required-transaction-context).
Scoring sở hữu lịch sử bền vững theo account pseudonym, chỉ dùng giao dịch đứng
trước khóa `(trans_date_trans_time, transaction_id)` hiện tại. So thời gian trước,
rồi ID theo thứ tự từ điển để xử lý các giao dịch trùng thời gian trong dataset.
Cùng thời gian với ID lớn hơn mốc account được chấm; khóa nhỏ hơn hoặc bằng mốc
thành `unscored` để review ngoại lệ, không Low và không cập nhật lịch sử.
`transaction_id` chỉ dùng xác định thứ tự/chống trùng, không bao giờ là đầu vào ML.

Worker ghi kết quả và sự kiện hoàn tất vào outbox của kho scoring trong cùng transaction, sau đó mới xác nhận thông điệp đầu vào. Consumer xử lý chống trùng để một lần giao lại không tạo thêm kết quả nghiệp vụ hoặc nhiều hồ sơ.

Giao dịch không đủ dữ liệu hoặc inference thất bại được ghi invalid hoặc unscored theo loại lỗi và được chuyển sang xử lý ngoại lệ. Không gán Low Risk để làm sạch hàng đợi. Nếu lỗi có thể khắc phục, hệ thống thử lại có giới hạn; nếu artifact lỗi trên nhiều worker, cần dừng nhận việc ở nhóm phiên bản đó và cảnh báo thay vì liên tục tạo cùng một thất bại.

### 5.4. Case, dashboard và quyết định của chuyên viên

Dịch vụ case nhận sự kiện scoring hoàn tất, cập nhật trạng thái tra cứu và tạo case cho Medium hoặc High. Case, dấu đã xử lý sự kiện và job brief được ghi nhất quán trong kho case. Low vẫn có scoring record nhưng không tạo case review thông thường. Một giao dịch có thể đã chấm điểm xong nhưng case chưa hiện trong khoảng ngắn do truyền sự kiện; giao diện phải thể hiện trạng thái đang đồng bộ thay vì báo mất giao dịch.

API đọc phục vụ dashboard, lọc theo mức ưu tiên, trạng thái và người phụ trách, luôn có phân trang. Thao tác ghi chú, chuyển cấp và đóng case đi qua dịch vụ case để kiểm tra quyền và trạng thái. Dùng khóa phiên bản hoặc cập nhật có điều kiện để tránh hai analyst ghi đè quyết định của nhau. Audit được lưu cùng thay đổi nghiệp vụ. LLM không có quyền cập nhật score, routing hoặc đóng case.

### 5.5. Worker copilot và kho kiến thức

Worker copilot đọc hàng đợi brief độc lập và truy xuất playbook. Số liệu lấy từ dữ liệu giao dịch đã cung cấp; hướng dẫn điều tra dẫn được về playbook. Brief phải truy vết được nguồn và nói rõ giới hạn khi thiếu thông tin.

LLM chỉ tạo bản tóm tắt và checklist từ thông tin được cung cấp. Timeout của nhà cung cấp chỉ làm brief chờ hoặc thất bại, không chặn scoring hay analyst review. Copilot dùng queue và quota riêng.

### 5.6. Kho dữ liệu, quyền sở hữu và ML offline

Dùng một PostgreSQL với schema tách quyền ghi để giảm chi phí vận hành. Dịch vụ không trực tiếp sửa bảng của nhau. Kết quả lưu phiên bản model và ngưỡng để truy vết. Đánh giá chất lượng ML và các chỉ số Top1% được thực hiện offline.

## 6. Luồng xử lý xuyên suốt

Bước 1: simulator gửi giao dịch; API xác thực, kiểm tra cấu trúc, chống trùng và ghi yêu cầu cùng outbox. Client nhận mã tiếp nhận sau commit và có thể tra cứu trạng thái.

Bước 2: publisher chuyển yêu cầu sang hàng đợi scoring. Worker lấy công việc, tạo đặc trưng, chạy ML, áp dụng hai ngưỡng và ghi kết quả cùng sự kiện hoàn tất. Nếu worker dừng trước khi xác nhận, công việc được giao lại và khóa chống trùng ngăn tạo kết quả lặp.

Bước 3: dịch vụ case nhận kết quả. Medium và High sinh case theo mức ưu tiên; Low chỉ được ghi nhận. Dữ liệu lỗi hoặc unscored xuất hiện trong luồng ngoại lệ. Trạng thái không được coi là hoàn tất chỉ vì một thông điệp đã được gửi đi.

Bước 4: job brief được phát sang hàng đợi copilot. Worker truy xuất tài liệu, gọi LLM và lưu bản tóm tắt có nguồn. Trong thời gian này analyst vẫn có thể đọc dữ liệu và xử lý case.

Bước 5: chuyên viên xem xét, ghi quyết định hoặc chuyển cấp qua API có phân quyền. Hệ thống lưu audit. Monitoring theo dõi toàn bộ tiến trình bằng transaction ID và correlation ID, bao gồm thời gian chờ giữa các bước.

## 7. Biện luận về lựa chọn kiến trúc

### 7.1. Tăng tải bằng cách nhân bản các thành phần đã có

Scoring và copilot là các nhóm consumer độc lập ngay từ đầu. Khi số giao dịch tăng, có thể thêm scoring worker mà không làm tăng số lời gọi LLM cho mỗi case; khi brief tồn đọng, thêm worker copilot trong phạm vi quota. API và dịch vụ đọc cũng có thể tăng replica riêng. Cơ chế tiếp nhận, hợp đồng sự kiện và luồng nghiệp vụ không thay đổi theo số replica, nên đây là mở rộng năng lực của cùng kiến trúc.

Hàng đợi hấp thụ đợt tăng tải trong giới hạn dung lượng, giúp tránh việc mọi request tranh tài nguyên inference cùng lúc. Tuy nhiên hàng đợi không tạo ra năng lực xử lý: nếu tốc độ đến duy trì cao hơn tốc độ hoàn tất, backlog vẫn tăng. Monitoring phải đo độ dài và tuổi thông điệp, còn cơ chế giới hạn tiếp nhận phải hoạt động trước khi hết tài nguyên.

### 7.2. Khoanh vùng lỗi và giữ khả năng khôi phục

Outbox giải quyết khoảng trống giữa commit dữ liệu và gửi sự kiện; consumer idempotent xử lý trường hợp giao lại. Nhờ vậy lỗi mạng hoặc worker restart không buộc client tự suy đoán giao dịch đã đi tới đâu. Các bước có trạng thái bền vững và có thể retry riêng. Sự cố LLM không làm đình trệ scoring vì hai nhóm công việc dùng queue và giới hạn tài nguyên khác nhau.

Thiết kế không dựa vào giả định mọi sự kiện được giao đúng một lần. Độ bền còn phụ thuộc cấu hình xác nhận ghi, replication, backup và phục hồi của broker cũng như database. Các điều kiện này phải được cấu hình và kiểm thử, không chỉ suy ra từ tên công nghệ.

### 7.3. Phù hợp với bản chất hỗ trợ điều tra

Đề bài cần phân loại ưu tiên và tạo hồ sơ hỗ trợ con người, không yêu cầu quyết định thanh toán tức thời. Vì vậy hợp đồng tiếp nhận bất đồng bộ phù hợp: người dùng quan tâm giao dịch có được ghi nhận, khi nào có score và case đang ở đâu. Luồng này cho phép xử lý tải lớn mà không giữ request HTTP chờ lâu. Nếu sau này sản phẩm bắt buộc quyết định đồng bộ trong đường thanh toán, đó là thay đổi yêu cầu nền tảng và cần đánh giá lại kiến trúc.

Ranh giới scoring, case và copilot cũng tương ứng với ba trách nhiệm khác nhau: ước lượng rủi ro, quản lý quyết định của con người và giải thích có nguồn. Tách quyền ghi của chúng hạn chế việc một lỗi tạo brief làm thay đổi dữ liệu quyết định. Lưu phiên bản và audit giúp nhóm tái dựng được cơ sở xử lý từng case.

### 7.4. Chi phí phải chấp nhận

Kiến trúc này cần vận hành broker, outbox, worker, trạng thái trung gian và cơ chế theo dõi sự kiện. Nhóm phải kiểm thử dữ liệu trùng, sự kiện đến muộn và lỗi từng bước. Với nhóm bốn người, nên giữ một monorepo, dùng ít loại công nghệ và thống nhất schema sớm. Không cần mỗi dịch vụ có một framework hoặc một pipeline triển khai khác nhau.

Chi phí này được chấp nhận vì yêu cầu thiết kế là có sẵn cơ chế mở rộng ngay từ đầu. Một hệ thống ít giao dịch vẫn chạy được với số replica nhỏ; tăng tải chủ yếu thay đổi số lượng và cấu hình triển khai. Cấu hình một máy chỉ phù hợp kiểm tra chức năng; nghiệm thu độ sẵn sàng phải dùng cấu hình nhiều node và thử lỗi thực tế.

## 8. Điều kiện để mở rộng mà giữ nguyên kiến trúc

Điều kiện đầu tiên là quản lý trạng thái lịch sử theo account. Hợp đồng yêu cầu
account token và thời gian nguồn; scoring lưu lịch sử bền vững, đồng bộ cập nhật
theo account và chuyển khóa `(trans_date_trans_time, transaction_id)` nhỏ hơn hoặc
bằng mốc đã lưu sang unscored. Cùng thời gian với ID lớn hơn theo thứ tự từ điển
được chấm; ID chỉ phân định thứ tự/chống trùng, không là đặc trưng ML.
Khi mở rộng worker, công việc cần phân vùng theo tài khoản cùng cơ chế đồng bộ.
Không giả định nhiều consumer tự giữ được thứ tự hoàn tất chỉ vì broker giữ thứ tự đầu vào.

Điều kiện thứ hai là quản lý tải. Hàng đợi chỉ đệm biến động ngắn; nếu tốc độ đến vượt năng lực xử lý kéo dài thì backlog tăng, nên phải giới hạn tiếp nhận trước khi hết tài nguyên.

Điều kiện thứ ba là lớp dữ liệu có đủ tài nguyên khi tải tăng. Đặc trưng lịch sử
cần phân vùng theo account. Độ bền còn phụ thuộc replication, backup và phục hồi của broker và database.

Điều kiện thứ tư là năng lực review. Nhiều worker chỉ làm score xuất hiện nhanh hơn; số analyst không tăng theo số máy. Theo dõi số case mới, tuổi case, lượng tồn và Precision/Recall của tập cần review. Mọi thay đổi ngưỡng dựa trên validation và đánh giá workload, được phê duyệt và có phiên bản; không tự thay đổi theo hidden test hoặc hạ số cảnh báo để che quá tải.

## 9. Kiểm chứng tính phù hợp

Ngân sách p95 không quá 500 ms của đề bài cần đo cho toàn bộ thời gian từ tiếp nhận đến khi kết quả scoring và routing được ghi bền vững, bao gồm thời gian chờ queue. Đo thêm độ trễ API xác nhận tiếp nhận và độ trễ có case để tránh một con số phản hồi HTTP nhanh che đi backlog dài. Brief có số đo riêng. Hệ thống bất đồng bộ không được dùng để bỏ qua mục tiêu độ trễ nghiệp vụ.

Trước khi kết luận đáp ứng, phải thống nhất tải bình thường, tải đỉnh, thời gian kéo dài của đợt tải, dung lượng lưu và yêu cầu phục hồi. Chạy thử trên API thật, ghi cấu hình máy, số replica, phiên bản artifact và dataset. Tăng tải theo bậc, thử tải đột biến và chạy dài để quan sát backlog, CPU, RAM, database, tỷ lệ lỗi và p95/p99. So sánh trước và sau khi thêm worker để biết điểm nghẽn thực sự nằm ở đâu.

Kiểm thử phục hồi cần có: broker gián đoạn, publisher gửi trùng, worker dừng sau khi ghi kết quả nhưng trước khi xác nhận, database tạm lỗi, thông điệp sai schema và LLM timeout. Kết quả mong đợi là không xác nhận giao dịch chưa lưu, không tạo case trùng, không biến unscored thành Low và không mất quyết định analyst. Cần kiểm thử backup/restore cùng giới hạn mất dữ liệu và thời gian phục hồi đã thống nhất.

Đánh giá ML vẫn thực hiện theo protocol chung, tách nhãn khỏi inference, báo cáo chất lượng nhị phân, Top1% và workload ba mức. Độ trễ thấp không bù được chất lượng phát hiện kém; ngược lại, recall cao nhưng tạo quá nhiều cảnh báo cũng không đạt mục tiêu hỗ trợ điều tra. Tính phù hợp của kiến trúc phải được đánh giá bằng cả vận hành và hiệu quả nghiệp vụ.

## 10. Cơ sở lựa chọn và phạm vi áp dụng

Kiến trúc được lựa chọn từ các yêu cầu nghiệp vụ và giả định ở mục 3: tải có đỉnh dẫn đến hàng đợi bền vững; scoring và brief có thời gian xử lý khác nhau dẫn đến các nhóm worker riêng; yêu cầu không mất dữ liệu và chấp nhận retry dẫn đến outbox và xử lý chống trùng; năng lực điều tra hữu hạn dẫn đến phân luồng và ưu tiên case. Đó là các căn cứ của quyết định thiết kế.

Các mức tải là giả định thiết kế, không phải số liệu của đề. Nếu sản phẩm cần quyết định đồng bộ trong đường thanh toán, phải đánh giá lại kiến trúc.

## 11. Hợp đồng API và sự kiện

| API đích | Hợp đồng |
| --- | --- |
| `POST /transactions` | Trả `202 Accepted` sau commit; gồm ID và đường dẫn tra cứu. Retry cùng key/payload trả bản ghi đã tồn tại, cùng key khác payload trả xung đột |
| `GET /transactions/{id}` | Trạng thái `accepted`, `processing`, `scored`, `invalid` hoặc `unscored`; score/routing/version khi có |
| `GET /cases` | Queue phân trang, lọc priority/status/assignee |
| `GET /cases/{id}` | Hồ sơ, audit được phép xem và trạng thái brief |
| API thao tác case | Nhận việc, ghi chú, chuyển cấp, đóng; kiểm tra quyền và phiên bản để tránh ghi đè |

Độ trễ trả 202 không được dùng thay độ trễ nghiệp vụ tới kết quả routing.
Case và brief có trạng thái riêng với scoring.

Envelope sự kiện tối thiểu: `event_id`, `event_type`, `schema_version`,
`occurred_at`, `transaction_id`, `correlation_id`, `causation_id` và payload hoặc
tham chiếu snapshot. Không chứa secrets hoặc nhãn ground truth. Thống nhất timezone,
encoding và chính sách tương thích schema; sự kiện không hỗ trợ phải cách ly.

Các sự kiện chính: transaction accepted, scoring completed/failed, brief
requested/completed/failed. Bên tạo brief lưu kết quả và outbox trong cùng transaction;
case service nhận sự kiện hoàn tất để cập nhật read model. Publisher chỉ đánh dấu
đã gửi sau confirm; consumer lưu inbox cùng thay đổi nghiệp vụ rồi mới ack.
Unique constraint nghiệp vụ vẫn cần ngay cả khi có inbox theo event ID.

## 12. Tổ chức mã nguồn và phân công

```text
FraudTriage/
├── backend/app/
│   ├── ingestion/       # API nhận giao dịch, idempotency, outbox
│   ├── scoring/         # Consumer, scoring orchestration, routing
│   ├── cases/           # Consumer, API, workflow, audit, read model
│   ├── copilot/         # Consumer, evidence, retrieval, LLM, brief
│   ├── auth/            # Identity, roles, dependencies
│   ├── monitoring/      # Metrics và evaluation adapters có quyền riêng
│   └── core/            # Config, DB/client utilities, logging
├── contracts/           # API/event schemas; không chứa nghiệp vụ dùng chung
├── ml/fraud_ml/         # Features, pipeline, predictor
├── ml/train.py          # Training/evaluation offline
├── frontend/
├── simulator/
├── knowledge/playbook/
├── configs/             # Model, routing và retrieval policies có phiên bản
├── deploy/              # Entrypoints, Compose, resources, migrations
└── docs/
```

Đây là cấu trúc đích. Mỗi service có entrypoint API/consumer/publisher phù hợp;
không nhất thiết phải có repository hoặc interface khi chưa cần. Router → Service
→ Repository áp dụng trong từng dịch vụ; consumer gọi application service tương tự.
Ranh giới giữa dịch vụ là API/sự kiện, không phải lời gọi Python xuyên process.
`fraud_ml` không tự truy vấn database hoặc quản lý case; scoring service sở hữu
chính sách routing và orchestration.

| Gói công việc | Trách nhiệm |
| --- | --- |
| ML, dữ liệu, simulator | Protocol, features, training/evaluation, version artifact/ngưỡng, replay/retry, nhãn trễ |
| Ingestion, scoring, nền tảng | API/idempotency, broker/outbox, scoring worker, deployment và auth utilities |
| Case và dashboard | Case consumer/workflow/audit, UI, read model, quyền và concurrency |
| Copilot | Worker, evidence/retrieval/LLM, brief/citations, retry và rubric |

Mỗi owner cung cấp migration, metrics và kiểm thử phần mình. Schema và hợp đồng
tích hợp chốt chung; publisher/inbox dùng utilities chung nhưng transaction nghiệp
vụ thuộc từng owner. Training không chia tài nguyên phục vụ ngoài kiểm soát.

Thứ tự hiện thực hóa cùng kiến trúc: contracts/schema → ingestion/outbox/broker/
scoring bền vững → case/review/audit → copilot/UI/phân quyền → fault/load testing.
Không chờ tăng tải mới thêm broker hoặc cơ chế chống trùng.
