# Kế hoạch monitoring và đánh giá liên tục sau deploy

Trạng thái: đề xuất triển khai, chưa thay đổi runtime. Ngày lập: 16/11/2026.

Cập nhật phạm vi 19/11/2026: bỏ đề xuất duyệt hai người. Một analyst/lead xác nhận
kết luận là đủ; kết luận và bản điều chỉnh có hiệu lực ngay, giữ audit. Không yêu cầu
mã tham chiếu bằng chứng. Các đoạn về hàng chờ duyệt, cấm tự duyệt, duyệt độc lập
và API adjudications bên dưới là đề xuất cũ đã bị hủy; xem `monitoring.md` cho luồng hiện hành.

Đã triển khai bản đơn giản trong mã nguồn: xem [hướng dẫn sử dụng và phạm vi thực tế](monitoring.md).
Theo yêu cầu giữ code đơn giản, dùng dashboard/DB/Prometheus hiện có, không thêm
Grafana/Alertmanager/exporter. Các mục nâng cao bên dưới vẫn là định hướng,
không phải tuyên bố mọi tính năng đã được bật trên production.

## 1. Mục tiêu và phạm vi

Xây dựng vòng lặp: **vận hành → thu thập phản hồi → xác minh → đánh giá → cải tiến → kiểm tra trước phát hành**.

Theo dõi độc lập ba câu hỏi:

1. Hệ thống có chạy ổn định, đúng thời gian và chi phí không?
2. Scoring có đưa đúng giao dịch vào hàng chờ điều tra không?
3. Copilot có lấy đúng tài liệu và viết brief có căn cứ, hữu ích không?

Giả định MVP: “người dùng” là analyst/lead đang đăng nhập dashboard. Nếu mở cho khách hàng cuối, bổ sung luồng tiếp nhận xác nhận giao dịch theo tài khoản được phép truy cập; phản hồi khách hàng là nguồn bằng chứng để điều tra, chưa tự trở thành nhãn xác thực.

## 2. Những gì đã có trong repository

| Thành phần | Hiện có | Cần bổ sung |
| --- | --- | --- |
| Quyết định điều tra | Đóng case với `confirmed_fraud`, `legitimate`, `inconclusive`; reason, actor, version, audit | Nguồn bằng chứng, trạng thái duyệt nhãn, lịch sử sửa nhãn |
| Dashboard | Analyst/lead, claim, note, escalate, close | Đánh giá nguồn retrieval, đánh giá brief, hàng chờ duyệt feedback |
| Scoring | Score, risk, feature/model/routing version, timestamp, latency, correlation ID | Tổng hợp chất lượng theo cohort, lấy mẫu giao dịch Low |
| Copilot | `job_id`, evidence/prompt/raw response, citations, index, retrieval plan, version, usage, latency | Feedback gắn đúng lần sinh và chunk; snapshot ứng viên đủ để replay |
| Monitoring | Prometheus profile; `/metrics` ở ingestion/cases có số record, outbox pending/age | HTTP/worker/broker metrics, dashboard, alert, chất lượng và chi phí |
| Evaluation | `evaluate_rag.py`, `score_chunk_retrieval.py`, bộ phát triển 31 ca | Chấm snapshot production, gold được duyệt, tập kiểm tra độc lập |

Lưu ý kiến trúc: scoring/copilot là worker, không có HTTP API riêng. Không giả định scrape hai API hiện tại đã quan sát được toàn bộ pipeline. Low không mở case; `unscored` là lỗi xử lý cần theo dõi riêng.

## 3. Thiết kế trải nghiệm thu thập phản hồi

### 3.1. Giao dịch có fraud hay không

Tận dụng form đóng case hiện có, giữ ba lựa chọn:

- Gian lận theo đánh giá chuyên viên.
- Giao dịch hợp lệ theo đánh giá chuyên viên.
- Chưa đủ căn cứ.

Bổ sung loại bằng chứng: xác minh khách hàng, kết quả điều tra, đối soát/chargeback hoặc nguồn khác; tham chiếu hồ sơ và thời điểm có bằng chứng. Chỉ lưu tham chiếu được phép, tránh đưa dữ liệu nhạy cảm vào ô nhận xét.

