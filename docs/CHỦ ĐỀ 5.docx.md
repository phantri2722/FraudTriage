# **CHỦ ĐỀ 5**

**Project:** Transaction Fraud Detection & Investigation Copilot  
**Áp dụng:** Nhóm 1, Nhóm 10 và Nhóm 11

**1\. Product Definition & Scope**  
**1.1. Mục tiêu**  
Xây dựng một hệ thống **AI-assisted Fraud Triage** hỗ trợ chuyên viên phát hiện, ưu tiên và điều tra các giao dịch thẻ có dấu hiệu gian lận trong môi trường mô phỏng.  
Hệ thống kết hợp:

* **Non-generative ML:** phân tích dữ liệu giao dịch, dự đoán nguy cơ gian lận và hỗ trợ xếp hạng ưu tiên.  
* **LLM \+ Retrieval:** tổng hợp thông tin giao dịch, những tín hiệu rủi ro và quy trình điều tra để tạo Case Brief và Investigation Checklist có căn cứ.  
* **Human oversight:** chuyên viên xem xét hồ sơ, xác minh thông tin và đưa ra quyết định xử lý.

**Giá trị mong muốn:** Phát hiện và ưu tiên được nhiều giao dịch gian lận hơn trong giới hạn năng lực điều tra, hạn chế cảnh báo sai và giảm thời gian chuyên viên cần để hiểu, đánh giá một hồ sơ.  
**1.2. Stakeholders**

* **Primary user:** Fraud Analyst – chuyên viên phân tích/điều tra gian lận.  
* **Other users:** Risk Lead – người giám sát và quản lý hoạt động xử lý gian lận.  
* **Other stakeholders:** Bên phát hành thẻ, quản trị hệ thống và bộ phận quản lý rủi ro.  
* **Affected stakeholders:** Chủ thẻ và các bên liên quan đến giao dịch.

**1.3. Scope**  
**In scope:**

* Tiếp nhận và xử lý dữ liệu giao dịch từ dataset hoặc transaction simulator.  
* Kiểm tra chất lượng dữ liệu trước khi thực hiện ML inference.  
* Sử dụng ML để tạo fraud risk score và phân luồng mức độ ưu tiên.  
* Cung cấp Dashboard và hàng đợi giao dịch cần xem xét.  
* Hiển thị giao dịch gốc, risk score và những yếu tố liên quan đến dự đoán.  
* Sử dụng RAG/LLM tạo Case Brief và Investigation Checklist có căn cứ.  
* Cho phép chuyên viên xem, ghi nhận nhận định, xử lý hoặc chuyển cấp hồ sơ.  
* Ghi nhận phản hồi, lịch sử xử lý và thông tin phục vụ truy vết.  
* Giám sát hoạt động hệ thống, phân bố dữ liệu và chất lượng mô hình.

**Out of scope:**

* Kết nối hệ thống thanh toán/ngân hàng thật.  
* Tự động chặn giao dịch, khóa thẻ/tài khoản hoặc hoàn tiền.  
* Tự động kết luận một khách hàng có hành vi gian lận.  
* Thực hiện các quy trình nghiệp vụ điều tra ngân hàng hoàn chỉnh.  
* Xác minh gian lận thực tế qua liên hệ khách hàng hoặc cơ quan chức năng.  
* Tuân thủ hoặc chứng nhận đầy đủ các quy định nghiệp vụ ngân hàng thực tế.  
* Dự báo tổng số giao dịch gian lận trong tương lai.  
* Chứng minh khả năng giảm thiệt hại tài chính trong môi trường thực.