Tách `outcome` nghiệp vụ khỏi `verified_label` dùng cho evaluation. Analyst đóng case tạo đề xuất nhãn; người có quyền duyệt xác minh rồi mới đưa vào tập đánh giá. `inconclusive` và chưa có nhãn không được quy thành hợp lệ. Có thể ghi nhãn sửa sau khi case đóng bằng bản ghi mới, giữ liên kết bản cũ; không sửa mất audit hoặc score gốc.

Để giảm việc người chấm bị ảnh hưởng bởi score/brief, giao một phần mẫu kiểm định cho reviewer độc lập, ẩn dự đoán và brief trong lần nhận định đầu.

### 3.2. Retrieval lấy nguồn có phù hợp không

Trong khu vực nguồn của Case Brief, hiển thị đúng đoạn đã được đưa vào model. Cho đánh giá từng chunk:

- `2`: trực tiếp hỗ trợ bước điều tra của case.
- `1`: liên quan một phần, chưa đủ hoặc chưa cụ thể.
- `0`: không liên quan hoặc không áp dụng cho case.
- Chưa đánh giá: trạng thái riêng, không mặc định là `0`.

Cho chọn lý do: sai chủ đề, sai điều kiện áp dụng, tài liệu lỗi thời, trùng nội dung, thiếu hướng dẫn quan trọng. Điểm tích cực có thể kèm câu nguồn và bước điều tra được hỗ trợ, tương thích rubric chunk hiện có.

Ở cấp toàn bộ retrieval, thêm “Có thiếu hướng dẫn cần thiết không?” với `có/không/chưa rõ`; nếu có, mô tả bước còn thiếu và chọn nguồn đúng nếu biết. Cần giao diện tìm trong đúng phiên bản playbook để reviewer tìm nguồn bị bỏ sót. Chỉ chấm sáu chunk đã hiển thị chưa xác định được toàn bộ nguồn liên quan trong kho.

Ghi nhận lượt mở nguồn có thể bổ sung tín hiệu sử dụng; không coi click là bằng chứng nguồn đúng.

### 3.3. Brief có đúng và hữu ích không

Đặt hai câu hỏi riêng: “Brief có hữu ích cho điều tra không?” và “Có nhận định sai hoặc thiếu căn cứ không?”. Cho chọn lỗi: sai dữ kiện, dẫn nguồn không hỗ trợ nhận định, thiếu bước cần thiết, hướng dẫn không phù hợp, diễn đạt khó hiểu; có ô đề xuất sửa.

Một nguồn phù hợp vẫn có thể bị LLM diễn giải sai. Vì vậy điểm retrieval, điểm brief và kết luận fraud được lưu riêng. Mọi feedback phải gắn với `brief_job_id` cụ thể; brief sinh lại không kế thừa điểm của brief trước.

## 4. Dữ liệu, API và quyền sở hữu

MVP dùng PostgreSQL hiện có. Cases sở hữu phản hồi của người dùng; Copilot tiếp tục sở hữu snapshot thực thi. Không cho runtime ghi chéo schema.

| Bảng đề xuất trong schema `cases` | Nội dung chính |
| --- | --- |
| `feedback_submissions` | ID, transaction/case ID, brief job ID nếu có, actor lấy từ phiên đăng nhập, target, rating, reason codes, comment, timestamp, idempotency key, bản ghi bị thay thế |
| `retrieval_judgments` | Submission ID, index ID, chunk ID/hash, grade, topic/checklist cần hỗ trợ, câu nguồn, missing-guidance |
| `label_reviews` | Outcome gốc, nhãn đề xuất/được duyệt, evidence source/reference, observed/effective time, reviewer, trạng thái pending/approved/rejected/disputed, bản ghi trước |
| `review_assignments` | Transaction ID, lý do chọn mẫu, cohort, xác suất chọn mẫu, ngày giao, reviewer, trạng thái hoàn thành |
| `evaluation_runs` | Dataset/snapshot hash, evaluation code và judge/rubric version, sampling policy, cửa sổ dữ liệu, trạng thái, đường dẫn báo cáo, metric và số mẫu |

ID/chunk phải được xác minh thuộc brief/index đã lưu. Không nhận actor, quyền duyệt hoặc nội dung nguồn do client tự khai là sự thật. Nhận xét được coi là dữ liệu chưa tin cậy; không tự chèn vào system prompt.

Các endpoint dưới đây là thiết kế mới, chưa tồn tại:

| Endpoint | Mục đích |
| --- | --- |
| `POST /cases/{id}/feedback` | Gửi đánh giá brief hoặc retrieval; bắt buộc job ID cho feedback Copilot |
| `GET /cases/{id}/feedback` | Đọc feedback và trạng thái duyệt theo quyền |
| `GET /reviews/assignments` | Hàng chờ kiểm định, có thể chứa giao dịch Low chưa có case |
| `POST /reviews/assignments/{id}/labels` | Nộp nhận định cho giao dịch được phân công |
| `POST /reviews/labels/{id}/adjudications` | Người có quyền duyệt/chốt hoặc đánh dấu bất đồng |
| `GET /monitoring/quality` | Đọc số liệu tổng hợp cho dashboard lead |

Giữ `POST /cases/{id}/actions` để đóng case. Bổ sung tạo đề xuất nhãn trong cùng transaction khi close; có thể backfill outcome cũ thành đề xuất pending, không tự duyệt.

Yêu cầu API: RBAC/CSRF như hiện tại; kiểm tra quyền trên case/assignment; giới hạn nội dung; chống gửi trùng và xung đột phiên bản. Người gửi không tự duyệt nhãn của mình. Gửi lại cùng idempotency key/payload trả bản ghi cũ; payload khác trả conflict. Sửa feedback tạo revision, số liệu chỉ tính revision hiện hành tại thời điểm chốt báo cáo.

Job tổng hợp chạy theo lịch với role chỉ đọc các bảng nguồn cần thiết và chỉ ghi bảng evaluation của Cases. Dữ liệu tổng hợp chuẩn bị trước, không join toàn bộ lịch sử mỗi lần Prometheus scrape. Nếu sau này thêm consumer/event cho feedback, phải đăng ký contract và đi qua Outbox/Inbox; MVP chưa cần thêm event hoặc service.

## 5. Thu thập mẫu và kiểm soát chất lượng nhãn

Hai luồng song song: feedback tự nguyện từ dashboard và mẫu chủ động được giao review. Báo cáo tách hai luồng vì nhóm tự nguyện có thể thiên về ca gặp vấn đề.

- Thu thập outcome của mọi case đã đóng, nhưng vẫn ghi rõ tỷ lệ case chưa hoàn tất.
- Lấy mẫu ngẫu nhiên theo tầng Low/Medium/High, thêm tầng cold start/has history và nhóm giao dịch khi đủ lưu lượng. Cấu hình khởi đầu: 1% Low, giới hạn 50 mẫu/ngày; điều chỉnh theo khả năng review.
- Khi áp dụng quota, lưu xác suất chọn thực tế của thiết kế lấy mẫu, kể cả bước giới hạn mẫu. Không mặc định mọi mẫu đều có xác suất 1%.
- Assignment Low tham chiếu snapshot giao dịch bất biến, không cần đổi risk hoặc mở case nghiệp vụ. Bổ sung view có quyền đọc cần thiết cho người được giao kiểm định.
- Theo dõi mẫu được giao, mẫu đã review, mẫu có nhãn xác thực, mẫu chưa có kết quả. Mẫu không hoàn thành review có thể tiếp tục gây thiên lệch dù đã biết xác suất lấy mẫu.
- Kiểm định chéo khoảng 10% nhãn và tất cả bất đồng nghiêm trọng; lead phân xử. Tỷ lệ là cấu hình vận hành ban đầu.

Tập nhãn được duyệt chia theo thời gian và tránh trùng tài khoản giữa các tập khi phù hợp. Giữ một tập nghiệm thu độc lập, không dùng để chỉnh prompt/reranker/ngưỡng. Bộ 31 ca hiện tại tiếp tục là regression phát triển, không thay cho nghiệm thu mới.

## 6. Chỉ số và nhịp đánh giá

### 6.1. Vận hành: liên tục

- Throughput, HTTP error rate, p50/p95/p99 API latency.
- Thời gian từ accepted đến scored; accepted đến brief terminal; thời gian chờ queue, outbox age, retry, dead-letter, worker heartbeat và tỷ lệ unscored.
- Retrieval/rerank/generation latency riêng; fallback, validator failure, provider error, token usage và chi phí ước tính theo phiên bản bảng giá.
- Review backlog, tuổi case chưa xử lý, thời gian hoàn tất điều tra.