**2\. Data & AI Tasks**  
**2.1. Non-generative ML**  
**Task bắt buộc:** Binary Transaction Fraud Classification & Risk Ranking.  
**Dataset chung:** [Credit Card Transactions Fraud Detection – Sparkov/Kaggle](https://www.kaggle.com/datasets/kartik2112/fraud-detection).  
**Input:** Dữ liệu của một giao dịch tại thời điểm phát sinh, có thể gồm:

* Thời điểm giao dịch.  
* Số tiền giao dịch.  
* Danh mục hoặc thông tin đơn vị chấp nhận thẻ.  
* Thông tin vị trí có thể sử dụng hợp lệ.  
* Các đặc trưng lịch sử giao dịch được tính từ dữ liệu có sẵn trước thời điểm cần dự đoán.

**Target:** is\_fraud (0 \= Legitimate, 1 \= Fraudulent).  
**Output:** Fraud risk score, nhãn dự báo khi áp dụng ngưỡng, model version và thông tin hỗ trợ giải thích kết quả.  
**Yêu cầu:**

* Mỗi nhóm tự huấn luyện ít nhất một baseline ML truyền thống, ví dụ Logistic Regression/Decision Tree.  
* Xây dựng và đánh giá ít nhất một giải pháp ML khác.  
* Sử dụng cùng train/validation/test protocol.  
* Đánh giá mất cân bằng lớp và so sánh với một phương pháp phát hiện đơn giản dựa trên luật.  
* Lựa chọn ngưỡng dự đoán/định tuyến dựa trên validation set.  
* Báo cáo chất lượng xếp hạng giao dịch trong giới hạn năng lực điều tra chung.  
* Phân biệt raw model score với xác suất gian lận đã được hiệu chỉnh; không mặc định một score bằng xác suất thực tế.

**Data leakage control:**

* Không sử dụng is\_fraud hoặc thông tin chỉ có sau khi giao dịch được xác nhận gian lận làm input.  
* Không sử dụng transaction ID làm tín hiệu trực tiếp để ghi nhớ nhãn.  
* Các đặc trưng lịch sử phải chỉ dựa trên dữ liệu có thể biết tại thời điểm giao dịch.  
* Không sử dụng thông tin tương lai để tính lịch sử hành vi của khách hàng.  
* Việc resampling hoặc thay đổi tỷ lệ lớp, nếu có, chỉ được áp dụng cho training data.

Các thông tin định danh trực tiếp như số thẻ, tên và địa chỉ không được mặc nhiên sử dụng làm model features. Định danh giả lập có thể phục vụ việc nhóm các giao dịch theo tài khoản để tính historical features hợp lệ.  
**2.2. Transaction Simulator**  
Hai nhóm phải xây dựng hoặc sử dụng một cơ chế mô phỏng tiếp nhận giao dịch.  
Simulator cần hỗ trợ:

* Phát lại giao dịch theo thứ tự thời gian.  
* Điều chỉnh tốc độ gửi giao dịch hoặc khối lượng kiểm thử.  
* Gửi dữ liệu qua API hoặc cơ chế tiếp nhận tương đương.  
* Tiêm lỗi đầu vào và lỗi dịch vụ.  
* Tách dữ liệu phục vụ scoring khỏi ground-truth label chỉ dùng cho evaluation.

**Lưu ý:** Nhãn gian lận có sẵn trong dataset không được hiển thị cho ML inference hoặc LLM tại thời điểm xử lý giao dịch. Khi đánh giá khả năng phát hiện theo thời gian, việc xuất hiện nhãn thật cần được mô phỏng riêng, có thể thêm độ trễ để kiểm thử monitoring.  
**2.3. Triage & Risk Assessment**  
Hệ thống phân luồng giao dịch thành ba mức:

| Mức | Ý nghĩa | Hành vi mong đợi |
| :---- | :---- | :---- |
| **Low Risk** | Không được ưu tiên điều tra | Ghi nhận kết quả scoring; không tạo case cần review thông thường |
| **Medium Risk** | Có dấu hiệu cần xem xét | Tạo case và đưa vào analyst review queue |
| **High Risk** | Cần ưu tiên điều tra | Tạo case ưu tiên cao và cho phép chuyển cấp xử lý |

Các ngưỡng phân luồng:

* Được lựa chọn dựa trên validation data, detection quality và review capacity.  
* Phải được lưu trong cấu hình có phiên bản.  
* Không được tự thay đổi dựa trên hidden test set.

Không yêu cầu hoặc cho phép tự động thực thi giao dịch tài chính. Các trạng thái phân luồng chỉ là tín hiệu trong hệ thống hỗ trợ điều tra.  
**2.4. LLM & Knowledge Base**  
LLM được sử dụng để tạo **Fraud Case Brief / Investigation Checklist**, bao gồm:

* Tóm tắt giao dịch và thông tin liên quan.  
* Trình bày risk score và các yếu tố góp phần vào dự đoán.  
* Tổng hợp một số dấu hiệu cần chuyên viên kiểm tra.  
* Đối chiếu quy trình điều tra phù hợp từ tài liệu.  
* Gợi ý các bước xác minh tiếp theo.

**Common Knowledge Base:** Sử dụng cùng một bộ Fraud Investigation Playbook giả lập do giảng viên thống nhất, có các nguyên tắc:

* Kiểm tra giao dịch bất thường.  
* Phân biệt tín hiệu nghi ngờ và bằng chứng xác nhận gian lận.  
* Kiểm tra thông tin giao dịch và lịch sử liên quan.  
* Nguyên tắc chuyển cấp và ghi nhận quyết định.  
* Những trường hợp không đủ bằng chứng để kết luận.

**Ràng buộc:**

* LLM không được quyết định nhãn gian lận hoặc thay thế kết quả ML.  
* Các số liệu, đặc điểm giao dịch và nhận định thực tế trong brief phải có căn cứ từ dữ liệu cung cấp.  
* Các hướng dẫn điều tra dựa trên playbook phải có nguồn tham chiếu.  
* Không được kết luận chắc chắn giao dịch là gian lận chỉ từ risk score.  
* Không tự tạo dữ liệu về khách hàng, lịch sử giao dịch hoặc bằng chứng điều tra.  
* Khi không đủ căn cứ, phải nêu rõ giới hạn thông tin.  
* Việc tạo LLM Brief không được làm chậm hoặc thay đổi kết quả fraud scoring/triage.

Không bắt buộc sử dụng một loại LLM, vector database hoặc phương pháp retrieval cụ thể.

**3\. Functional Requirements**

| ID | Requirement |
| :---- | :---- |
| **FR-01** | Hệ thống tiếp nhận giao dịch từ dataset/simulator, kiểm tra schema, kiểu dữ liệu, giá trị thiếu và những ràng buộc dữ liệu quan trọng trước khi thực hiện ML inference. |
| **FR-02** | Sử dụng mô hình ML tự huấn luyện để tạo fraud risk score, hỗ trợ phân loại/ranking giao dịch và cung cấp phiên bản mô hình. |
| **FR-03** | Dựa trên risk score và chính sách ngưỡng, phân luồng Low/Medium/High Risk; tạo và ưu tiên các case cần chuyên viên xem xét. |
| **FR-04** | Cung cấp Analyst Dashboard hiển thị danh sách case, mức độ ưu tiên, dữ liệu giao dịch, risk score, các tín hiệu liên quan và trạng thái xử lý. |
| **FR-05** | Sử dụng LLM kết hợp retrieval để tạo Case Brief và Investigation Checklist có căn cứ cho các case cần review. |
| **FR-06** | Fraud Analyst có thể xem hồ sơ, ghi nhận nhận định, đánh dấu cần điều tra thêm, xác nhận kết quả xử lý mô phỏng hoặc chuyển cấp; hệ thống phải lưu quyết định và phản hồi. |
| **FR-07** | Xử lý các trường hợp dữ liệu không hợp lệ, ML inference thất bại, LLM/API không khả dụng hoặc không đủ thông tin; không tự động coi giao dịch chưa phân tích được là Low Risk. |
| **FR-08** | Ghi nhận transaction ID, input/data version, model/configuration version, risk score, routing decision, nguồn dùng cho LLM brief và thao tác người dùng để phục vụ truy vết, đánh giá và giám sát. |
| **FR-09** | Cung cấp các cơ chế xác thực, phân quyền, bảo vệ thông tin giao dịch và quản lý API keys; hạn chế gửi hoặc ghi log dữ liệu định danh không cần thiết. |
| **FR-10** | Hỗ trợ thu thập metrics về chất lượng dữ liệu, ML prediction, luồng review, latency, lỗi hệ thống và thay đổi phân bố dữ liệu để phục vụ monitoring và incident analysis. |

**4\. Quality Requirements & Success Criteria**  
**4.1. Primary Product Outcome**  
**Phát hiện và ưu tiên được nhiều giao dịch gian lận trong giới hạn số case mà chuyên viên có khả năng xử lý.**  
Để đánh giá công bằng, sử dụng một **common review-capacity benchmark**:

* Ngân sách đánh giá chung: **1% tổng số giao dịch hợp lệ**.  
* Xếp hạng các giao dịch theo risk score trên cùng test set.  
* Đánh giá số lượng giao dịch gian lận được phát hiện trong nhóm 1% có điểm cao nhất.  
* Báo cáo đồng thời tỷ lệ gian lận bị bỏ sót và lượng cảnh báo sai.

Đây là chỉ tiêu đánh giá ranking offline, không đồng nghĩa hệ thống thực tế luôn có thể chọn chính xác 1% giao dịch trong tương lai. Chính sách routing online cần được đánh giá riêng bằng ngưỡng đã chọn trên validation set.  
**4.2. Quality Requirements**

| Dimension | Yêu cầu / tiêu chí đánh giá |
| :---- | :---- |
| **ML classification quality** | Báo cáo PR-AUC, Precision, Recall, F1 và confusion matrix trên cùng test set; so sánh với baseline. Không sử dụng Accuracy làm chỉ số chính. |
| **Fraud detection under capacity** | Đánh giá Recall@Top1%, Precision@Top1% và số false positives trong nhóm 1% giao dịch có điểm rủi ro cao nhất. |
| **Routing quality** | Với các ngưỡng chọn trên validation set, báo cáo tỷ lệ Low/Medium/High, Recall và Precision của tập Medium+High, lượng case cần review và hiệu quả phát hiện. |
| **Temporal correctness** | Các historical features không được sử dụng dữ liệu tương lai. Những trường hợp leakage được tiêm trong bộ kiểm thử phải được phát hiện/chặn. |
| **Data quality & fail-safe** | 100% trường hợp đầu vào sai nghiêm trọng trong bộ kiểm thử phải bị phát hiện và không được phân luồng Low Risk như giao dịch hợp lệ đã scoring. |
| **LLM quality** | Case Brief phải nhất quán với dữ liệu giao dịch và các bằng chứng được cung cấp. Mục tiêu ≥ 90% các nhận định thực tế có căn cứ trên tập đánh giá được kiểm tra theo rubric. |
| **Investigation support** | Checklist có các bước xác minh phù hợp, có nguồn từ playbook và không đưa ra kết luận hoặc thao tác nghiệp vụ ngoài phạm vi. |
| **Human oversight** | 100% quyết định kết luận/đóng case điều tra phải có thao tác của chuyên viên; ML/LLM không tự chặn giao dịch hoặc khóa tài khoản. |
| **System latency** | Mục tiêu p95 ≤ 500 ms cho luồng validation → ML scoring → routing trong môi trường kiểm thử chung, không bao gồm LLM. Đo riêng latency tạo brief. |
| **System reliability** | Xử lý được các tình huống lỗi dữ liệu, ML/API failure và LLM timeout; LLM failure không được làm mất kết quả ML/routing đã hợp lệ. |
| **Privacy & security** | Kiểm soát quyền truy cập, bảo vệ API keys và tối thiểu hóa dữ liệu gửi tới LLM; không để lộ thông tin định danh đầy đủ trên giao diện/log không cần thiết. |
| **Traceability** | Mọi case trong integration test phải truy vết được dữ liệu, model/config, routing, LLM evidence và quyết định của chuyên viên. |
| **Product/User value** | So sánh thời gian và chất lượng phân tích một case khi có và không có Case Brief; báo cáo tác động đến review workload và tỷ lệ brief hữu ích. |

**5\. Assumptions & Constraints**  
**5.1. Assumptions**

* **ASM-01 – Data:** Sparkov là dữ liệu tổng hợp đủ để xây dựng và đánh giá prototype; kết quả không tự động tổng quát hóa được sang giao dịch thật hoặc gian lận mới.  
* **ASM-02 – Feature Availability:** Có thể xác định và xây dựng các features hợp lệ tại thời điểm giao dịch. Những features yêu cầu thông tin tương lai không được phép sử dụng.  
* **ASM-03 – Ground Truth:** Dataset cung cấp nhãn is\_fraud cho offline evaluation; trong quy trình vận hành mô phỏng, nhãn này không được coi là thông tin sẵn có tức thời.  
* **ASM-04 – Human Review:** Fraud Analyst có khả năng xử lý một khối lượng case hữu hạn; năng lực xử lý được mô phỏng bằng giới hạn chung và đánh giá qua review workload.  
* **ASM-05 – Investigation Knowledge:** Có một bộ playbook/tài liệu quy trình điều tra đủ rõ để làm căn cứ cho LLM và chuyên viên.  
* **ASM-06 – Infrastructure:** Các dịch vụ ML/LLM và hạ tầng đáp ứng được môi trường thử nghiệm; khi có lỗi, hệ thống có fallback phù hợp.

**5.2. Constraints**

* Bắt buộc có **non-generative ML model tự huấn luyện \+ LLM**.  
* Sử dụng cùng dataset, train/validation/test protocol và Common Investigation Playbook.  
* Bài toán chính là fraud classification/risk ranking, không phải dự báo tổn thất tài chính thực tế.  
* Không yêu cầu tích hợp thanh toán, tài khoản ngân hàng hoặc dịch vụ xác thực thật.  
* Không tự thực thi quyết định tài chính.  
* Giới hạn compute/API budget và điều kiện kiểm thử được áp dụng thống nhất cho cả ba nhóm.  
* Phải triển khai được một hệ thống end-to-end có thể kiểm thử và demo.  
* Không sử dụng LLM thay thế bài toán phát hiện gian lận bằng ML.

**6\. Initial Risks & Required Controls**

| Failure mode | Consequence | Required control |
| :---- | :---- | :---- |
| **False Negative:** ML bỏ sót giao dịch gian lận | Gian lận không được đưa vào hàng đợi điều tra | Đánh giá Recall@capacity, phân tích false negatives, threshold evaluation |
| **False Positive / Alert Overload** | Chuyên viên quá tải, xử lý chậm hoặc bỏ qua case quan trọng | Review-capacity evaluation, prioritization, queue monitoring |
| **Temporal/Data Leakage** | Chất lượng offline cao giả tạo, mô hình hoạt động kém khi phát lại theo thời gian | Temporal split, feature availability checks, leakage tests |
| **Data Drift / Concept Drift** | Chất lượng mô hình suy giảm dù hệ thống vẫn hoạt động | Distribution monitoring, cảnh báo thay đổi, đánh giá lại với dữ liệu có nhãn |
| **Invalid/Missing Transaction Data** | Risk score sai hoặc không thể tính features | Data validation, explicit invalid/unscored state và manual fallback |
| **LLM Hallucination / Unsupported Brief** | Chuyên viên có thể đưa ra nhận định sai về giao dịch hoặc khách hàng | Grounding, kiểm tra số liệu, trích dẫn playbook, human verification |
| **Privacy/Security Failure** | Thông tin khách hàng hoặc thông tin hệ thống bị lộ | Data minimization, access control, API security và log protection |
| **ML/LLM/API Failure** | Mất kết quả scoring hoặc hồ sơ điều tra | Error handling, timeout, fallback, health monitoring |
| **Workflow/Human Failure** | Chuyên viên quá tin tưởng AI hoặc đưa ra quyết định vội vàng | Hiển thị dữ liệu gốc, decision logging, review/confirmation controls |

	