Không dùng thời gian trả HTTP 202 thay cho thời gian scoring hoàn tất. Worker cần instrumentation riêng: metrics endpoint nội bộ hoặc exporter đọc trạng thái bền vững; heartbeat cho từng worker, RabbitMQ metrics cho queue. Histogram độ trễ phải ghi ở nơi thực thi hoặc exporter có checkpoint chống đếm lặp.

Prometheus giữ số liệu tổng hợp với label hữu hạn như service/stage/status/risk. Case ID, user ID, chunk ID và prompt thuộc PostgreSQL/log/trace, tránh label có cardinality không giới hạn, theo [hướng dẫn Prometheus](https://prometheus.io/docs/practices/naming/).

### 6.2. Chất lượng scoring: hàng ngày, báo cáo tuần

Định nghĩa mục tiêu dự đoán: **cần review** khi risk Medium/High theo routing version đã lưu. Lập confusion matrix trên giao dịch scored có nhãn fraud/legitimate đã duyệt; theo dõi unscored riêng, kèm số fraud phát hiện trong luồng ngoại lệ.

Đo precision của hàng chờ review, tỷ lệ cảnh báo sai trong các cảnh báo đã xác minh, fraud bị bỏ sót trong mẫu Low, PR-AUC và recall khi dữ liệu cho phép. Hiển thị chính xác mẫu số: tỷ lệ cảnh báo sai trong cảnh báo là `FP/(TP+FP)`, khác false-positive rate `FP/(FP+TN)`.

Chỉ có nhãn case đã đóng thì báo cáo chất lượng **trên nhóm được review**, không công bố recall toàn hệ thống. Khi có mẫu đại diện và nhãn đủ hoàn chỉnh, ước lượng theo trọng số nghịch đảo xác suất chọn mẫu; ghi rõ giả định về mẫu chưa có nhãn, số mẫu và khoảng tin cậy. PR-AUC/recall từ feedback tự nguyện không đại diện mặc nhiên cho production.

Gom cohort theo ngày giao dịch/prediction, model và routing version; đánh giá lại khi nhãn đến muộn. Cửa sổ quan sát ban đầu 30 ngày, cần điều chỉnh theo thời gian xác minh thực tế. Công bố label coverage/label delay và trạng thái provisional/final; nhãn chưa đến không tính là negative.

Theo dõi thêm missing feature, phân bố score/risk, `has_history`, amount/category và feature drift so với baseline. Drift là tín hiệu điều tra, không tự chứng minh model đã giảm chất lượng.

### 6.3. Retrieval và brief: hàng ngày trên mẫu, tổng kết tuần

| Nhóm | Metric | Điều kiện diễn giải |
| --- | --- | --- |
| Feedback | Tỷ lệ hữu ích, tỷ lệ lỗi theo loại, tỷ lệ người phản hồi | Kèm số brief đã được xem/đánh giá; không suy ra độ đúng từ lượt click |
| Retrieval | Precision@k theo grade, với k thực tế; default k=6 | Muốn điểm đầy đủ phải chấm đủ các chunk được chọn; thiếu nhãn báo coverage hoặc khoảng điểm |
| Retrieval | MRR/nDCG, coverage các bước điều tra | Cần rubric và relevance judgments đủ cho phạm vi so sánh; nêu rõ nếu chỉ có nhãn một phần |
| Retrieval | Recall@k | Cần tập nguồn liên quan được thẩm định cho đúng case/index; nhãn của riêng top-k không đủ |
| Brief | Tỷ lệ nhận định có căn cứ, lỗi dữ kiện, citation support, thiếu bước | Dựa trên kiểm định người và judge được hiệu chuẩn riêng |
| Tự động | Các metric Ragas hiện có và lỗi evaluator/judge | Kết quả proxy, không thay nhãn chuyên gia; lỗi chấm không quy thành 0 |

Precision nhị phân có thể dùng grade >=1, đồng thời báo tỷ lệ grade=2 để không che nguồn chỉ liên quan một phần. Không áp đặt mọi brief phải có sáu chunk nếu chính sách retrieval thay đổi.

Phân biệt Recall@k dựa trên gold chunk với Context Recall của Ragas. Bản LLM Context Recall dùng reference để đánh giá mức bao phủ thông tin; chỉ bổ sung khi có reference đã duyệt, theo [tài liệu Ragas](https://docs.ragas.io/en/stable/concepts/metrics/available_metrics/context_recall/).

Chấm **snapshot đã thực sự phục vụ người dùng**, không chạy pipeline mới rồi gán điểm cho brief cũ. Tái sử dụng cách ánh xạ input/hash ở `evaluation/inputs.py`; bổ sung chế độ đọc production snapshots vì `scripts/evaluate_rag.py` hiện phục vụ chạy pipeline đánh giá. Chọn ngẫu nhiên tối đa 20 brief/ngày làm mẫu judge ban đầu; chấm bổ sung ca bị phản hồi xấu thành nhóm riêng. Lưu judge/model/rubric version, cost và trạng thái lỗi; reviewer người kiểm tra một phần để phát hiện judge lệch.

## 7. Truy vết và dashboard

Liên kết: `transaction_id → scoring run/model/routing → case → brief job/index/prompt/retrieval versions → feedback revision → verified label → evaluation run`.

Giữ nội dung/hash/order các chunk đã phục vụ, snapshot evidence và cấu hình. ID ứng viên hiện có chưa đủ để replay nếu nội dung index bị thay/xóa; cần giữ index bất biến hoặc snapshot ứng viên kèm rank/score của từng nhánh. Feedback không được cập nhật ngược snapshot dự đoán.

Tạo ba trang dashboard:

1. **Vận hành**: sức khỏe service/worker/broker, lỗi, latency, queue, chi phí.
2. **Fraud quality**: precision, mẫu Low, nhãn đến muộn, coverage, model/routing cohort; metric thiếu điều kiện hiển thị “chưa đủ dữ liệu”.
3. **RAG quality**: feedback, lỗi theo topic/index/prompt, nguồn thường không phù hợp, checklist bị thiếu; drill-down có phân quyền tới trace và feedback.

Đề xuất dùng Prometheus + Grafana + Alertmanager cho vận hành; dashboard hiện tại đọc API tổng hợp cho nghiệp vụ và hàng chờ review. Chưa cần thêm nền tảng observability khác trong MVP. Dữ liệu lưu UTC, giao diện hiển thị Asia/Ho_Chi_Minh.

## 8. Cảnh báo và hành động

Các ngưỡng dưới đây là cấu hình thử ban đầu, chưa phải SLO đã kiểm chứng; hiệu chỉnh sau 1–2 tuần có baseline.

| Tín hiệu | Ngưỡng đề xuất | Hành động |
| --- | --- | --- |
| Worker mất heartbeat | >2 phút khi dự kiến hoạt động | Kiểm tra container/process, broker và backlog |
| Queue/outbox tồn lâu | Oldest >60 giây trong 5 phút | Tìm consumer chậm, retry, lỗi DB; không replay mù |
| Dead-letter | Có event mới | Điều tra event/correlation và lỗi contract |
| Unscored | >1% trong 15 phút, tối thiểu 100 giao dịch | Kiểm tra input/history/model/artifact |
| Scoring latency | p95 >500 ms trong 10 phút, đủ mẫu | Điều tra queue/worker/DB; 500 ms là mục tiêu hiện có, chưa được chứng nhận |
| Rerank fallback | >5% trên ít nhất 100 lượt | Kiểm tra provider, schema, latency; xem chất lượng fallback |
| Chất lượng giảm | Giảm >5 điểm phần trăm so baseline, ít nhất 100 mẫu so sánh cùng cohort/rubric | Reviewer xác nhận và xem khoảng tin cậy trước quyết định rollback |
| Vi phạm nghiêm trọng đã xác minh | Brief bịa bằng chứng hoặc đề nghị vượt quyền | Ưu tiên điều tra, có thể tắt Copilot tạm thời theo runbook |

Tách cảnh báo vận hành tức thời và báo cáo chất lượng theo lô. Deduplicate/cooldown cảnh báo; nêu rõ người trực nhận và runbook trước khi bật production. Không tự đổi threshold hoặc deploy lại từ điểm judge.

## 9. Vòng lặp cải tiến có kiểm soát

Mỗi tuần phân loại ca xấu: thiếu nguồn → bổ sung playbook; có nguồn nhưng không vào pool → sửa query/retriever; có trong pool nhưng bị loại → sửa reranker; nguồn đúng nhưng brief sai → sửa prompt/validator; scoring sai → kiểm tra feature/threshold/model.

Tạo tập regression từ lỗi đã duyệt và replay candidate trong môi trường đánh giá riêng. So sánh cùng snapshot, corpus version và budget khi cô lập một thay đổi; khi đổi corpus phải ghi rõ phạm vi thay đổi. Giữ kết quả replay candidate tách khỏi điểm của lần phục vụ thực tế.

Chỉ đưa nhãn xác thực vào dữ liệu train đã version hóa sau kiểm tra chất lượng và rò rỉ dữ liệu. Không học online trực tiếp từ nút đánh giá. Model/threshold/prompt/index mới qua evaluation, staging và phát hành có version; giữ artifact/config/index tương thích để rollback. LLM tiếp tục không sửa scoring hoặc tự đóng case.

Quyền đọc snapshot/prompt/feedback theo vai trò. Bật audit khi duyệt/sửa/export; xác định retention theo loại dữ liệu trước vận hành thật. Bản MVP có thể đề xuất 90 ngày cho trace chi tiết và 12 tháng cho tổng hợp, nhưng phải được chủ dự án chốt theo nhu cầu, chính sách dữ liệu và khả năng lưu trữ. Backup/restore phải bao gồm feedback, nhãn và index cần đối chiếu.

## 10. Lộ trình và tiêu chí nghiệm thu

Ước lượng bốn tuần cho nhóm nhỏ; điều chỉnh theo người thực hiện và lưu lượng, không coi bốn tuần là đủ để có nhãn xác thực đến muộn.

| Giai đoạn | Công việc | Kết quả nghiệm thu |
| --- | --- | --- |
| Tuần 1 — thu feedback | Migration, API/RBAC/idempotency, form nguồn/brief, tạo đề xuất nhãn khi close | Một case có thể lưu độc lập outcome, grade từng chunk và lỗi brief; feedback gắn đúng job/index; retry không đếm trùng |
| Tuần 2 — xác minh và lấy mẫu | Hàng chờ duyệt nhãn, assignment Low, sửa nhãn có lịch sử, lưu sampling probability | Reviewer xử lý được Low chưa có case; inconclusive/pending không thành negative; bất đồng được phân xử |
| Tuần 3 — quan sát và tổng hợp | Worker/broker metrics, job đánh giá snapshot, version/hash, dashboard/alert | Trace nối đủ prediction–feedback–evaluation; job chạy lại không nhân bản; lỗi judge và thiếu nhãn hiện rõ |
| Tuần 4 — kiểm chứng vòng lặp | Gold ban đầu, regression, so sánh một thay đổi retrieval/prompt, diễn tập rollback | Có báo cáo cùng rubric/cohort, một lỗi thật đi hết vòng feedback→sửa→đánh giá; khôi phục bản cũ được kiểm chứng |

Thay đổi chính: `frontend/src/main.js`, `backend/app/cases/{models,router,service}.py`, migration mới, module API/review/evaluation mới, instrumentation tại scoring/copilot/broker, `deploy/prometheus.yml`, cấu hình dashboard/alert và script đánh giá snapshot. Chọn số migration kế tiếp khi triển khai, không sửa migration đã áp dụng.

Kiểm tra cần thiết khi triển khai: quyền truy cập và giả mạo actor, gửi trùng/xung đột, feedback sai job/chunk/index, sửa nhãn và nhãn đến muộn, lấy mẫu Low, mẫu số/coverage/trọng số, replay khác version, job tổng hợp chạy lại, worker chết/provider lỗi và restore dữ liệu. Chạy bộ test liên quan, migration/schema-permission checks và smoke của repository; kế hoạch này chưa triển khai hoặc chạy các kiểm tra đó.

**Ưu tiên MVP:** feedback từng nguồn + feedback brief + nhãn fraud được duyệt + lấy mẫu Low + dashboard có số mẫu/coverage. Sau khi dữ liệu đáng tin mới mở rộng judge và tối ưu tự động.
