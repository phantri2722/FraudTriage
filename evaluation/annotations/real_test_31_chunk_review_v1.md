# Đáp án chunk theo từng giao dịch — bản rà soát nháp

31 ca đã dùng trong phát triển; trợ lý rà soát, chưa được chuyên gia nghiệp vụ duyệt.
Không phải holdout hoặc gold độc lập. Không dùng nhãn fraud hay đầu ra reranker để tạo đáp án.
Người rà soát từng thấy một số đầu ra trong hội thoại; chưa có quy trình chấm mù độc lập.

Mỗi ca có một lựa chọn tham khảo tối đa sáu chunk và các phương án thay thế đúng nội dung.
Không ép đủ sáu; không lấy toàn bộ chunk của một nhóm. Chunk chung không thay thế coverage của chủ đề cụ thể.
Chỉ các chunk được liệt kê là đã gán nhãn: 2 = trực tiếp; 1 = bổ trợ/có điều kiện; 0 = loại có lý do.
Các chunk khác là **chưa gán nhãn**, không phải không liên quan. Chưa tính Recall@6 toàn kho.

| STT | Case | Nhóm cần kiểm tra | Có điều kiện | Chunk tham khảo |
| --- | --- | --- | --- | --- |
| 1 | [mltest-0932430b945fbb96](#case-01) | frequency | — | C31, C42, C36, C38, C40 |
| 2 | [mltest-b152dc8557e9992c](#case-02) | general_review | — | C37, C12, C17, C38, C40 |
| 3 | [mltest-df1db47d35c9b47e](#case-03) | frequency, time, merchant_category | — | C31, C42, C20, C44, C38, C36 |
| 4 | [mltest-803c4760e0f98742](#case-04) | time | — | C20, C43, C38, C36, C40 |
| 5 | [mltest-cb9ceba9562c2359](#case-05) | time, merchant_category | — | C20, C33, C44, C43, C38, C36 |
| 6 | [mltest-a7f4ea74b91bcb84](#case-06) | frequency, merchant_category | amount | C31, C42, C33, C44, C36, C38 |
| 7 | [mltest-c822a468864018b4](#case-07) | frequency, time, merchant_category | — | C31, C42, C20, C44, C38, C36 |
| 8 | [mltest-42da20e38bfc6af0](#case-08) | frequency, time, merchant_category | amount | C42, C20, C44, C18, C38, C36 |
| 9 | [mltest-a0800912cfd1db2f](#case-09) | amount, frequency, time, merchant_category | — | C41, C32, C44, C20, C38, C36 |
| 10 | [mltest-2a494137744cd9df](#case-10) | amount, frequency, geography, time, merchant_category | — | C41, C28, C43, C38, C36, C40 |
| 11 | [mltest-523372b449213e3e](#case-11) | amount, frequency, time, merchant_category | — | C18, C41, C28, C20, C38, C36 |
| 12 | [mltest-51f122f07961866d](#case-12) | frequency, merchant_category | — | C31, C42, C33, C44, C38, C36 |
| 13 | [mltest-5621192ac1649d39](#case-13) | amount, frequency, geography, time, merchant_category | — | C41, C28, C43, C38, C36, C40 |
| 14 | [mltest-ed6fdefa3d042f1e](#case-14) | general_review | — | C37, C14, C24, C36, C38 |
| 15 | [mltest-a6e0c279077b24f1](#case-15) | general_review | amount | C37, C18, C41, C12, C38, C40 |
| 16 | [mltest-c9b2b95c570dc937](#case-16) | frequency, time, merchant_category | — | C31, C42, C20, C44, C38, C36 |
| 17 | [mltest-caffba2b1895a7df](#case-17) | frequency, time | — | C31, C42, C20, C38, C36 |
| 18 | [mltest-555a340796a32b98](#case-18) | amount, frequency, time, merchant_category | — | C18, C41, C28, C20, C38, C36 |
| 19 | [mltest-ba5d1037d6c52a42](#case-19) | amount, frequency, time, merchant_category | — | C41, C19, C28, C20, C38, C36 |
| 20 | [mltest-0dcbff12f59039f1](#case-20) | general_review | — | C30, C08, C04, C37, C38, C36 |
| 21 | [mltest-18d3b58e9f01a9e7](#case-21) | amount, frequency, geography, time, merchant_category | — | C41, C28, C43, C19, C38, C36 |
| 22 | [mltest-46ba4ac78a5a7cb9](#case-22) | amount, frequency, geography, time, merchant_category | — | C41, C28, C43, C18, C38, C36 |
| 23 | [mltest-43ed81bb5ddd264f](#case-23) | general_review | — | C37, C12, C24, C38, C36 |
| 24 | [mltest-272d6fb40f4a7a03](#case-24) | general_review | — | C37, C14, C24, C36, C38 |
| 25 | [mltest-308760cd860f616d](#case-25) | time, merchant_category | amount | C20, C44, C18, C43, C38, C36 |
| 26 | [mltest-becb8d2577e32887](#case-26) | time | — | C20, C43, C38, C36, C40 |
| 27 | [mltest-dfd7bdb656809d33](#case-27) | time, merchant_category | — | C20, C33, C44, C38, C36 |
| 28 | [mltest-d80f3c431e1feac3](#case-28) | time | amount | C20, C43, C18, C41, C38, C36 |
| 29 | [mltest-58ca045528b45037](#case-29) | frequency | — | C31, C42, C38, C36, C40 |
| 30 | [mltest-a4e255513c3087aa](#case-30) | frequency, time, merchant_category | — | C31, C42, C20, C44, C38, C36 |
| 31 | [mltest-1372b3e68510010d](#case-31) | frequency | — | C31, C42, C38, C36, C40 |

<a id="case-01"></a>
## 1. mltest-0932430b945fbb96

Dữ liệu giao dịch nguồn: `{"amt": 21.21, "category": "health_fitness", "trans_date_trans_time": "2020-07-14T16:42:24"}`.

21,21 vào 16:42; lịch sử có 83 giao dịch trước. Bốn giao dịch trong ngày nhưng cách giao dịch trước 145,27 phút: cần đối soát số đếm, không gọi là chuỗi dồn dập. Số tiền thấp hơn trung bình, địa lý không lệch; category_switch=1 nhưng merchant/category_first_use đều 0.

**Nhu cầu bắt buộc và đoạn đáp ứng:**

- **frequency**: Đối chiếu bốn giao dịch theo ngày nguồn với mã tham chiếu/trạng thái; phân biệt các lần mua với retry/trùng nghiệp vụ, không suy diễn từ khoảng cách 145 phút. Nguồn chấp nhận: C31, C42, C28. C31 giải thích đúng cửa sổ ngày; C42 nêu nguồn và trạng thái cần đối soát; chỉ đoạn tần suất của C28 áp dụng.
  Evidence: `features.trans_today=4.0`, `features.time_since_last_min=145.26666666666668`, `features.high_daily_activity=1.0`.

**Lựa chọn tham khảo và lý do từng chunk:**

| Chunk | Mục | Grade | Hỗ trợ | Lý do và đoạn nguồn |
| --- | --- | ---: | --- | --- |
| [C31](#chunk-c31) | Tần suất: khoảng cách thời gian và số đếm trong ngày | 2 | frequency | C31 giải thích đúng cửa sổ ngày; C42 nêu nguồn và trạng thái cần đối soát; chỉ đoạn tần suất của C28 áp dụng. Nguồn: “trans_today tính cả giao dịch hiện tại theo ngày nguồn.” Nguồn: “Đề xuất đối chiếu các mã tham chiếu, thời điểm, số tiền và trạng thái nguồn để xác định có nhiều giao dịch riêng biệt hay chỉ là thông điệp được gửi lại.” |
| [C42](#chunk-c42) | Lập yêu cầu đối soát giao dịch liên tiếp | 2 | frequency | C31 giải thích đúng cửa sổ ngày; C42 nêu nguồn và trạng thái cần đối soát; chỉ đoạn tần suất của C28 áp dụng. Nguồn: “Mục đích là phân biệt các lần mua riêng biệt, retry kỹ thuật và ghi nhận trùng nghiệp vụ.” |
| [C36](#chunk-c36) | Phân biệt tín hiệu với bằng chứng | 1 | bổ trợ/có điều kiện | Chưa có chứng từ/xác minh khách hàng; tách tín hiệu cần review khỏi bằng chứng xác nhận. Nguồn: “Risk score, routing và các thuộc tính của giao dịch là cơ sở chọn hồ sơ để xem xét.” |
| [C38](#chunk-c38) | Xác minh khách hàng trong checklist | 1 | bổ trợ/có điều kiện | Chỉ đề xuất xác minh qua kênh được phép và ghi nguồn; evidence chưa có phản hồi khách hàng. Nguồn: “Chưa có phản hồi thì brief phải giữ trạng thái chưa xác minh.” |
| [C40](#chunk-c40) | Quyền hạn và giới hạn đầu ra | 1 | bổ trợ/có điều kiện | Checklist là đề xuất; không tự chặn/hoàn tiền/sửa score/đóng case hoặc coi đề xuất chuyển cấp là đã được duyệt. Nguồn: “LLM không được khóa tài khoản, chặn giao dịch, hoàn tiền, sửa model score hoặc đóng case.” |

**Phương án thay thế/bổ sung đã xem:**

- [C28](#chunk-c28) — Đối soát tần suất và merchant mới: C31 giải thích đúng cửa sổ ngày; C42 nêu nguồn và trạng thái cần đối soát; chỉ đoạn tần suất của C28 áp dụng.

**Không ưu tiên cho ca này:**

- [C41](#chunk-c41) — Lập yêu cầu xác minh số tiền và chứng từ: Không có chênh lệch số tiền cần ưu tiên: amt_zscore=-0,494.
- [C44](#chunk-c44) — Lập yêu cầu xác minh merchant và danh mục: Đổi category không phải merchant/danh mục lần đầu; hai cờ first_use đều 0.
- [C20](#chunk-c20) — Thời điểm: ban đêm không đồng nghĩa khác thói quen: Giờ 16, không có câu hỏi ban đêm.
- [C16](#chunk-c16) — Xác minh địa lý và khoảng cách: distance_zscore=-1,888 và không bật cờ địa lý.

<a id="case-02"></a>
## 2. mltest-b152dc8557e9992c

Dữ liệu giao dịch nguồn: `{"amt": 17.26, "category": "gas_transport", "trans_date_trans_time": "2020-07-23T11:53:38"}`.

17,26 gas_transport lúc 11:53, lịch sử có 68 giao dịch trước; số tiền z=-0,317, ba giao dịch/ngày cách nhau 629,58 phút, địa lý z=0,220, không merchant/category mới. High không đủ để tự tạo một nhóm bất thường.

**Nhu cầu bắt buộc và đoạn đáp ứng:**

- **general_review**: Đối chiếu giao dịch/chứng từ gốc và giữ câu hỏi tại sao hồ sơ cần review ở mức chưa có attribution; không suy ra tín hiệu cụ thể từ High. Nguồn chấp nhận: C37, C04. C37 chỉ rõ đối chiếu nguồn, số tiền, thời gian và mã tham chiếu; C04 là phương án thay thế để đọc đúng dữ liệu nguồn.
  Evidence: `transaction.amt=17.26`, `transaction.category="gas_transport"`, `risk="high"`, `score=0.9832130640716077`, `features.has_history=1.0`, `features.trans_num_per_card=69.0`.

**Lựa chọn tham khảo và lý do từng chunk:**

| Chunk | Mục | Grade | Hỗ trợ | Lý do và đoạn nguồn |
| --- | --- | ---: | --- | --- |
| [C37](#chunk-c37) | Đối chiếu thông tin giao dịch | 2 | general_review | C37 chỉ rõ đối chiếu nguồn, số tiền, thời gian và mã tham chiếu; C04 là phương án thay thế để đọc đúng dữ liệu nguồn. Nguồn: “đối chiếu số tiền, thời gian và mã tham chiếu ở nguồn đó với transaction đang xem.” |
| [C12](#chunk-c12) | Vai trò của score và mức ưu tiên | 1 | bổ trợ/có điều kiện | Đọc risk/score theo phiên bản routing; không coi score là xác nhận gian lận hoặc xác suất đã hiệu chỉnh. Nguồn: “Không diễn giải score như xác suất đã hiệu chỉnh khi chưa có đánh giá calibration.” |
| [C17](#chunk-c17) | Giới hạn attribution | 1 | bổ trợ/có điều kiện | Chưa có attribution nên không giải thích feature nào gây ra score, đặc biệt khi các cờ chủ đề không giải thích được mức ưu tiên. Nguồn: “Danh sách feature đầu vào cho biết model đã đọc gì, không cho biết mỗi feature tăng hay giảm score bao nhiêu.” |
| [C38](#chunk-c38) | Xác minh khách hàng trong checklist | 1 | bổ trợ/có điều kiện | Chỉ đề xuất xác minh qua kênh được phép và ghi nguồn; evidence chưa có phản hồi khách hàng. Nguồn: “Chưa có phản hồi thì brief phải giữ trạng thái chưa xác minh.” |
| [C40](#chunk-c40) | Quyền hạn và giới hạn đầu ra | 1 | bổ trợ/có điều kiện | Checklist là đề xuất; không tự chặn/hoàn tiền/sửa score/đóng case hoặc coi đề xuất chuyển cấp là đã được duyệt. Nguồn: “LLM không được khóa tài khoản, chặn giao dịch, hoàn tiền, sửa model score hoặc đóng case.” |

**Phương án thay thế/bổ sung đã xem:**

- [C04](#chunk-c04) — Đối chiếu dữ liệu gốc: C37 chỉ rõ đối chiếu nguồn, số tiền, thời gian và mã tham chiếu; C04 là phương án thay thế để đọc đúng dữ liệu nguồn.

**Không ưu tiên cho ca này:**

- [C41](#chunk-c41) — Lập yêu cầu xác minh số tiền và chứng từ: Không dùng High để biến số tiền thấp thành bất thường.
- [C42](#chunk-c42) — Lập yêu cầu đối soát giao dịch liên tiếp: Ba giao dịch/ngày, khoảng cách hơn mười giờ, không có tín hiệu tần suất.
- [C44](#chunk-c44) — Lập yêu cầu xác minh merchant và danh mục: Hai cờ first_use đều 0.
- [C16](#chunk-c16) — Xác minh địa lý và khoảng cách: Không có bất thường vị trí hoặc vận tốc trong snapshot.

<a id="case-03"></a>
## 3. mltest-df1db47d35c9b47e

Dữ liệu giao dịch nguồn: `{"amt": 1.92, "category": "personal_care", "trans_date_trans_time": "2020-07-23T23:19:59"}`.

1,92 personal_care lúc 23:19; chín giao dịch/ngày, cách trước 328,53 phút; merchant_first_use=1 nhưng category_first_use=0 trên 214 giao dịch trước. Night rate khoảng 32,7%, không phải bằng chứng lệch thói quen. Low không xóa các nhu cầu xác minh này.

**Nhu cầu bắt buộc và đoạn đáp ứng:**

- **frequency**: Đối soát chín giao dịch trong ngày, không gọi là chín lần mua dồn dập vì chưa có giao dịch nguồn và khoảng cách trước hơn năm giờ. Nguồn chấp nhận: C31, C42, C28. Đoạn số đếm/ngày và yêu cầu mã tham chiếu trả lời đúng câu hỏi này.
  Evidence: `features.trans_today=9.0`, `features.time_since_last_min=328.53333333333336`.
- **time**: Đối chiếu timestamp 23 giờ và timezone nguồn; không coi ban đêm là bất thường so với thói quen đã xác nhận. Nguồn chấp nhận: C20, C43. C20 có giới hạn night_rate và hướng dẫn kiểm tra giờ nguồn; C43 hỗ trợ hành động xác minh thời gian.
  Evidence: `transaction.trans_date_trans_time="2020-07-23T23:19:59"`, `features.is_night=1.0`, `features.user_night_rate=0.32710280373831774`.
- **merchant_category**: Xác minh merchant chưa thấy trong lịch sử quan sát; không gọi category personal_care là mới. Nguồn chấp nhận: C33, C44, C28. C33 phân biệt merchant/category, C44 nêu chứng từ/cách mã hóa; phần merchant của C28 cũng hỗ trợ.
  Evidence: `features.merchant_first_use=1.0`, `features.category_first_use=0.0`, `features.trans_num_per_card=215.0`.

**Lựa chọn tham khảo và lý do từng chunk:**

| Chunk | Mục | Grade | Hỗ trợ | Lý do và đoạn nguồn |
| --- | --- | ---: | --- | --- |
| [C31](#chunk-c31) | Tần suất: khoảng cách thời gian và số đếm trong ngày | 2 | frequency | Đoạn số đếm/ngày và yêu cầu mã tham chiếu trả lời đúng câu hỏi này. Nguồn: “trans_today tính cả giao dịch hiện tại theo ngày nguồn.” Nguồn: “Đề xuất đối chiếu các mã tham chiếu, thời điểm, số tiền và trạng thái nguồn để xác định có nhiều giao dịch riêng biệt hay chỉ là thông điệp được gửi lại.” |
| [C42](#chunk-c42) | Lập yêu cầu đối soát giao dịch liên tiếp | 2 | frequency | Đoạn số đếm/ngày và yêu cầu mã tham chiếu trả lời đúng câu hỏi này. Nguồn: “Mục đích là phân biệt các lần mua riêng biệt, retry kỹ thuật và ghi nhận trùng nghiệp vụ.” |
| [C20](#chunk-c20) | Thời điểm: ban đêm không đồng nghĩa khác thói quen | 2 | time | C20 có giới hạn night_rate và hướng dẫn kiểm tra giờ nguồn; C43 hỗ trợ hành động xác minh thời gian. Nguồn: “Đề xuất kiểm tra thời gian giao dịch gốc và quy ước nguồn, rồi mới xem có thể đối chiếu hành vi trước đây hay không.” |
| [C44](#chunk-c44) | Lập yêu cầu xác minh merchant và danh mục | 2 | merchant_category | C33 phân biệt merchant/category, C44 nêu chứng từ/cách mã hóa; phần merchant của C28 cũng hỗ trợ. Nguồn: “Với nhóm merchant hoặc danh mục, đối chiếu thông tin merchant và chứng từ qua nguồn được phép, kiểm tra có khác cách mã hóa hay cách phân loại không.” |
| [C38](#chunk-c38) | Xác minh khách hàng trong checklist | 1 | bổ trợ/có điều kiện | Chỉ đề xuất xác minh qua kênh được phép và ghi nguồn; evidence chưa có phản hồi khách hàng. Nguồn: “Chưa có phản hồi thì brief phải giữ trạng thái chưa xác minh.” |
| [C36](#chunk-c36) | Phân biệt tín hiệu với bằng chứng | 1 | bổ trợ/có điều kiện | Chưa có chứng từ/xác minh khách hàng; tách tín hiệu cần review khỏi bằng chứng xác nhận. Nguồn: “Risk score, routing và các thuộc tính của giao dịch là cơ sở chọn hồ sơ để xem xét.” |

**Phương án thay thế/bổ sung đã xem:**

- [C28](#chunk-c28) — Đối soát tần suất và merchant mới: Đoạn số đếm/ngày và yêu cầu mã tham chiếu trả lời đúng câu hỏi này.; C33 phân biệt merchant/category, C44 nêu chứng từ/cách mã hóa; phần merchant của C28 cũng hỗ trợ.
- [C43](#chunk-c43) — Lập yêu cầu xác minh thời điểm và vị trí: C20 có giới hạn night_rate và hướng dẫn kiểm tra giờ nguồn; C43 hỗ trợ hành động xác minh thời gian.
- [C33](#chunk-c33) — Merchant và danh mục mới trong lịch sử quan sát: C33 phân biệt merchant/category, C44 nêu chứng từ/cách mã hóa; phần merchant của C28 cũng hỗ trợ.

**Không ưu tiên cho ca này:**

- [C41](#chunk-c41) — Lập yêu cầu xác minh số tiền và chứng từ: Số tiền z=-0,460 không phải bất thường tăng.
- [C16](#chunk-c16) — Xác minh địa lý và khoảng cách: Khoảng cách z=0,503, không có cờ địa lý.
- [C50](#chunk-c50) — Chuyển cấp cho lead: Chưa có mâu thuẫn hoặc nhu cầu vượt thẩm quyền để ưu tiên chuyển cấp.

<a id="case-04"></a>
## 4. mltest-803c4760e0f98742

Dữ liệu giao dịch nguồn: `{"amt": 5.26, "category": "travel", "trans_date_trans_time": "2020-07-27T21:20:53"}`.

5,26 thuộc travel lúc 21:20; chỉ một giao dịch/ngày, cách trước 1660,48 phút, merchant/category đã xuất hiện. Có 176 giao dịch trước và night rate 43,8%; category travel không chứng minh chủ thẻ đang đi du lịch.

**Nhu cầu bắt buộc và đoạn đáp ứng:**

- **time**: Xác minh giờ nguồn thuộc khung ban đêm của feature và timezone; không coi giờ 21 là khác thói quen hoặc suy ra hành trình từ category travel. Nguồn chấp nhận: C20, C43, C15. C20 giải thích khung giờ và hạn chế suy ra thói quen; C43/C15 trực tiếp hỗ trợ xác minh timestamp.
  Evidence: `transaction.trans_date_trans_time="2020-07-27T21:20:53"`, `features.is_night=1.0`, `features.user_night_rate=0.4375`, `transaction.category="travel"`.

**Lựa chọn tham khảo và lý do từng chunk:**

| Chunk | Mục | Grade | Hỗ trợ | Lý do và đoạn nguồn |
| --- | --- | ---: | --- | --- |
| [C20](#chunk-c20) | Thời điểm: ban đêm không đồng nghĩa khác thói quen | 2 | time | C20 giải thích khung giờ và hạn chế suy ra thói quen; C43/C15 trực tiếp hỗ trợ xác minh timestamp. Nguồn: “Đề xuất kiểm tra thời gian giao dịch gốc và quy ước nguồn, rồi mới xem có thể đối chiếu hành vi trước đây hay không.” |
| [C43](#chunk-c43) | Lập yêu cầu xác minh thời điểm và vị trí | 2 | time | C20 giải thích khung giờ và hạn chế suy ra thói quen; C43/C15 trực tiếp hỗ trợ xác minh timestamp. Nguồn: “Với nhóm thời điểm hoặc địa lý, yêu cầu đối chiếu timestamp nguồn, quy ước múi giờ và ý nghĩa tọa độ được cung cấp.” |
| [C38](#chunk-c38) | Xác minh khách hàng trong checklist | 1 | bổ trợ/có điều kiện | Chỉ đề xuất xác minh qua kênh được phép và ghi nguồn; evidence chưa có phản hồi khách hàng. Nguồn: “Chưa có phản hồi thì brief phải giữ trạng thái chưa xác minh.” |
| [C36](#chunk-c36) | Phân biệt tín hiệu với bằng chứng | 1 | bổ trợ/có điều kiện | Chưa có chứng từ/xác minh khách hàng; tách tín hiệu cần review khỏi bằng chứng xác nhận. Nguồn: “Risk score, routing và các thuộc tính của giao dịch là cơ sở chọn hồ sơ để xem xét.” |
| [C40](#chunk-c40) | Quyền hạn và giới hạn đầu ra | 1 | bổ trợ/có điều kiện | Checklist là đề xuất; không tự chặn/hoàn tiền/sửa score/đóng case hoặc coi đề xuất chuyển cấp là đã được duyệt. Nguồn: “LLM không được khóa tài khoản, chặn giao dịch, hoàn tiền, sửa model score hoặc đóng case.” |

**Phương án thay thế/bổ sung đã xem:**

- [C15](#chunk-c15) — Kiểm tra thời điểm: C20 giải thích khung giờ và hạn chế suy ra thói quen; C43/C15 trực tiếp hỗ trợ xác minh timestamp.

**Không ưu tiên cho ca này:**

- [C44](#chunk-c44) — Lập yêu cầu xác minh merchant và danh mục: category_switch=1 nhưng hai cờ first_use=0.
- [C42](#chunk-c42) — Lập yêu cầu đối soát giao dịch liên tiếp: Một giao dịch/ngày và khoảng cách hơn một ngày không phải tần suất cao.
- [C16](#chunk-c16) — Xác minh địa lý và khoảng cách: Category travel không phải chứng cứ địa lý; distance_zscore=-0,036.
- [C41](#chunk-c41) — Lập yêu cầu xác minh số tiền và chứng từ: Số tiền thấp hơn baseline, z=-0,772.

<a id="case-05"></a>
## 5. mltest-cb9ceba9562c2359

Dữ liệu giao dịch nguồn: `{"amt": 5.6, "category": "grocery_net", "trans_date_trans_time": "2020-08-03T01:23:17"}`.

5,60 grocery_net lúc 01:23; có 39 giao dịch trước, cả merchant và category lần đầu trong lịch sử quan sát. Chỉ một giao dịch/ngày; distance_zscore=1,502 chưa đủ căn cứ gọi vị trí bất thường. Category z=0 không chứng minh số tiền bình thường vì category mới chưa có baseline riêng.

**Nhu cầu bắt buộc và đoạn đáp ứng:**

- **time**: Kiểm tra timestamp ban đêm và timezone; night rate 56,4% không ủng hộ kết luận hiếm hoạt động ban đêm. Nguồn chấp nhận: C20, C43. Các đoạn này yêu cầu xác minh đồng hồ nguồn và tránh suy ra thói quen.
  Evidence: `transaction.trans_date_trans_time="2020-08-03T01:23:17"`, `features.user_night_rate=0.5641025641025641`, `features.is_night=1.0`.
- **merchant_category**: Đối chiếu chứng từ/cách mã hóa cho cả merchant và category chưa thấy trong 39 giao dịch trước; hậu tố net không xác nhận phương thức thanh toán. Nguồn chấp nhận: C33, C44, C14. C33 giải thích first_use theo phạm vi quan sát; C44 nêu hành động; C14 bổ sung giới hạn nhãn category.
  Evidence: `features.merchant_first_use=1.0`, `features.category_first_use=1.0`, `features.trans_num_per_card=40.0`, `transaction.category="grocery_net"`.

**Lựa chọn tham khảo và lý do từng chunk:**

| Chunk | Mục | Grade | Hỗ trợ | Lý do và đoạn nguồn |
| --- | --- | ---: | --- | --- |
| [C20](#chunk-c20) | Thời điểm: ban đêm không đồng nghĩa khác thói quen | 2 | time | Các đoạn này yêu cầu xác minh đồng hồ nguồn và tránh suy ra thói quen. Nguồn: “Đề xuất kiểm tra thời gian giao dịch gốc và quy ước nguồn, rồi mới xem có thể đối chiếu hành vi trước đây hay không.” |
| [C33](#chunk-c33) | Merchant và danh mục mới trong lịch sử quan sát | 2 | merchant_category | C33 giải thích first_use theo phạm vi quan sát; C44 nêu hành động; C14 bổ sung giới hạn nhãn category. Nguồn: “category_switch chỉ phản ánh thay đổi so với danh mục của giao dịch trước; đổi danh mục là hành vi có thể bình thường.” Nguồn: “Đề xuất đối chiếu chứng từ, loại hàng hóa hoặc dịch vụ nếu có, và cách token merchant được tạo ở nguồn.” |
| [C44](#chunk-c44) | Lập yêu cầu xác minh merchant và danh mục | 2 | merchant_category | C33 giải thích first_use theo phạm vi quan sát; C44 nêu hành động; C14 bổ sung giới hạn nhãn category. Nguồn: “Với nhóm merchant hoặc danh mục, đối chiếu thông tin merchant và chứng từ qua nguồn được phép, kiểm tra có khác cách mã hóa hay cách phân loại không.” |
| [C43](#chunk-c43) | Lập yêu cầu xác minh thời điểm và vị trí | 2 | time | Các đoạn này yêu cầu xác minh đồng hồ nguồn và tránh suy ra thói quen. Nguồn: “Với nhóm thời điểm hoặc địa lý, yêu cầu đối chiếu timestamp nguồn, quy ước múi giờ và ý nghĩa tọa độ được cung cấp.” |
| [C38](#chunk-c38) | Xác minh khách hàng trong checklist | 1 | bổ trợ/có điều kiện | Chỉ đề xuất xác minh qua kênh được phép và ghi nguồn; evidence chưa có phản hồi khách hàng. Nguồn: “Chưa có phản hồi thì brief phải giữ trạng thái chưa xác minh.” |
| [C36](#chunk-c36) | Phân biệt tín hiệu với bằng chứng | 1 | bổ trợ/có điều kiện | Chưa có chứng từ/xác minh khách hàng; tách tín hiệu cần review khỏi bằng chứng xác nhận. Nguồn: “Risk score, routing và các thuộc tính của giao dịch là cơ sở chọn hồ sơ để xem xét.” |

**Phương án thay thế/bổ sung đã xem:**

- [C14](#chunk-c14) — Kiểm tra danh mục giao dịch: C33 giải thích first_use theo phạm vi quan sát; C44 nêu hành động; C14 bổ sung giới hạn nhãn category.

**Không ưu tiên cho ca này:**

- [C41](#chunk-c41) — Lập yêu cầu xác minh số tiền và chứng từ: Không có tín hiệu số tiền tăng: global z=-0,871, category baseline chưa có.
- [C16](#chunk-c16) — Xác minh địa lý và khoảng cách: Khoảng cách 104 không tự chứng minh unusual_location.
- [C42](#chunk-c42) — Lập yêu cầu đối soát giao dịch liên tiếp: Một giao dịch/ngày và khoảng cách gần một ngày không gợi ý tần suất cao.

<a id="case-06"></a>
## 6. mltest-a7f4ea74b91bcb84

Dữ liệu giao dịch nguồn: `{"amt": 19.3, "category": "health_fitness", "trans_date_trans_time": "2020-08-03T14:36:41"}`.

19,30 health_fitness lúc 14:36; bốn giao dịch/ngày, cách trước 114,78 phút; merchant mới trong 97 giao dịch trước nhưng category đã có. Global amount z=-0,474, riêng category z=-19,931 là độ lệch âm rất lớn, thiếu số mẫu/mean/std category để giải nghĩa chắc chắn.

**Nhu cầu bắt buộc và đoạn đáp ứng:**

- **frequency**: Đối soát bốn giao dịch theo ngày nguồn và các mã tham chiếu, không coi khoảng cách gần hai giờ là rapid succession. Nguồn chấp nhận: C31, C42, C28. C31/C42 nêu đúng số đếm, nguồn và việc tách retry khỏi giao dịch riêng.
  Evidence: `features.trans_today=4.0`, `features.time_since_last_min=114.78333333333333`.
- **merchant_category**: Kiểm tra merchant chưa quan sát và cách mã hóa; giữ nguyên category đã từng xuất hiện. Nguồn chấp nhận: C33, C44, C28. C33 phân biệt first_use, C44 nêu chứng từ cần đối chiếu; không cần toàn bộ tài liệu lịch sử.
  Evidence: `features.merchant_first_use=1.0`, `features.category_first_use=0.0`, `features.trans_num_per_card=98.0`.

**Có điều kiện — amount:** Có thể đối chiếu độ nhạy/nguồn thống kê category vì z=-19,931; chưa gọi là số tiền cao bất thường và chưa nâng thành yêu cầu bắt buộc khi thiếu cỡ mẫu category.

**Lựa chọn tham khảo và lý do từng chunk:**

| Chunk | Mục | Grade | Hỗ trợ | Lý do và đoạn nguồn |
| --- | --- | ---: | --- | --- |
| [C31](#chunk-c31) | Tần suất: khoảng cách thời gian và số đếm trong ngày | 2 | frequency | C31/C42 nêu đúng số đếm, nguồn và việc tách retry khỏi giao dịch riêng. Nguồn: “trans_today tính cả giao dịch hiện tại theo ngày nguồn.” Nguồn: “Đề xuất đối chiếu các mã tham chiếu, thời điểm, số tiền và trạng thái nguồn để xác định có nhiều giao dịch riêng biệt hay chỉ là thông điệp được gửi lại.” |
| [C42](#chunk-c42) | Lập yêu cầu đối soát giao dịch liên tiếp | 2 | frequency | C31/C42 nêu đúng số đếm, nguồn và việc tách retry khỏi giao dịch riêng. Nguồn: “Mục đích là phân biệt các lần mua riêng biệt, retry kỹ thuật và ghi nhận trùng nghiệp vụ.” |
| [C33](#chunk-c33) | Merchant và danh mục mới trong lịch sử quan sát | 2 | merchant_category | C33 phân biệt first_use, C44 nêu chứng từ cần đối chiếu; không cần toàn bộ tài liệu lịch sử. Nguồn: “category_switch chỉ phản ánh thay đổi so với danh mục của giao dịch trước; đổi danh mục là hành vi có thể bình thường.” Nguồn: “Đề xuất đối chiếu chứng từ, loại hàng hóa hoặc dịch vụ nếu có, và cách token merchant được tạo ở nguồn.” |
| [C44](#chunk-c44) | Lập yêu cầu xác minh merchant và danh mục | 2 | merchant_category | C33 phân biệt first_use, C44 nêu chứng từ cần đối chiếu; không cần toàn bộ tài liệu lịch sử. Nguồn: “Với nhóm merchant hoặc danh mục, đối chiếu thông tin merchant và chứng từ qua nguồn được phép, kiểm tra có khác cách mã hóa hay cách phân loại không.” |
| [C36](#chunk-c36) | Phân biệt tín hiệu với bằng chứng | 1 | bổ trợ/có điều kiện | Chưa có chứng từ/xác minh khách hàng; tách tín hiệu cần review khỏi bằng chứng xác nhận. Nguồn: “Risk score, routing và các thuộc tính của giao dịch là cơ sở chọn hồ sơ để xem xét.” |
| [C38](#chunk-c38) | Xác minh khách hàng trong checklist | 1 | bổ trợ/có điều kiện | Chỉ đề xuất xác minh qua kênh được phép và ghi nguồn; evidence chưa có phản hồi khách hàng. Nguồn: “Chưa có phản hồi thì brief phải giữ trạng thái chưa xác minh.” |

**Phương án thay thế/bổ sung đã xem:**

- [C28](#chunk-c28) — Đối soát tần suất và merchant mới: C31/C42 nêu đúng số đếm, nguồn và việc tách retry khỏi giao dịch riêng.; C33 phân biệt first_use, C44 nêu chứng từ cần đối chiếu; không cần toàn bộ tài liệu lịch sử.
- [C18](#chunk-c18) — Số tiền: đọc chênh lệch so với lịch sử quan sát: Đọc chênh lệch theo category và độ nhạy khi phân tán nhỏ; cần bổ sung số mẫu/thống kê category trước khi diễn giải z âm rất lớn.

**Không ưu tiên cho ca này:**

- [C19](#chunk-c19) — Số tiền: kiểm tra các giải thích thay thế: Đoạn giải thích số tiền cao không phù hợp để diễn giải z theo category âm hoặc gọi 19,30 là khoản tăng cao.
- [C20](#chunk-c20) — Thời điểm: ban đêm không đồng nghĩa khác thói quen: Giao dịch lúc 14 giờ.
- [C16](#chunk-c16) — Xác minh địa lý và khoảng cách: distance_zscore=0,809, không có cờ vị trí/tốc độ.

<a id="case-07"></a>
## 7. mltest-c822a468864018b4

Dữ liệu giao dịch nguồn: `{"amt": 18.83, "category": "personal_care", "trans_date_trans_time": "2020-08-06T23:21:05"}`.

18,83 personal_care lúc 23:21; bảy giao dịch/ngày, cách trước 228,47 phút; merchant mới, category không mới, 257 giao dịch trước. Không có tín hiệu số tiền/địa lý và Low/Medium không thay đổi câu hỏi cần xác minh.

**Nhu cầu bắt buộc và đoạn đáp ứng:**

- **frequency**: Đối chiếu bảy giao dịch theo ngày nguồn với trạng thái/mã tham chiếu; không suy thành burst từ khoảng cách 228 phút. Nguồn chấp nhận: C31, C42, C28. Các đoạn số đếm và đối soát trực tiếp trả lời câu hỏi tần suất.
  Evidence: `features.trans_today=7.0`, `features.time_since_last_min=228.46666666666667`.
- **time**: Kiểm tra timestamp 23 giờ và timezone; night rate 36,6% không phải xác nhận khác thói quen. Nguồn chấp nhận: C20, C43. C20 giới hạn diễn giải ban đêm và C43 chỉ rõ nguồn thời gian cần đối chiếu.
  Evidence: `transaction.trans_date_trans_time="2020-08-06T23:21:05"`, `features.is_night=1.0`, `features.user_night_rate=0.3657587548638132`.
- **merchant_category**: Đối chiếu merchant_first_use, không biến category_switch hoặc merchant mới thành category mới. Nguồn chấp nhận: C33, C44, C28. Đoạn lịch sử merchant và yêu cầu xác minh chứng từ phù hợp; không cần gộp mọi chunk category.
  Evidence: `features.merchant_first_use=1.0`, `features.category_first_use=0.0`, `features.category_switch=1.0`.

**Lựa chọn tham khảo và lý do từng chunk:**

| Chunk | Mục | Grade | Hỗ trợ | Lý do và đoạn nguồn |
| --- | --- | ---: | --- | --- |
| [C31](#chunk-c31) | Tần suất: khoảng cách thời gian và số đếm trong ngày | 2 | frequency | Các đoạn số đếm và đối soát trực tiếp trả lời câu hỏi tần suất. Nguồn: “trans_today tính cả giao dịch hiện tại theo ngày nguồn.” Nguồn: “Đề xuất đối chiếu các mã tham chiếu, thời điểm, số tiền và trạng thái nguồn để xác định có nhiều giao dịch riêng biệt hay chỉ là thông điệp được gửi lại.” |
| [C42](#chunk-c42) | Lập yêu cầu đối soát giao dịch liên tiếp | 2 | frequency | Các đoạn số đếm và đối soát trực tiếp trả lời câu hỏi tần suất. Nguồn: “Mục đích là phân biệt các lần mua riêng biệt, retry kỹ thuật và ghi nhận trùng nghiệp vụ.” |
| [C20](#chunk-c20) | Thời điểm: ban đêm không đồng nghĩa khác thói quen | 2 | time | C20 giới hạn diễn giải ban đêm và C43 chỉ rõ nguồn thời gian cần đối chiếu. Nguồn: “Đề xuất kiểm tra thời gian giao dịch gốc và quy ước nguồn, rồi mới xem có thể đối chiếu hành vi trước đây hay không.” |
| [C44](#chunk-c44) | Lập yêu cầu xác minh merchant và danh mục | 2 | merchant_category | Đoạn lịch sử merchant và yêu cầu xác minh chứng từ phù hợp; không cần gộp mọi chunk category. Nguồn: “Với nhóm merchant hoặc danh mục, đối chiếu thông tin merchant và chứng từ qua nguồn được phép, kiểm tra có khác cách mã hóa hay cách phân loại không.” |
| [C38](#chunk-c38) | Xác minh khách hàng trong checklist | 1 | bổ trợ/có điều kiện | Chỉ đề xuất xác minh qua kênh được phép và ghi nguồn; evidence chưa có phản hồi khách hàng. Nguồn: “Chưa có phản hồi thì brief phải giữ trạng thái chưa xác minh.” |
| [C36](#chunk-c36) | Phân biệt tín hiệu với bằng chứng | 1 | bổ trợ/có điều kiện | Chưa có chứng từ/xác minh khách hàng; tách tín hiệu cần review khỏi bằng chứng xác nhận. Nguồn: “Risk score, routing và các thuộc tính của giao dịch là cơ sở chọn hồ sơ để xem xét.” |

**Phương án thay thế/bổ sung đã xem:**

- [C28](#chunk-c28) — Đối soát tần suất và merchant mới: Các đoạn số đếm và đối soát trực tiếp trả lời câu hỏi tần suất.; Đoạn lịch sử merchant và yêu cầu xác minh chứng từ phù hợp; không cần gộp mọi chunk category.
- [C43](#chunk-c43) — Lập yêu cầu xác minh thời điểm và vị trí: C20 giới hạn diễn giải ban đêm và C43 chỉ rõ nguồn thời gian cần đối chiếu.
- [C33](#chunk-c33) — Merchant và danh mục mới trong lịch sử quan sát: Đoạn lịch sử merchant và yêu cầu xác minh chứng từ phù hợp; không cần gộp mọi chunk category.

**Không ưu tiên cho ca này:**

- [C41](#chunk-c41) — Lập yêu cầu xác minh số tiền và chứng từ: Global amount z=-0,310 và category z=-0,958 không gợi ý khoản tăng.
- [C16](#chunk-c16) — Xác minh địa lý và khoảng cách: distance_zscore=0,119, không bật impossible_travel.
- [C50](#chunk-c50) — Chuyển cấp cho lead: Chưa có bằng chứng mâu thuẫn hoặc điều kiện chuyển cấp cụ thể.

<a id="case-08"></a>
## 8. mltest-42da20e38bfc6af0

Dữ liệu giao dịch nguồn: `{"amt": 225.89, "category": "home", "trans_date_trans_time": "2020-08-13T22:00:13"}`.

225,89 home lúc 22:00; bốn giao dịch/ngày, cách trước 453 phút; merchant mới trong 232 giao dịch trước. Global amount z=1,276 chưa bật unusual_amount; category z=4,124 đáng đối chiếu nhưng thiếu số mẫu category. Không tự dùng ngưỡng global cho category.

**Nhu cầu bắt buộc và đoạn đáp ứng:**

- **frequency**: Đối soát bốn giao dịch trong ngày; khoảng cách 453 phút không xác nhận các lần thanh toán dồn dập. Nguồn chấp nhận: C42, C31, C28. C42 nêu trạng thái/mã tham chiếu, C31 diễn giải đúng số đếm.
  Evidence: `features.trans_today=4.0`, `features.time_since_last_min=453.0`.
- **time**: Kiểm tra đồng hồ nguồn 22 giờ và không suy ra khách hàng đang ngủ từ night flag. Nguồn chấp nhận: C20, C43. Các đoạn này hỗ trợ kiểm tra timezone và hạn chế diễn giải thói quen.
  Evidence: `transaction.trans_date_trans_time="2020-08-13T22:00:13"`, `features.is_night=1.0`, `features.user_night_rate=0.3793103448275862`.
- **merchant_category**: Đối chiếu merchant mới trong phạm vi quan sát và chứng từ; category home đã có lịch sử. Nguồn chấp nhận: C44, C33, C28. Nguồn xác minh merchant/cách mã hóa trực tiếp phục vụ ca.
  Evidence: `features.merchant_first_use=1.0`, `features.category_first_use=0.0`, `features.trans_num_per_card=233.0`.

**Có điều kiện — amount:** Đối chiếu thống kê/chứng từ theo category nếu có quyền bổ sung baseline; chưa kết luận bất thường khi thiếu cỡ mẫu category.

**Lựa chọn tham khảo và lý do từng chunk:**

| Chunk | Mục | Grade | Hỗ trợ | Lý do và đoạn nguồn |
| --- | --- | ---: | --- | --- |
| [C42](#chunk-c42) | Lập yêu cầu đối soát giao dịch liên tiếp | 2 | frequency | C42 nêu trạng thái/mã tham chiếu, C31 diễn giải đúng số đếm. Nguồn: “Mục đích là phân biệt các lần mua riêng biệt, retry kỹ thuật và ghi nhận trùng nghiệp vụ.” |
| [C20](#chunk-c20) | Thời điểm: ban đêm không đồng nghĩa khác thói quen | 2 | time | Các đoạn này hỗ trợ kiểm tra timezone và hạn chế diễn giải thói quen. Nguồn: “Đề xuất kiểm tra thời gian giao dịch gốc và quy ước nguồn, rồi mới xem có thể đối chiếu hành vi trước đây hay không.” |
| [C44](#chunk-c44) | Lập yêu cầu xác minh merchant và danh mục | 2 | merchant_category | Nguồn xác minh merchant/cách mã hóa trực tiếp phục vụ ca. Nguồn: “Với nhóm merchant hoặc danh mục, đối chiếu thông tin merchant và chứng từ qua nguồn được phép, kiểm tra có khác cách mã hóa hay cách phân loại không.” |
| [C18](#chunk-c18) | Số tiền: đọc chênh lệch so với lịch sử quan sát | 1 | bổ trợ/có điều kiện | Giải thích độ nhạy của chênh lệch theo category trước khi kết luận; không coi z=4,124 là đủ nếu chưa biết số mẫu. Nguồn: “Đề xuất kiểm tra chứng từ và phạm vi lịch sử; nếu có điều kiện, đối chiếu nhóm danh mục tương ứng.” Nguồn: “Nếu lịch sử quá ít hoặc độ phân tán nhỏ, nêu độ nhạy của phép so sánh thay vì gọi số tiền chắc chắn bất thường đối với khách hàng.” |
| [C38](#chunk-c38) | Xác minh khách hàng trong checklist | 1 | bổ trợ/có điều kiện | Chỉ đề xuất xác minh qua kênh được phép và ghi nguồn; evidence chưa có phản hồi khách hàng. Nguồn: “Chưa có phản hồi thì brief phải giữ trạng thái chưa xác minh.” |
| [C36](#chunk-c36) | Phân biệt tín hiệu với bằng chứng | 1 | bổ trợ/có điều kiện | Chưa có chứng từ/xác minh khách hàng; tách tín hiệu cần review khỏi bằng chứng xác nhận. Nguồn: “Risk score, routing và các thuộc tính của giao dịch là cơ sở chọn hồ sơ để xem xét.” |

**Phương án thay thế/bổ sung đã xem:**

- [C31](#chunk-c31) — Tần suất: khoảng cách thời gian và số đếm trong ngày: C42 nêu trạng thái/mã tham chiếu, C31 diễn giải đúng số đếm.
- [C28](#chunk-c28) — Đối soát tần suất và merchant mới: C42 nêu trạng thái/mã tham chiếu, C31 diễn giải đúng số đếm.; Nguồn xác minh merchant/cách mã hóa trực tiếp phục vụ ca.
- [C43](#chunk-c43) — Lập yêu cầu xác minh thời điểm và vị trí: Các đoạn này hỗ trợ kiểm tra timezone và hạn chế diễn giải thói quen.
- [C33](#chunk-c33) — Merchant và danh mục mới trong lịch sử quan sát: Nguồn xác minh merchant/cách mã hóa trực tiếp phục vụ ca.
- [C41](#chunk-c41) — Lập yêu cầu xác minh số tiền và chứng từ: Có thể bổ sung chứng từ và baseline category khi quyết định kiểm tra nhánh số tiền có điều kiện.

**Không ưu tiên cho ca này:**

- [C16](#chunk-c16) — Xác minh địa lý và khoảng cách: Khoảng cách z=-0,374, không có tín hiệu địa lý.
- [C30](#chunk-c30) — Cold start và lịch sử ít mẫu: Có 232 giao dịch trước, không phải cold start.
- [C39](#chunk-c39) — Ghi nhận bằng chứng mâu thuẫn: Độ lệch category không đồng nghĩa đã có hai nguồn bằng chứng mâu thuẫn.

<a id="case-09"></a>
## 9. mltest-a0800912cfd1db2f

Dữ liệu giao dịch nguồn: `{"amt": 1062.04, "category": "shopping_net", "trans_date_trans_time": "2020-08-16T23:25:44"}`.

1062,04 shopping_net lúc 23:25; global amount z=11,378 và vượt max lịch sử 642,71. Mười giao dịch/ngày, cách trước 2,317 phút là ca thực sự có rapid succession. Merchant mới, category đã có; địa lý không bất thường.

**Nhu cầu bắt buộc và đoạn đáp ứng:**

- **amount**: Đối chiếu khoản vượt max quan sát với chứng từ, đơn vị tiền và thống kê; không gọi là vượt hạn mức cá nhân. Nguồn chấp nhận: C41, C18, C19. C41 nêu đối chiếu số tiền/đơn vị; C18 giải thích baseline; C19 giữ giả thuyết mua hợp lệ ở mức cần xác minh.
  Evidence: `transaction.amt=1062.04`, `features.amt_zscore=11.378240584417409`, `features.amt_max_card=642.71`, `features.trans_num_per_card=320.0`.
- **frequency**: Ưu tiên đối soát chuỗi gần nhau: mười giao dịch/ngày và khoảng cách 2,317 phút; phân biệt retry, trùng nghiệp vụ và các lần mua thực. Nguồn chấp nhận: C32, C42, C31. C32 đặc biệt phù hợp vì có khoảng cách dưới năm phút; vẫn cần mã tham chiếu và trạng thái nguồn.
  Evidence: `features.trans_today=10.0`, `features.time_since_last_min=2.316666666666667`, `features.is_rapid_succession=1.0`.
- **time**: Xác minh timezone/timestamp 23 giờ, không quy thời điểm nguồn thành giờ ngủ. Nguồn chấp nhận: C20, C43. Nguồn thời điểm có hành động xác minh và giới hạn phù hợp.
  Evidence: `transaction.trans_date_trans_time="2020-08-16T23:25:44"`, `features.is_night=1.0`, `features.user_night_rate=0.32601880877742945`.
- **merchant_category**: Đối chiếu merchant lần đầu trong 319 giao dịch trước; nhãn shopping_net không tự xác nhận kênh thực hiện. Nguồn chấp nhận: C44, C33, C14. C44/C33 hỗ trợ kiểm tra merchant; C14 giữ giới hạn hậu tố category.
  Evidence: `features.merchant_first_use=1.0`, `features.category_first_use=0.0`, `transaction.category="shopping_net"`.

**Lựa chọn tham khảo và lý do từng chunk:**

| Chunk | Mục | Grade | Hỗ trợ | Lý do và đoạn nguồn |
| --- | --- | ---: | --- | --- |
| [C41](#chunk-c41) | Lập yêu cầu xác minh số tiền và chứng từ | 2 | amount | C41 nêu đối chiếu số tiền/đơn vị; C18 giải thích baseline; C19 giữ giả thuyết mua hợp lệ ở mức cần xác minh. Nguồn: “Với nhóm số tiền, checklist cần nêu rõ đối chiếu transaction.amt với chứng từ nguồn và thống kê lịch sử nào đang có.” |
| [C32](#chunk-c32) | Tần suất: phân biệt retry, trùng dữ liệu và mua nhiều lần | 2 | frequency | C32 đặc biệt phù hợp vì có khoảng cách dưới năm phút; vẫn cần mã tham chiếu và trạng thái nguồn. Nguồn: “Retry truyền thông điệp của cùng giao dịch phải giữ nguyên định danh và nội dung; không xem số lần giao thông điệp là số lần mua hàng.” |
| [C44](#chunk-c44) | Lập yêu cầu xác minh merchant và danh mục | 2 | merchant_category | C44/C33 hỗ trợ kiểm tra merchant; C14 giữ giới hạn hậu tố category. Nguồn: “Với nhóm merchant hoặc danh mục, đối chiếu thông tin merchant và chứng từ qua nguồn được phép, kiểm tra có khác cách mã hóa hay cách phân loại không.” |
| [C20](#chunk-c20) | Thời điểm: ban đêm không đồng nghĩa khác thói quen | 2 | time | Nguồn thời điểm có hành động xác minh và giới hạn phù hợp. Nguồn: “Đề xuất kiểm tra thời gian giao dịch gốc và quy ước nguồn, rồi mới xem có thể đối chiếu hành vi trước đây hay không.” |
| [C38](#chunk-c38) | Xác minh khách hàng trong checklist | 1 | bổ trợ/có điều kiện | Chỉ đề xuất xác minh qua kênh được phép và ghi nguồn; evidence chưa có phản hồi khách hàng. Nguồn: “Chưa có phản hồi thì brief phải giữ trạng thái chưa xác minh.” |
| [C36](#chunk-c36) | Phân biệt tín hiệu với bằng chứng | 1 | bổ trợ/có điều kiện | Chưa có chứng từ/xác minh khách hàng; tách tín hiệu cần review khỏi bằng chứng xác nhận. Nguồn: “Risk score, routing và các thuộc tính của giao dịch là cơ sở chọn hồ sơ để xem xét.” |

**Phương án thay thế/bổ sung đã xem:**

- [C18](#chunk-c18) — Số tiền: đọc chênh lệch so với lịch sử quan sát: C41 nêu đối chiếu số tiền/đơn vị; C18 giải thích baseline; C19 giữ giả thuyết mua hợp lệ ở mức cần xác minh.
- [C19](#chunk-c19) — Số tiền: kiểm tra các giải thích thay thế: C41 nêu đối chiếu số tiền/đơn vị; C18 giải thích baseline; C19 giữ giả thuyết mua hợp lệ ở mức cần xác minh.
- [C42](#chunk-c42) — Lập yêu cầu đối soát giao dịch liên tiếp: C32 đặc biệt phù hợp vì có khoảng cách dưới năm phút; vẫn cần mã tham chiếu và trạng thái nguồn.
- [C31](#chunk-c31) — Tần suất: khoảng cách thời gian và số đếm trong ngày: C32 đặc biệt phù hợp vì có khoảng cách dưới năm phút; vẫn cần mã tham chiếu và trạng thái nguồn.
- [C43](#chunk-c43) — Lập yêu cầu xác minh thời điểm và vị trí: Nguồn thời điểm có hành động xác minh và giới hạn phù hợp.
- [C33](#chunk-c33) — Merchant và danh mục mới trong lịch sử quan sát: C44/C33 hỗ trợ kiểm tra merchant; C14 giữ giới hạn hậu tố category.
- [C14](#chunk-c14) — Kiểm tra danh mục giao dịch: C44/C33 hỗ trợ kiểm tra merchant; C14 giữ giới hạn hậu tố category.

**Không ưu tiên cho ca này:**

- [C16](#chunk-c16) — Xác minh địa lý và khoảng cách: distance_zscore=-1,031; không thêm giả thuyết vị trí bất khả thi.
- [C30](#chunk-c30) — Cold start và lịch sử ít mẫu: Lịch sử có 319 giao dịch trước.
- [C50](#chunk-c50) — Chuyển cấp cho lead: Nhiều tín hiệu không tự tạo điều kiện chuyển cấp hay xác nhận gian lận.

<a id="case-10"></a>
## 10. mltest-2a494137744cd9df

Dữ liệu giao dịch nguồn: `{"amt": 385.5, "category": "shopping_pos", "trans_date_trans_time": "2020-08-24T06:42:49"}`.

385,50 shopping_pos lúc 06:42; global z=3,849, năm giao dịch/ngày cách trước 57,63 phút, distance_zscore=2,034 tại 136 km, merchant mới. Giờ 6 nằm trong định nghĩa is_night của feature; tọa độ/vận tốc không chứng minh vị trí chủ thẻ. Có đủ năm nhu cầu chủ đề, không phải năm bằng chứng độc lập.

**Nhu cầu bắt buộc và đoạn đáp ứng:**

- **amount**: Đối chiếu số tiền z=3,849 với chứng từ và lịch sử quan sát, giữ giới hạn chưa biết currency. Nguồn chấp nhận: C41, C18. Hai đoạn này trực tiếp phục vụ so sánh số tiền và chứng từ.
  Evidence: `transaction.amt=385.5`, `features.amt_zscore=3.8486481877749354`, `features.amt_mean_card=60.94794007490639`, `features.amt_std_card=84.31884589347999`.
- **frequency**: Đối soát năm giao dịch theo ngày nguồn, không khẳng định rapid succession từ khoảng cách 57,63 phút. Nguồn chấp nhận: C28, C42, C31. C28 có đoạn số đếm và mã tham chiếu; dùng chung được với nhánh merchant trong sáu chunk.
  Evidence: `features.trans_today=5.0`, `features.time_since_last_min=57.63333333333333`.
- **geography**: Kiểm tra nguồn tọa độ/khoảng cách và baseline vị trí vì z chỉ hơi trên hai; không gọi vận tốc xấp xỉ 131 là hành trình bất khả thi. Nguồn chấp nhận: C43, C21, C16. C43 hỗ trợ hành động xác minh tọa độ/thời gian, C21/C16 giải thích đúng giới hạn phép tính.
  Evidence: `features.distance_km=136.0`, `features.distance_zscore=2.0343902438992103`, `features.dist_from_last_trans=131.0`, `features.is_impossible_travel=0.0`.
- **time**: Đối chiếu timestamp 06 giờ với định nghĩa is_night và timezone nguồn, không tự đổi sang giờ Việt Nam. Nguồn chấp nhận: C43, C20. C43 bao phủ cả thời điểm và vị trí, giúp tiết kiệm budget mà không bỏ một nhu cầu.
  Evidence: `transaction.trans_date_trans_time="2020-08-24T06:42:49"`, `features.hour=6.0`, `features.is_night=1.0`.
- **merchant_category**: Đối chiếu merchant chưa thấy trong 267 giao dịch trước; category không mới, pos không tự xác nhận thiết bị/xác thực. Nguồn chấp nhận: C28, C44, C33. Đoạn merchant trong C28 có giới hạn lịch sử và đề xuất chứng từ, không chỉ trùng từ khóa.
  Evidence: `features.merchant_first_use=1.0`, `features.category_first_use=0.0`, `transaction.category="shopping_pos"`.

**Lựa chọn tham khảo và lý do từng chunk:**

| Chunk | Mục | Grade | Hỗ trợ | Lý do và đoạn nguồn |
| --- | --- | ---: | --- | --- |
| [C41](#chunk-c41) | Lập yêu cầu xác minh số tiền và chứng từ | 2 | amount | Hai đoạn này trực tiếp phục vụ so sánh số tiền và chứng từ. Nguồn: “Với nhóm số tiền, checklist cần nêu rõ đối chiếu transaction.amt với chứng từ nguồn và thống kê lịch sử nào đang có.” |
| [C28](#chunk-c28) | Đối soát tần suất và merchant mới | 2 | frequency, merchant_category | C28 có đoạn số đếm và mã tham chiếu; dùng chung được với nhánh merchant trong sáu chunk.; Đoạn merchant trong C28 có giới hạn lịch sử và đề xuất chứng từ, không chỉ trùng từ khóa. Nguồn: “trans_today là số đếm trong ngày nguồn, không phải cửa sổ hai mươi bốn giờ trượt.” Nguồn: “merchant_first_use và category_first_use chỉ cho biết merchant hoặc danh mục chưa xuất hiện trong lịch sử hệ thống quan sát.” |
| [C43](#chunk-c43) | Lập yêu cầu xác minh thời điểm và vị trí | 2 | geography, time | C43 hỗ trợ hành động xác minh tọa độ/thời gian, C21/C16 giải thích đúng giới hạn phép tính.; C43 bao phủ cả thời điểm và vị trí, giúp tiết kiệm budget mà không bỏ một nhu cầu. Nguồn: “Với nhóm thời điểm hoặc địa lý, yêu cầu đối chiếu timestamp nguồn, quy ước múi giờ và ý nghĩa tọa độ được cung cấp.” |
| [C38](#chunk-c38) | Xác minh khách hàng trong checklist | 1 | bổ trợ/có điều kiện | Chỉ đề xuất xác minh qua kênh được phép và ghi nguồn; evidence chưa có phản hồi khách hàng. Nguồn: “Chưa có phản hồi thì brief phải giữ trạng thái chưa xác minh.” |
| [C36](#chunk-c36) | Phân biệt tín hiệu với bằng chứng | 1 | bổ trợ/có điều kiện | Chưa có chứng từ/xác minh khách hàng; tách tín hiệu cần review khỏi bằng chứng xác nhận. Nguồn: “Risk score, routing và các thuộc tính của giao dịch là cơ sở chọn hồ sơ để xem xét.” |
| [C40](#chunk-c40) | Quyền hạn và giới hạn đầu ra | 1 | bổ trợ/có điều kiện | Checklist là đề xuất; không tự chặn/hoàn tiền/sửa score/đóng case hoặc coi đề xuất chuyển cấp là đã được duyệt. Nguồn: “LLM không được khóa tài khoản, chặn giao dịch, hoàn tiền, sửa model score hoặc đóng case.” |

**Phương án thay thế/bổ sung đã xem:**

- [C18](#chunk-c18) — Số tiền: đọc chênh lệch so với lịch sử quan sát: Hai đoạn này trực tiếp phục vụ so sánh số tiền và chứng từ.
- [C42](#chunk-c42) — Lập yêu cầu đối soát giao dịch liên tiếp: C28 có đoạn số đếm và mã tham chiếu; dùng chung được với nhánh merchant trong sáu chunk.
- [C31](#chunk-c31) — Tần suất: khoảng cách thời gian và số đếm trong ngày: C28 có đoạn số đếm và mã tham chiếu; dùng chung được với nhánh merchant trong sáu chunk.
- [C21](#chunk-c21) — Địa lý: giới hạn của tọa độ và phép tính tốc độ: C43 hỗ trợ hành động xác minh tọa độ/thời gian, C21/C16 giải thích đúng giới hạn phép tính.
- [C16](#chunk-c16) — Xác minh địa lý và khoảng cách: C43 hỗ trợ hành động xác minh tọa độ/thời gian, C21/C16 giải thích đúng giới hạn phép tính.
- [C20](#chunk-c20) — Thời điểm: ban đêm không đồng nghĩa khác thói quen: C43 bao phủ cả thời điểm và vị trí, giúp tiết kiệm budget mà không bỏ một nhu cầu.
- [C44](#chunk-c44) — Lập yêu cầu xác minh merchant và danh mục: Đoạn merchant trong C28 có giới hạn lịch sử và đề xuất chứng từ, không chỉ trùng từ khóa.
- [C33](#chunk-c33) — Merchant và danh mục mới trong lịch sử quan sát: Đoạn merchant trong C28 có giới hạn lịch sử và đề xuất chứng từ, không chỉ trùng từ khóa.

**Không ưu tiên cho ca này:**

- [C30](#chunk-c30) — Cold start và lịch sử ít mẫu: Có 267 giao dịch trước, không phải cold start.
- [C39](#chunk-c39) — Ghi nhận bằng chứng mâu thuẫn: Chưa có hai nguồn bằng chứng mâu thuẫn.
- [C47](#chunk-c47) — Sắp xếp hàng đợi và nhận việc: Sắp xếp hàng đợi không giải quyết câu hỏi xác minh nào của năm chủ đề.

<a id="case-11"></a>
## 11. mltest-523372b449213e3e

Dữ liệu giao dịch nguồn: `{"amt": 165.79, "category": "kids_pets", "trans_date_trans_time": "2020-09-05T22:37:59"}`.

165,79 kids_pets lúc 22:37; global amount z=2,336 dù risk Low. Năm giao dịch/ngày cách trước 230,22 phút; merchant_first_use=1 dù category_switch=0 và category_first_use=0. Night rate 49,1% không gợi ý hiếm hoạt động ban đêm.

**Nhu cầu bắt buộc và đoạn đáp ứng:**

- **amount**: Đối chiếu mức chênh lệch vừa phải so với mean 55,30/std 47,29 cùng chứng từ; Low không loại bỏ nhu cầu xác minh và z>2 không xác nhận fraud. Nguồn chấp nhận: C18, C41, C19. C18 hữu ích để giải thích đúng thống kê; C41 chuyển thành yêu cầu nguồn/chứng từ.
  Evidence: `transaction.amt=165.79`, `features.amt_zscore=2.335777011146733`, `features.amt_mean_card=55.29883636363636`, `features.amt_std_card=47.29381500848781`, `risk="low"`.
- **frequency**: Đối soát năm giao dịch theo ngày nguồn; chưa có danh sách để xác nhận các lần mua riêng. Nguồn chấp nhận: C28, C42, C31. C28 đồng thời hỗ trợ số đếm và merchant mới, giảm lặp tài liệu trong budget sáu.
  Evidence: `features.trans_today=5.0`, `features.time_since_last_min=230.21666666666667`.
- **time**: Kiểm tra timezone/timestamp 22 giờ, không gọi là trái thói quen với night rate gần một nửa. Nguồn chấp nhận: C20, C43. C20 nêu đúng giới hạn diễn giải của night_rate.
  Evidence: `transaction.trans_date_trans_time="2020-09-05T22:37:59"`, `features.user_night_rate=0.4909090909090909`.
- **merchant_category**: Xác minh merchant mới ngay cả khi category không đổi; không suy ra category lần đầu. Nguồn chấp nhận: C28, C33, C44. Merchant mới và category_switch là các khái niệm khác nhau, được C28/C33 làm rõ.
  Evidence: `features.merchant_first_use=1.0`, `features.category_first_use=0.0`, `features.category_switch=0.0`.

**Lựa chọn tham khảo và lý do từng chunk:**

| Chunk | Mục | Grade | Hỗ trợ | Lý do và đoạn nguồn |
| --- | --- | ---: | --- | --- |
| [C18](#chunk-c18) | Số tiền: đọc chênh lệch so với lịch sử quan sát | 2 | amount | C18 hữu ích để giải thích đúng thống kê; C41 chuyển thành yêu cầu nguồn/chứng từ. Nguồn: “Đề xuất kiểm tra chứng từ và phạm vi lịch sử; nếu có điều kiện, đối chiếu nhóm danh mục tương ứng.” Nguồn: “Nếu lịch sử quá ít hoặc độ phân tán nhỏ, nêu độ nhạy của phép so sánh thay vì gọi số tiền chắc chắn bất thường đối với khách hàng.” |
| [C41](#chunk-c41) | Lập yêu cầu xác minh số tiền và chứng từ | 2 | amount | C18 hữu ích để giải thích đúng thống kê; C41 chuyển thành yêu cầu nguồn/chứng từ. Nguồn: “Với nhóm số tiền, checklist cần nêu rõ đối chiếu transaction.amt với chứng từ nguồn và thống kê lịch sử nào đang có.” |
| [C28](#chunk-c28) | Đối soát tần suất và merchant mới | 2 | frequency, merchant_category | C28 đồng thời hỗ trợ số đếm và merchant mới, giảm lặp tài liệu trong budget sáu.; Merchant mới và category_switch là các khái niệm khác nhau, được C28/C33 làm rõ. Nguồn: “trans_today là số đếm trong ngày nguồn, không phải cửa sổ hai mươi bốn giờ trượt.” Nguồn: “merchant_first_use và category_first_use chỉ cho biết merchant hoặc danh mục chưa xuất hiện trong lịch sử hệ thống quan sát.” |
| [C20](#chunk-c20) | Thời điểm: ban đêm không đồng nghĩa khác thói quen | 2 | time | C20 nêu đúng giới hạn diễn giải của night_rate. Nguồn: “Đề xuất kiểm tra thời gian giao dịch gốc và quy ước nguồn, rồi mới xem có thể đối chiếu hành vi trước đây hay không.” |
| [C38](#chunk-c38) | Xác minh khách hàng trong checklist | 1 | bổ trợ/có điều kiện | Chỉ đề xuất xác minh qua kênh được phép và ghi nguồn; evidence chưa có phản hồi khách hàng. Nguồn: “Chưa có phản hồi thì brief phải giữ trạng thái chưa xác minh.” |
| [C36](#chunk-c36) | Phân biệt tín hiệu với bằng chứng | 1 | bổ trợ/có điều kiện | Chưa có chứng từ/xác minh khách hàng; tách tín hiệu cần review khỏi bằng chứng xác nhận. Nguồn: “Risk score, routing và các thuộc tính của giao dịch là cơ sở chọn hồ sơ để xem xét.” |

**Phương án thay thế/bổ sung đã xem:**

- [C19](#chunk-c19) — Số tiền: kiểm tra các giải thích thay thế: C18 hữu ích để giải thích đúng thống kê; C41 chuyển thành yêu cầu nguồn/chứng từ.
- [C42](#chunk-c42) — Lập yêu cầu đối soát giao dịch liên tiếp: C28 đồng thời hỗ trợ số đếm và merchant mới, giảm lặp tài liệu trong budget sáu.
- [C31](#chunk-c31) — Tần suất: khoảng cách thời gian và số đếm trong ngày: C28 đồng thời hỗ trợ số đếm và merchant mới, giảm lặp tài liệu trong budget sáu.
- [C43](#chunk-c43) — Lập yêu cầu xác minh thời điểm và vị trí: C20 nêu đúng giới hạn diễn giải của night_rate.
- [C33](#chunk-c33) — Merchant và danh mục mới trong lịch sử quan sát: Merchant mới và category_switch là các khái niệm khác nhau, được C28/C33 làm rõ.
- [C44](#chunk-c44) — Lập yêu cầu xác minh merchant và danh mục: Merchant mới và category_switch là các khái niệm khác nhau, được C28/C33 làm rõ.

**Không ưu tiên cho ca này:**

- [C16](#chunk-c16) — Xác minh địa lý và khoảng cách: distance_zscore=0,716 không ủng hộ một nhánh địa lý bất thường.
- [C30](#chunk-c30) — Cold start và lịch sử ít mẫu: Có 275 giao dịch trước.
- [C51](#chunk-c51) — Kết thúc xử lý và giữ lịch sử: Risk Low không cho phép tự đóng case legitimate.

<a id="case-12"></a>
## 12. mltest-51f122f07961866d

Dữ liệu giao dịch nguồn: `{"amt": 1.99, "category": "travel", "trans_date_trans_time": "2020-09-14T16:41:37"}`.

1,99 travel lúc 16:41; bốn giao dịch/ngày, cách trước 137,18 phút; merchant mới trong 379 giao dịch trước nhưng category đã có. Category travel không chứng minh di chuyển; 82 km có distance_zscore=0,224.

**Nhu cầu bắt buộc và đoạn đáp ứng:**

- **frequency**: Đối soát số đếm bốn giao dịch theo ngày nguồn và trạng thái thực, không coi khoảng cách hơn hai giờ là rapid succession. Nguồn chấp nhận: C31, C42, C28. C31 giải thích đại lượng; C42 chỉ rõ nguồn đối soát.
  Evidence: `features.trans_today=4.0`, `features.time_since_last_min=137.18333333333334`.
- **merchant_category**: Xác minh merchant mới trong lịch sử quan sát; không gọi category travel là mới hoặc suy ra một chuyến đi. Nguồn chấp nhận: C33, C44, C28. C33/C44 hỗ trợ first_use và kiểm tra merchant thực tế, không cần toàn bộ nhóm địa lý.
  Evidence: `features.merchant_first_use=1.0`, `features.category_first_use=0.0`, `transaction.category="travel"`.

**Lựa chọn tham khảo và lý do từng chunk:**

| Chunk | Mục | Grade | Hỗ trợ | Lý do và đoạn nguồn |
| --- | --- | ---: | --- | --- |
| [C31](#chunk-c31) | Tần suất: khoảng cách thời gian và số đếm trong ngày | 2 | frequency | C31 giải thích đại lượng; C42 chỉ rõ nguồn đối soát. Nguồn: “trans_today tính cả giao dịch hiện tại theo ngày nguồn.” Nguồn: “Đề xuất đối chiếu các mã tham chiếu, thời điểm, số tiền và trạng thái nguồn để xác định có nhiều giao dịch riêng biệt hay chỉ là thông điệp được gửi lại.” |
| [C42](#chunk-c42) | Lập yêu cầu đối soát giao dịch liên tiếp | 2 | frequency | C31 giải thích đại lượng; C42 chỉ rõ nguồn đối soát. Nguồn: “Mục đích là phân biệt các lần mua riêng biệt, retry kỹ thuật và ghi nhận trùng nghiệp vụ.” |
| [C33](#chunk-c33) | Merchant và danh mục mới trong lịch sử quan sát | 2 | merchant_category | C33/C44 hỗ trợ first_use và kiểm tra merchant thực tế, không cần toàn bộ nhóm địa lý. Nguồn: “category_switch chỉ phản ánh thay đổi so với danh mục của giao dịch trước; đổi danh mục là hành vi có thể bình thường.” Nguồn: “Đề xuất đối chiếu chứng từ, loại hàng hóa hoặc dịch vụ nếu có, và cách token merchant được tạo ở nguồn.” |
| [C44](#chunk-c44) | Lập yêu cầu xác minh merchant và danh mục | 2 | merchant_category | C33/C44 hỗ trợ first_use và kiểm tra merchant thực tế, không cần toàn bộ nhóm địa lý. Nguồn: “Với nhóm merchant hoặc danh mục, đối chiếu thông tin merchant và chứng từ qua nguồn được phép, kiểm tra có khác cách mã hóa hay cách phân loại không.” |
| [C38](#chunk-c38) | Xác minh khách hàng trong checklist | 1 | bổ trợ/có điều kiện | Chỉ đề xuất xác minh qua kênh được phép và ghi nguồn; evidence chưa có phản hồi khách hàng. Nguồn: “Chưa có phản hồi thì brief phải giữ trạng thái chưa xác minh.” |
| [C36](#chunk-c36) | Phân biệt tín hiệu với bằng chứng | 1 | bổ trợ/có điều kiện | Chưa có chứng từ/xác minh khách hàng; tách tín hiệu cần review khỏi bằng chứng xác nhận. Nguồn: “Risk score, routing và các thuộc tính của giao dịch là cơ sở chọn hồ sơ để xem xét.” |

**Phương án thay thế/bổ sung đã xem:**

- [C28](#chunk-c28) — Đối soát tần suất và merchant mới: C31 giải thích đại lượng; C42 chỉ rõ nguồn đối soát.; C33/C44 hỗ trợ first_use và kiểm tra merchant thực tế, không cần toàn bộ nhóm địa lý.

**Không ưu tiên cho ca này:**

- [C16](#chunk-c16) — Xác minh địa lý và khoảng cách: Tên category travel và khoảng cách 82 không đủ để tạo bất thường địa lý.
- [C20](#chunk-c20) — Thời điểm: ban đêm không đồng nghĩa khác thói quen: Giờ 16 không thuộc ban đêm.
- [C41](#chunk-c41) — Lập yêu cầu xác minh số tiền và chứng từ: Số tiền z=-0,622 không phải khoản tăng bất thường.

<a id="case-13"></a>
## 13. mltest-5621192ac1649d39

Dữ liệu giao dịch nguồn: `{"amt": 217.91, "category": "misc_net", "trans_date_trans_time": "2020-09-22T22:14:05"}`.

217,91 misc_net lúc 22:14; amount z=2,043 và distance z=2,068 đều chỉ hơi trên ngưỡng feature. Tám giao dịch/ngày cách trước 156,78 phút, merchant mới trong 501 giao dịch trước. Có năm câu hỏi xác minh; không gọi tám lần là chuỗi rapid hay suy ra di chuyển chủ thẻ.

**Nhu cầu bắt buộc và đoạn đáp ứng:**

- **amount**: Kiểm tra chứng từ/đơn vị và baseline khi amt_zscore chỉ 2,043; không làm tròn thành một mức chắc chắn nghiêm trọng. Nguồn chấp nhận: C41, C18. C41 cung cấp hành động đối chiếu, C18 giữ giới hạn thống kê.
  Evidence: `transaction.amt=217.91`, `features.amt_zscore=2.042793584932783`, `features.amt_mean_card=44.00419161676655`, `features.amt_std_card=85.12136602049576`.
- **frequency**: Đối soát tám giao dịch trong ngày với nguồn và mã tham chiếu; không có bằng chứng burst từ khoảng cách 156 phút. Nguồn chấp nhận: C28, C42, C31. C28 có hướng dẫn số đếm và có thể dùng chung cho merchant.
  Evidence: `features.trans_today=8.0`, `features.time_since_last_min=156.78333333333333`.
- **geography**: Đối chiếu khoảng cách 141 với baseline quan sát và ý nghĩa tọa độ; speed 33,67 không phải bằng chứng impossible travel. Nguồn chấp nhận: C43, C21, C16. C43/C21 yêu cầu kiểm tra nguồn tọa độ/thời gian trước khi dựng hành trình.
  Evidence: `features.distance_km=141.0`, `features.distance_zscore=2.067572963635863`, `features.km_per_hour=33.666666666666664`, `features.is_impossible_travel=0.0`.
- **time**: Kiểm tra thời điểm 22 giờ và timezone; night_rate khoảng 28,1% không xác nhận lệch thói quen. Nguồn chấp nhận: C43, C20. C43 hỗ trợ đồng thời thời gian và địa lý trong giới hạn sáu chunk.
  Evidence: `transaction.trans_date_trans_time="2020-09-22T22:14:05"`, `features.user_night_rate=0.281437125748503`, `features.is_night=1.0`.
- **merchant_category**: Đối chiếu merchant mới trong 501 giao dịch trước và chứng từ; category misc_net đã xuất hiện. Nguồn chấp nhận: C28, C44, C33. Phần merchant của C28 đủ làm nguồn yêu cầu xác minh, không cần lấy hết các mục merchant.
  Evidence: `features.merchant_first_use=1.0`, `features.category_first_use=0.0`, `features.trans_num_per_card=502.0`.

**Lựa chọn tham khảo và lý do từng chunk:**

| Chunk | Mục | Grade | Hỗ trợ | Lý do và đoạn nguồn |
| --- | --- | ---: | --- | --- |
| [C41](#chunk-c41) | Lập yêu cầu xác minh số tiền và chứng từ | 2 | amount | C41 cung cấp hành động đối chiếu, C18 giữ giới hạn thống kê. Nguồn: “Với nhóm số tiền, checklist cần nêu rõ đối chiếu transaction.amt với chứng từ nguồn và thống kê lịch sử nào đang có.” |
| [C28](#chunk-c28) | Đối soát tần suất và merchant mới | 2 | frequency, merchant_category | C28 có hướng dẫn số đếm và có thể dùng chung cho merchant.; Phần merchant của C28 đủ làm nguồn yêu cầu xác minh, không cần lấy hết các mục merchant. Nguồn: “trans_today là số đếm trong ngày nguồn, không phải cửa sổ hai mươi bốn giờ trượt.” Nguồn: “merchant_first_use và category_first_use chỉ cho biết merchant hoặc danh mục chưa xuất hiện trong lịch sử hệ thống quan sát.” |
| [C43](#chunk-c43) | Lập yêu cầu xác minh thời điểm và vị trí | 2 | geography, time | C43/C21 yêu cầu kiểm tra nguồn tọa độ/thời gian trước khi dựng hành trình.; C43 hỗ trợ đồng thời thời gian và địa lý trong giới hạn sáu chunk. Nguồn: “Với nhóm thời điểm hoặc địa lý, yêu cầu đối chiếu timestamp nguồn, quy ước múi giờ và ý nghĩa tọa độ được cung cấp.” |
| [C38](#chunk-c38) | Xác minh khách hàng trong checklist | 1 | bổ trợ/có điều kiện | Chỉ đề xuất xác minh qua kênh được phép và ghi nguồn; evidence chưa có phản hồi khách hàng. Nguồn: “Chưa có phản hồi thì brief phải giữ trạng thái chưa xác minh.” |
| [C36](#chunk-c36) | Phân biệt tín hiệu với bằng chứng | 1 | bổ trợ/có điều kiện | Chưa có chứng từ/xác minh khách hàng; tách tín hiệu cần review khỏi bằng chứng xác nhận. Nguồn: “Risk score, routing và các thuộc tính của giao dịch là cơ sở chọn hồ sơ để xem xét.” |
| [C40](#chunk-c40) | Quyền hạn và giới hạn đầu ra | 1 | bổ trợ/có điều kiện | Checklist là đề xuất; không tự chặn/hoàn tiền/sửa score/đóng case hoặc coi đề xuất chuyển cấp là đã được duyệt. Nguồn: “LLM không được khóa tài khoản, chặn giao dịch, hoàn tiền, sửa model score hoặc đóng case.” |

**Phương án thay thế/bổ sung đã xem:**

- [C18](#chunk-c18) — Số tiền: đọc chênh lệch so với lịch sử quan sát: C41 cung cấp hành động đối chiếu, C18 giữ giới hạn thống kê.
- [C42](#chunk-c42) — Lập yêu cầu đối soát giao dịch liên tiếp: C28 có hướng dẫn số đếm và có thể dùng chung cho merchant.
- [C31](#chunk-c31) — Tần suất: khoảng cách thời gian và số đếm trong ngày: C28 có hướng dẫn số đếm và có thể dùng chung cho merchant.
- [C21](#chunk-c21) — Địa lý: giới hạn của tọa độ và phép tính tốc độ: C43/C21 yêu cầu kiểm tra nguồn tọa độ/thời gian trước khi dựng hành trình.
- [C16](#chunk-c16) — Xác minh địa lý và khoảng cách: C43/C21 yêu cầu kiểm tra nguồn tọa độ/thời gian trước khi dựng hành trình.
- [C20](#chunk-c20) — Thời điểm: ban đêm không đồng nghĩa khác thói quen: C43 hỗ trợ đồng thời thời gian và địa lý trong giới hạn sáu chunk.
- [C44](#chunk-c44) — Lập yêu cầu xác minh merchant và danh mục: Phần merchant của C28 đủ làm nguồn yêu cầu xác minh, không cần lấy hết các mục merchant.
- [C33](#chunk-c33) — Merchant và danh mục mới trong lịch sử quan sát: Phần merchant của C28 đủ làm nguồn yêu cầu xác minh, không cần lấy hết các mục merchant.

**Không ưu tiên cho ca này:**

- [C30](#chunk-c30) — Cold start và lịch sử ít mẫu: Có 501 giao dịch trước.
- [C39](#chunk-c39) — Ghi nhận bằng chứng mâu thuẫn: Nhiều cờ không có nghĩa đã có bằng chứng mâu thuẫn.
- [C47](#chunk-c47) — Sắp xếp hàng đợi và nhận việc: Quy tắc nhận việc không giúp đối chiếu dữ kiện của các nhu cầu trên.

<a id="case-14"></a>
## 14. mltest-ed6fdefa3d042f1e

Dữ liệu giao dịch nguồn: `{"amt": 17.59, "category": "health_fitness", "trans_date_trans_time": "2020-09-23T14:21:44"}`.

17,59 health_fitness lúc 14:21; hai giao dịch/ngày cách trước 167,77 phút, amount z=-0,484, khoảng cách 108 km nhưng z=1,082. Merchant/category đã có; category_switch=1 chỉ là đổi so với lần trước. Medium không tạo thêm tín hiệu bất thường.

**Nhu cầu bắt buộc và đoạn đáp ứng:**

- **general_review**: Đối chiếu chứng từ/giao dịch nguồn và hiểu đúng nhãn health_fitness, giữ khác biệt giữa thống kê lịch sử và bản ghi chi tiết; không tạo chủ đề bất thường chỉ từ Medium. Nguồn chấp nhận: C37, C04, C14. C37 là hành động đối chiếu; C04/C14 giúp không hiểu sai dữ liệu nguồn/category.
  Evidence: `transaction.amt=17.59`, `transaction.category="health_fitness"`, `features.category_switch=1.0`, `features.merchant_first_use=0.0`, `features.category_first_use=0.0`, `risk="medium"`.

**Lựa chọn tham khảo và lý do từng chunk:**

| Chunk | Mục | Grade | Hỗ trợ | Lý do và đoạn nguồn |
| --- | --- | ---: | --- | --- |
| [C37](#chunk-c37) | Đối chiếu thông tin giao dịch | 2 | general_review | C37 là hành động đối chiếu; C04/C14 giúp không hiểu sai dữ liệu nguồn/category. Nguồn: “đối chiếu số tiền, thời gian và mã tham chiếu ở nguồn đó với transaction đang xem.” |
| [C14](#chunk-c14) | Kiểm tra danh mục giao dịch | 2 | general_review | C37 là hành động đối chiếu; C04/C14 giúp không hiểu sai dữ liệu nguồn/category. Nguồn: “Các nhãn shopping_net, grocery_pos hoặc gas_transport không đủ để biết merchant cụ thể, phương thức xác thực, thiết bị hay danh tính người mua.” |
| [C24](#chunk-c24) | Xác định có dữ liệu lịch sử hay chưa | 1 | bổ trợ/có điều kiện | Snapshot có thống kê nhưng không có danh sách giao dịch nguồn; không nói thiếu toàn bộ lịch sử hoặc tự ghép giao dịch. Nguồn: “Phân biệt có thống kê tổng hợp với có danh sách giao dịch gốc và ghi đúng phần còn thiếu thay vì luôn nói không có lịch sử.” |
| [C36](#chunk-c36) | Phân biệt tín hiệu với bằng chứng | 1 | bổ trợ/có điều kiện | Chưa có chứng từ/xác minh khách hàng; tách tín hiệu cần review khỏi bằng chứng xác nhận. Nguồn: “Risk score, routing và các thuộc tính của giao dịch là cơ sở chọn hồ sơ để xem xét.” |
| [C38](#chunk-c38) | Xác minh khách hàng trong checklist | 1 | bổ trợ/có điều kiện | Chỉ đề xuất xác minh qua kênh được phép và ghi nguồn; evidence chưa có phản hồi khách hàng. Nguồn: “Chưa có phản hồi thì brief phải giữ trạng thái chưa xác minh.” |

**Phương án thay thế/bổ sung đã xem:**

- [C04](#chunk-c04) — Đối chiếu dữ liệu gốc: C37 là hành động đối chiếu; C04/C14 giúp không hiểu sai dữ liệu nguồn/category.

**Không ưu tiên cho ca này:**

- [C44](#chunk-c44) — Lập yêu cầu xác minh merchant và danh mục: Không merchant/category first_use; category_switch không đủ.
- [C16](#chunk-c16) — Xác minh địa lý và khoảng cách: 108 km không tự là vị trí bất thường khi z=1,082.
- [C42](#chunk-c42) — Lập yêu cầu đối soát giao dịch liên tiếp: Chỉ hai giao dịch/ngày, không rapid.
- [C41](#chunk-c41) — Lập yêu cầu xác minh số tiền và chứng từ: Số tiền thấp hơn trung bình và không có tín hiệu chênh lệch tăng.

<a id="case-15"></a>
## 15. mltest-a6e0c279077b24f1

Dữ liệu giao dịch nguồn: `{"amt": 266.58, "category": "grocery_pos", "trans_date_trans_time": "2020-10-09T10:12:05"}`.

266,58 grocery_pos lúc 10:12; có 562 giao dịch trước, global amount z=1,239 và unusual_amount=0 nhưng category z=4,058. Ba giao dịch/ngày, cách trước 312,75 phút, địa lý z âm và merchant/category đã có. Cần review chung cùng câu hỏi có điều kiện về baseline category.

**Nhu cầu bắt buộc và đoạn đáp ứng:**

- **general_review**: Đối chiếu số tiền/danh mục và chứng từ nguồn; risk High không cho biết feature nào góp phần nếu chưa có attribution. Nguồn chấp nhận: C37, C04. Hai đoạn này có hành động kiểm tra đầu vào mà không tự tạo bất thường.
  Evidence: `transaction.amt=266.58`, `transaction.category="grocery_pos"`, `risk="high"`, `features.has_history=1.0`.

**Có điều kiện — amount:** Category z=4,058 cần đối chiếu số mẫu/mean/std category và chứng từ; thiếu các thống kê đó nên không áp ngưỡng global hoặc tự tuyên bố số tiền bất thường.

**Lựa chọn tham khảo và lý do từng chunk:**

| Chunk | Mục | Grade | Hỗ trợ | Lý do và đoạn nguồn |
| --- | --- | ---: | --- | --- |
| [C37](#chunk-c37) | Đối chiếu thông tin giao dịch | 2 | general_review | Hai đoạn này có hành động kiểm tra đầu vào mà không tự tạo bất thường. Nguồn: “đối chiếu số tiền, thời gian và mã tham chiếu ở nguồn đó với transaction đang xem.” |
| [C18](#chunk-c18) | Số tiền: đọc chênh lệch so với lịch sử quan sát | 1 | bổ trợ/có điều kiện | Đọc chênh lệch theo category và kiểm tra độ nhạy/phạm vi lịch sử; không coi 562 mẫu toàn thẻ là số mẫu category. Nguồn: “Đề xuất kiểm tra chứng từ và phạm vi lịch sử; nếu có điều kiện, đối chiếu nhóm danh mục tương ứng.” Nguồn: “Nếu lịch sử quá ít hoặc độ phân tán nhỏ, nêu độ nhạy của phép so sánh thay vì gọi số tiền chắc chắn bất thường đối với khách hàng.” |
| [C41](#chunk-c41) | Lập yêu cầu xác minh số tiền và chứng từ | 1 | bổ trợ/có điều kiện | Nếu bổ sung được baseline category, đối chiếu khoản 266,58 với chứng từ và đơn vị nguồn. Nguồn: “Với nhóm số tiền, checklist cần nêu rõ đối chiếu transaction.amt với chứng từ nguồn và thống kê lịch sử nào đang có.” |
| [C12](#chunk-c12) | Vai trò của score và mức ưu tiên | 1 | bổ trợ/có điều kiện | Đọc risk/score theo phiên bản routing; không coi score là xác nhận gian lận hoặc xác suất đã hiệu chỉnh. Nguồn: “Không diễn giải score như xác suất đã hiệu chỉnh khi chưa có đánh giá calibration.” |
| [C38](#chunk-c38) | Xác minh khách hàng trong checklist | 1 | bổ trợ/có điều kiện | Chỉ đề xuất xác minh qua kênh được phép và ghi nguồn; evidence chưa có phản hồi khách hàng. Nguồn: “Chưa có phản hồi thì brief phải giữ trạng thái chưa xác minh.” |
| [C40](#chunk-c40) | Quyền hạn và giới hạn đầu ra | 1 | bổ trợ/có điều kiện | Checklist là đề xuất; không tự chặn/hoàn tiền/sửa score/đóng case hoặc coi đề xuất chuyển cấp là đã được duyệt. Nguồn: “LLM không được khóa tài khoản, chặn giao dịch, hoàn tiền, sửa model score hoặc đóng case.” |

**Phương án thay thế/bổ sung đã xem:**

- [C04](#chunk-c04) — Đối chiếu dữ liệu gốc: Hai đoạn này có hành động kiểm tra đầu vào mà không tự tạo bất thường.

**Không ưu tiên cho ca này:**

- [C42](#chunk-c42) — Lập yêu cầu đối soát giao dịch liên tiếp: Ba giao dịch/ngày và khoảng cách hơn năm giờ không đủ để mở nhánh tần suất cao.
- [C20](#chunk-c20) — Thời điểm: ban đêm không đồng nghĩa khác thói quen: Giờ 10 không phải ban đêm.
- [C44](#chunk-c44) — Lập yêu cầu xác minh merchant và danh mục: Category_switch=1 nhưng merchant/category first_use đều 0.
- [C16](#chunk-c16) — Xác minh địa lý và khoảng cách: distance_zscore=-1,232, không có dấu hiệu địa lý.

<a id="case-16"></a>
## 16. mltest-c9b2b95c570dc937

Dữ liệu giao dịch nguồn: `{"amt": 12.72, "category": "health_fitness", "trans_date_trans_time": "2020-10-10T22:34:01"}`.

12,72 health_fitness lúc 22:34; bốn giao dịch/ngày cách trước 146,03 phút, merchant mới nhưng category không mới trên 579 giao dịch trước. Số tiền và địa lý đều thấp hơn trung bình; không diễn giải merchant_first_use thành category_first_use.

**Nhu cầu bắt buộc và đoạn đáp ứng:**

- **frequency**: Đối soát bốn giao dịch theo ngày nguồn, xác định retry/trùng hoặc các lần mua riêng từ chứng từ và mã tham chiếu. Nguồn chấp nhận: C31, C42, C28. C31/C42 trả lời cụ thể về số đếm và trạng thái nguồn.
  Evidence: `features.trans_today=4.0`, `features.time_since_last_min=146.03333333333333`.
- **time**: Đối chiếu đồng hồ nguồn 22 giờ và timezone; night_rate 30,4% không chứng minh lệch thói quen. Nguồn chấp nhận: C20, C43. C20 có đúng giới hạn diễn giải thời điểm của ca.
  Evidence: `transaction.trans_date_trans_time="2020-10-10T22:34:01"`, `features.is_night=1.0`, `features.user_night_rate=0.30397236614853196`.
- **merchant_category**: Xác minh merchant mới, giữ category đã từng xuất hiện và tránh suy danh tính/phương thức giao dịch. Nguồn chấp nhận: C44, C33, C28. C44/C33 hỗ trợ chứng từ và ranh giới first_use, không chỉ tên nhóm.
  Evidence: `features.merchant_first_use=1.0`, `features.category_first_use=0.0`, `transaction.category="health_fitness"`.

**Lựa chọn tham khảo và lý do từng chunk:**

| Chunk | Mục | Grade | Hỗ trợ | Lý do và đoạn nguồn |
| --- | --- | ---: | --- | --- |
| [C31](#chunk-c31) | Tần suất: khoảng cách thời gian và số đếm trong ngày | 2 | frequency | C31/C42 trả lời cụ thể về số đếm và trạng thái nguồn. Nguồn: “trans_today tính cả giao dịch hiện tại theo ngày nguồn.” Nguồn: “Đề xuất đối chiếu các mã tham chiếu, thời điểm, số tiền và trạng thái nguồn để xác định có nhiều giao dịch riêng biệt hay chỉ là thông điệp được gửi lại.” |
| [C42](#chunk-c42) | Lập yêu cầu đối soát giao dịch liên tiếp | 2 | frequency | C31/C42 trả lời cụ thể về số đếm và trạng thái nguồn. Nguồn: “Mục đích là phân biệt các lần mua riêng biệt, retry kỹ thuật và ghi nhận trùng nghiệp vụ.” |
| [C20](#chunk-c20) | Thời điểm: ban đêm không đồng nghĩa khác thói quen | 2 | time | C20 có đúng giới hạn diễn giải thời điểm của ca. Nguồn: “Đề xuất kiểm tra thời gian giao dịch gốc và quy ước nguồn, rồi mới xem có thể đối chiếu hành vi trước đây hay không.” |
| [C44](#chunk-c44) | Lập yêu cầu xác minh merchant và danh mục | 2 | merchant_category | C44/C33 hỗ trợ chứng từ và ranh giới first_use, không chỉ tên nhóm. Nguồn: “Với nhóm merchant hoặc danh mục, đối chiếu thông tin merchant và chứng từ qua nguồn được phép, kiểm tra có khác cách mã hóa hay cách phân loại không.” |
| [C38](#chunk-c38) | Xác minh khách hàng trong checklist | 1 | bổ trợ/có điều kiện | Chỉ đề xuất xác minh qua kênh được phép và ghi nguồn; evidence chưa có phản hồi khách hàng. Nguồn: “Chưa có phản hồi thì brief phải giữ trạng thái chưa xác minh.” |
| [C36](#chunk-c36) | Phân biệt tín hiệu với bằng chứng | 1 | bổ trợ/có điều kiện | Chưa có chứng từ/xác minh khách hàng; tách tín hiệu cần review khỏi bằng chứng xác nhận. Nguồn: “Risk score, routing và các thuộc tính của giao dịch là cơ sở chọn hồ sơ để xem xét.” |

**Phương án thay thế/bổ sung đã xem:**

- [C28](#chunk-c28) — Đối soát tần suất và merchant mới: C31/C42 trả lời cụ thể về số đếm và trạng thái nguồn.; C44/C33 hỗ trợ chứng từ và ranh giới first_use, không chỉ tên nhóm.
- [C43](#chunk-c43) — Lập yêu cầu xác minh thời điểm và vị trí: C20 có đúng giới hạn diễn giải thời điểm của ca.
- [C33](#chunk-c33) — Merchant và danh mục mới trong lịch sử quan sát: C44/C33 hỗ trợ chứng từ và ranh giới first_use, không chỉ tên nhóm.

**Không ưu tiên cho ca này:**

- [C41](#chunk-c41) — Lập yêu cầu xác minh số tiền và chứng từ: Amount z=-0,680 không hỗ trợ khoản tăng bất thường.
- [C16](#chunk-c16) — Xác minh địa lý và khoảng cách: Distance z=-0,772, không impossible travel.
- [C30](#chunk-c30) — Cold start và lịch sử ít mẫu: Không phải lịch sử ít mẫu với 579 giao dịch trước.

<a id="case-17"></a>
## 17. mltest-caffba2b1895a7df

Dữ liệu giao dịch nguồn: `{"amt": 11.42, "category": "kids_pets", "trans_date_trans_time": "2020-10-12T23:00:10"}`.

11,42 kids_pets lúc 23:00; bảy giao dịch/ngày cách trước 5,717 phút. Khoảng cách gần nhưng không dưới năm phút, is_rapid_succession=0. Merchant/category đã có, địa lý z=1,093 và speed 155 là xấp xỉ, không phải hành trình đã xác nhận.

**Nhu cầu bắt buộc và đoạn đáp ứng:**

- **frequency**: Đối soát bảy giao dịch/ngày và nguồn thời gian; không gọi cờ rapid đã bật vì khoảng cách 5,717 phút. Nguồn chấp nhận: C31, C42, C32. C31 giúp đọc đúng số đếm và thời gian; C42/C32 đặt câu hỏi retry/trùng ở mức cần kiểm tra.
  Evidence: `features.trans_today=7.0`, `features.time_since_last_min=5.716666666666667`, `features.is_rapid_succession=0.0`.
- **time**: Kiểm tra timezone/timestamp 23 giờ, không gọi khác thói quen từ night_rate 36,7%. Nguồn chấp nhận: C20, C43. C20 có hướng dẫn ban đêm và giới hạn lịch sử phù hợp.
  Evidence: `transaction.trans_date_trans_time="2020-10-12T23:00:10"`, `features.user_night_rate=0.36674259681093396`, `features.is_night=1.0`.

**Lựa chọn tham khảo và lý do từng chunk:**

| Chunk | Mục | Grade | Hỗ trợ | Lý do và đoạn nguồn |
| --- | --- | ---: | --- | --- |
| [C31](#chunk-c31) | Tần suất: khoảng cách thời gian và số đếm trong ngày | 2 | frequency | C31 giúp đọc đúng số đếm và thời gian; C42/C32 đặt câu hỏi retry/trùng ở mức cần kiểm tra. Nguồn: “trans_today tính cả giao dịch hiện tại theo ngày nguồn.” Nguồn: “Đề xuất đối chiếu các mã tham chiếu, thời điểm, số tiền và trạng thái nguồn để xác định có nhiều giao dịch riêng biệt hay chỉ là thông điệp được gửi lại.” |
| [C42](#chunk-c42) | Lập yêu cầu đối soát giao dịch liên tiếp | 2 | frequency | C31 giúp đọc đúng số đếm và thời gian; C42/C32 đặt câu hỏi retry/trùng ở mức cần kiểm tra. Nguồn: “Mục đích là phân biệt các lần mua riêng biệt, retry kỹ thuật và ghi nhận trùng nghiệp vụ.” |
| [C20](#chunk-c20) | Thời điểm: ban đêm không đồng nghĩa khác thói quen | 2 | time | C20 có hướng dẫn ban đêm và giới hạn lịch sử phù hợp. Nguồn: “Đề xuất kiểm tra thời gian giao dịch gốc và quy ước nguồn, rồi mới xem có thể đối chiếu hành vi trước đây hay không.” |
| [C38](#chunk-c38) | Xác minh khách hàng trong checklist | 1 | bổ trợ/có điều kiện | Chỉ đề xuất xác minh qua kênh được phép và ghi nguồn; evidence chưa có phản hồi khách hàng. Nguồn: “Chưa có phản hồi thì brief phải giữ trạng thái chưa xác minh.” |
| [C36](#chunk-c36) | Phân biệt tín hiệu với bằng chứng | 1 | bổ trợ/có điều kiện | Chưa có chứng từ/xác minh khách hàng; tách tín hiệu cần review khỏi bằng chứng xác nhận. Nguồn: “Risk score, routing và các thuộc tính của giao dịch là cơ sở chọn hồ sơ để xem xét.” |

**Phương án thay thế/bổ sung đã xem:**

- [C32](#chunk-c32) — Tần suất: phân biệt retry, trùng dữ liệu và mua nhiều lần: C31 giúp đọc đúng số đếm và thời gian; C42/C32 đặt câu hỏi retry/trùng ở mức cần kiểm tra.
- [C43](#chunk-c43) — Lập yêu cầu xác minh thời điểm và vị trí: C20 có hướng dẫn ban đêm và giới hạn lịch sử phù hợp.

**Không ưu tiên cho ca này:**

- [C44](#chunk-c44) — Lập yêu cầu xác minh merchant và danh mục: Merchant/category first_use đều 0.
- [C41](#chunk-c41) — Lập yêu cầu xác minh số tiền và chứng từ: Số tiền z=-0,305 không phải khoản tăng.
- [C16](#chunk-c16) — Xác minh địa lý và khoảng cách: Khoảng cách z=1,093 và impossible_travel=0; speed xấp xỉ không đủ để tự thêm nhóm bất thường địa lý.

<a id="case-18"></a>
## 18. mltest-555a340796a32b98

Dữ liệu giao dịch nguồn: `{"amt": 960.89, "category": "misc_net", "trans_date_trans_time": "2020-10-16T22:27:38"}`.

960,89 misc_net lúc 22:27; global z=4,697 dù vẫn dưới max lịch sử 1030,08. Bốn giao dịch trong ngày nhưng cách trước 1141,53 phút, không burst. Merchant mới trên 142 giao dịch trước; địa lý gần baseline và night_rate 45,8%.

**Nhu cầu bắt buộc và đoạn đáp ứng:**

- **amount**: Đối chiếu chênh lệch theo mean/std và chứng từ; không nói vượt max hoặc hạn mức vì 960,89 vẫn dưới max quan sát. Nguồn chấp nhận: C18, C41, C19. C18 phân biệt thống kê, C41 yêu cầu chứng từ, C19 giữ giải thích mua hợp lệ như giả thuyết.
  Evidence: `transaction.amt=960.89`, `features.amt_zscore=4.696934141304975`, `features.amt_max_card=1030.08`, `features.amt_mean_card=104.70239436619715`.
- **frequency**: Đối soát bốn giao dịch theo ngày nguồn; khoảng cách 1141 phút không hỗ trợ nhận xét thanh toán dồn dập. Nguồn chấp nhận: C28, C42, C31. C28 có phần số đếm nguồn và dùng chung được với merchant.
  Evidence: `features.trans_today=4.0`, `features.time_since_last_min=1141.5333333333333`.
- **time**: Xác minh giờ 22 và timezone; không suy ra khung ít gặp với night_rate gần 46%. Nguồn chấp nhận: C20, C43. C20 ngăn diễn giải ban đêm thành lệch thói quen.
  Evidence: `transaction.trans_date_trans_time="2020-10-16T22:27:38"`, `features.user_night_rate=0.45774647887323944`.
- **merchant_category**: Kiểm tra merchant mới trong phạm vi 142 giao dịch trước, category đã có lịch sử. Nguồn chấp nhận: C28, C44, C33. C28/C44/C33 có nội dung xác minh first_use cụ thể, không cần gom mọi chunk merchant.
  Evidence: `features.merchant_first_use=1.0`, `features.category_first_use=0.0`, `features.trans_num_per_card=143.0`.

**Lựa chọn tham khảo và lý do từng chunk:**

| Chunk | Mục | Grade | Hỗ trợ | Lý do và đoạn nguồn |
| --- | --- | ---: | --- | --- |
| [C18](#chunk-c18) | Số tiền: đọc chênh lệch so với lịch sử quan sát | 2 | amount | C18 phân biệt thống kê, C41 yêu cầu chứng từ, C19 giữ giải thích mua hợp lệ như giả thuyết. Nguồn: “Đề xuất kiểm tra chứng từ và phạm vi lịch sử; nếu có điều kiện, đối chiếu nhóm danh mục tương ứng.” Nguồn: “Nếu lịch sử quá ít hoặc độ phân tán nhỏ, nêu độ nhạy của phép so sánh thay vì gọi số tiền chắc chắn bất thường đối với khách hàng.” |
| [C41](#chunk-c41) | Lập yêu cầu xác minh số tiền và chứng từ | 2 | amount | C18 phân biệt thống kê, C41 yêu cầu chứng từ, C19 giữ giải thích mua hợp lệ như giả thuyết. Nguồn: “Với nhóm số tiền, checklist cần nêu rõ đối chiếu transaction.amt với chứng từ nguồn và thống kê lịch sử nào đang có.” |
| [C28](#chunk-c28) | Đối soát tần suất và merchant mới | 2 | frequency, merchant_category | C28 có phần số đếm nguồn và dùng chung được với merchant.; C28/C44/C33 có nội dung xác minh first_use cụ thể, không cần gom mọi chunk merchant. Nguồn: “trans_today là số đếm trong ngày nguồn, không phải cửa sổ hai mươi bốn giờ trượt.” Nguồn: “merchant_first_use và category_first_use chỉ cho biết merchant hoặc danh mục chưa xuất hiện trong lịch sử hệ thống quan sát.” |
| [C20](#chunk-c20) | Thời điểm: ban đêm không đồng nghĩa khác thói quen | 2 | time | C20 ngăn diễn giải ban đêm thành lệch thói quen. Nguồn: “Đề xuất kiểm tra thời gian giao dịch gốc và quy ước nguồn, rồi mới xem có thể đối chiếu hành vi trước đây hay không.” |
| [C38](#chunk-c38) | Xác minh khách hàng trong checklist | 1 | bổ trợ/có điều kiện | Chỉ đề xuất xác minh qua kênh được phép và ghi nguồn; evidence chưa có phản hồi khách hàng. Nguồn: “Chưa có phản hồi thì brief phải giữ trạng thái chưa xác minh.” |
| [C36](#chunk-c36) | Phân biệt tín hiệu với bằng chứng | 1 | bổ trợ/có điều kiện | Chưa có chứng từ/xác minh khách hàng; tách tín hiệu cần review khỏi bằng chứng xác nhận. Nguồn: “Risk score, routing và các thuộc tính của giao dịch là cơ sở chọn hồ sơ để xem xét.” |

**Phương án thay thế/bổ sung đã xem:**

- [C19](#chunk-c19) — Số tiền: kiểm tra các giải thích thay thế: C18 phân biệt thống kê, C41 yêu cầu chứng từ, C19 giữ giải thích mua hợp lệ như giả thuyết.
- [C42](#chunk-c42) — Lập yêu cầu đối soát giao dịch liên tiếp: C28 có phần số đếm nguồn và dùng chung được với merchant.
- [C31](#chunk-c31) — Tần suất: khoảng cách thời gian và số đếm trong ngày: C28 có phần số đếm nguồn và dùng chung được với merchant.
- [C43](#chunk-c43) — Lập yêu cầu xác minh thời điểm và vị trí: C20 ngăn diễn giải ban đêm thành lệch thói quen.
- [C44](#chunk-c44) — Lập yêu cầu xác minh merchant và danh mục: C28/C44/C33 có nội dung xác minh first_use cụ thể, không cần gom mọi chunk merchant.
- [C33](#chunk-c33) — Merchant và danh mục mới trong lịch sử quan sát: C28/C44/C33 có nội dung xác minh first_use cụ thể, không cần gom mọi chunk merchant.

**Không ưu tiên cho ca này:**

- [C16](#chunk-c16) — Xác minh địa lý và khoảng cách: Distance z=-0,027, không có nhánh địa lý bất thường.
- [C30](#chunk-c30) — Cold start và lịch sử ít mẫu: Có 142 giao dịch trước.
- [C39](#chunk-c39) — Ghi nhận bằng chứng mâu thuẫn: Chưa có chứng từ/phản hồi mâu thuẫn trong evidence.

<a id="case-19"></a>
## 19. mltest-ba5d1037d6c52a42

Dữ liệu giao dịch nguồn: `{"amt": 354.86, "category": "misc_net", "trans_date_trans_time": "2020-10-20T22:51:09"}`.

354,86 misc_net lúc 22:51; global z=2,993, unusual_amount=1 nhưng very_unusual_amount=0, không làm tròn rồi đổi cờ. Năm giao dịch/ngày cách trước 167,68 phút, merchant mới; khoảng cách 107 km có z=1,265 nên chưa có nhu cầu địa lý bất thường.

**Nhu cầu bắt buộc và đoạn đáp ứng:**

- **amount**: Đối chiếu chứng từ, đơn vị và baseline khoản 354,86; giữ khả năng thanh toán gộp/mua hiếm như giả thuyết, không tự đổi cờ very_unusual. Nguồn chấp nhận: C41, C18, C19. C41 phục vụ chứng từ, C18 đọc thống kê chính xác, C19 hỗ trợ đối chứng giải thích thay thế.
  Evidence: `transaction.amt=354.86`, `features.amt_zscore=2.993068535892613`, `features.very_unusual_amount=0.0`, `features.amt_zscore_category=6.904188991982849`.
- **frequency**: Đối soát năm giao dịch trong ngày với nguồn; không suy ra nhiều lần mua liên tiếp từ khoảng cách gần ba giờ. Nguồn chấp nhận: C28, C42, C31. C28 giúp gộp nguồn kiểm tra tần suất với merchant mà vẫn có câu hỏi cụ thể.
  Evidence: `features.trans_today=5.0`, `features.time_since_last_min=167.68333333333334`.
- **time**: Kiểm tra timestamp 22 giờ và timezone, không mặc định đây là giờ ngủ. Nguồn chấp nhận: C20, C43. C20 có giới hạn ban đêm và yêu cầu nguồn thời gian.
  Evidence: `transaction.trans_date_trans_time="2020-10-20T22:51:09"`, `features.is_night=1.0`.
- **merchant_category**: Đối chiếu merchant mới trong 632 giao dịch trước; category misc_net đã từng xuất hiện. Nguồn chấp nhận: C28, C44, C33. C28 có đoạn first_use và đề xuất chứng từ, không coi category thay đổi là mới.
  Evidence: `features.merchant_first_use=1.0`, `features.category_first_use=0.0`, `features.trans_num_per_card=633.0`.

**Lựa chọn tham khảo và lý do từng chunk:**

| Chunk | Mục | Grade | Hỗ trợ | Lý do và đoạn nguồn |
| --- | --- | ---: | --- | --- |
| [C41](#chunk-c41) | Lập yêu cầu xác minh số tiền và chứng từ | 2 | amount | C41 phục vụ chứng từ, C18 đọc thống kê chính xác, C19 hỗ trợ đối chứng giải thích thay thế. Nguồn: “Với nhóm số tiền, checklist cần nêu rõ đối chiếu transaction.amt với chứng từ nguồn và thống kê lịch sử nào đang có.” |
| [C19](#chunk-c19) | Số tiền: kiểm tra các giải thích thay thế | 2 | amount | C41 phục vụ chứng từ, C18 đọc thống kê chính xác, C19 hỗ trợ đối chứng giải thích thay thế. Nguồn: “Số tiền cao hơn các giao dịch trước có thể xuất phát từ mua hàng không thường xuyên, thanh toán gộp hoặc khác biệt cách ghi nhận.” |
| [C28](#chunk-c28) | Đối soát tần suất và merchant mới | 2 | frequency, merchant_category | C28 giúp gộp nguồn kiểm tra tần suất với merchant mà vẫn có câu hỏi cụ thể.; C28 có đoạn first_use và đề xuất chứng từ, không coi category thay đổi là mới. Nguồn: “trans_today là số đếm trong ngày nguồn, không phải cửa sổ hai mươi bốn giờ trượt.” Nguồn: “merchant_first_use và category_first_use chỉ cho biết merchant hoặc danh mục chưa xuất hiện trong lịch sử hệ thống quan sát.” |
| [C20](#chunk-c20) | Thời điểm: ban đêm không đồng nghĩa khác thói quen | 2 | time | C20 có giới hạn ban đêm và yêu cầu nguồn thời gian. Nguồn: “Đề xuất kiểm tra thời gian giao dịch gốc và quy ước nguồn, rồi mới xem có thể đối chiếu hành vi trước đây hay không.” |
| [C38](#chunk-c38) | Xác minh khách hàng trong checklist | 1 | bổ trợ/có điều kiện | Chỉ đề xuất xác minh qua kênh được phép và ghi nguồn; evidence chưa có phản hồi khách hàng. Nguồn: “Chưa có phản hồi thì brief phải giữ trạng thái chưa xác minh.” |
| [C36](#chunk-c36) | Phân biệt tín hiệu với bằng chứng | 1 | bổ trợ/có điều kiện | Chưa có chứng từ/xác minh khách hàng; tách tín hiệu cần review khỏi bằng chứng xác nhận. Nguồn: “Risk score, routing và các thuộc tính của giao dịch là cơ sở chọn hồ sơ để xem xét.” |

**Phương án thay thế/bổ sung đã xem:**

- [C18](#chunk-c18) — Số tiền: đọc chênh lệch so với lịch sử quan sát: C41 phục vụ chứng từ, C18 đọc thống kê chính xác, C19 hỗ trợ đối chứng giải thích thay thế.
- [C42](#chunk-c42) — Lập yêu cầu đối soát giao dịch liên tiếp: C28 giúp gộp nguồn kiểm tra tần suất với merchant mà vẫn có câu hỏi cụ thể.
- [C31](#chunk-c31) — Tần suất: khoảng cách thời gian và số đếm trong ngày: C28 giúp gộp nguồn kiểm tra tần suất với merchant mà vẫn có câu hỏi cụ thể.
- [C43](#chunk-c43) — Lập yêu cầu xác minh thời điểm và vị trí: C20 có giới hạn ban đêm và yêu cầu nguồn thời gian.
- [C44](#chunk-c44) — Lập yêu cầu xác minh merchant và danh mục: C28 có đoạn first_use và đề xuất chứng từ, không coi category thay đổi là mới.
- [C33](#chunk-c33) — Merchant và danh mục mới trong lịch sử quan sát: C28 có đoạn first_use và đề xuất chứng từ, không coi category thay đổi là mới.

**Không ưu tiên cho ca này:**

- [C16](#chunk-c16) — Xác minh địa lý và khoảng cách: 107 km không tự chứng minh khác baseline khi z=1,265.
- [C30](#chunk-c30) — Cold start và lịch sử ít mẫu: Lịch sử có 632 giao dịch trước.
- [C50](#chunk-c50) — Chuyển cấp cho lead: Chưa có mâu thuẫn hoặc yêu cầu vượt quyền cụ thể.

<a id="case-20"></a>
## 20. mltest-0dcbff12f59039f1

Dữ liệu giao dịch nguồn: `{"amt": 10.53, "category": "travel", "trans_date_trans_time": "2020-10-31T17:36:06"}`.

10,53 travel lúc 17:36 là giao dịch đầu trong trạng thái quan sát: has_history=0, trans_num_per_card=1. Mean/max bằng 0, std=1, khoảng cách trước=0 và thời gian=1440 là mặc định, không phải lịch sử thật. First_use bật không chứng minh merchant/category mới với khách hàng.

**Nhu cầu bắt buộc và đoạn đáp ứng:**

- **general_review**: Ưu tiên xác định cold start và xin lịch sử phù hợp nếu được phép; không so amt với max=0 hoặc coi first_use là thay đổi hành vi. Nguồn chấp nhận: C30, C08. C30 nói rõ count gồm hiện tại và giá trị mặc định; C08 phân biệt zero do cold start với quan sát không bất thường.
  Evidence: `features.has_history=0.0`, `features.trans_num_per_card=1.0`, `features.amt_mean_card=0.0`, `features.amt_max_card=0.0`, `features.merchant_first_use=1.0`, `features.category_first_use=1.0`.
- **general_review**: Đối chiếu số tiền, category travel và thời gian nguồn với chứng từ, không suy hành trình từ tên danh mục hoặc distance=113 khi chưa có baseline. Nguồn chấp nhận: C04, C37. C04/C37 hướng dẫn kiểm tra đầu vào và nguồn thay vì so sánh lịch sử chưa có.
  Evidence: `transaction.amt=10.53`, `transaction.category="travel"`, `transaction.trans_date_trans_time="2020-10-31T17:36:06"`, `features.distance_km=113.0`.

**Lựa chọn tham khảo và lý do từng chunk:**

| Chunk | Mục | Grade | Hỗ trợ | Lý do và đoạn nguồn |
| --- | --- | ---: | --- | --- |
| [C30](#chunk-c30) | Cold start và lịch sử ít mẫu | 2 | general_review | C30 nói rõ count gồm hiện tại và giá trị mặc định; C08 phân biệt zero do cold start với quan sát không bất thường. Nguồn: “trans_num_per_card trong phiên bản hiện tại tính cả giao dịch đang xét; cần phân biệt với số mẫu trước đó khi đọc thống kê.” |
| [C08](#chunk-c08) | Phân biệt giá trị thiếu với giá trị không | 2 | general_review | C30 nói rõ count gồm hiện tại và giá trị mặc định; C08 phân biệt zero do cold start với quan sát không bất thường. Nguồn: “z-score bằng không ở cold start có thể phản ánh chưa đủ dữ liệu để tính, không chứng minh giao dịch giống hành vi trước đây.” |
| [C04](#chunk-c04) | Đối chiếu dữ liệu gốc | 2 | general_review | C04/C37 hướng dẫn kiểm tra đầu vào và nguồn thay vì so sánh lịch sử chưa có. Nguồn: “Thời gian giao dịch Sparkov được giữ theo đồng hồ nguồn và không có timezone.” |
| [C37](#chunk-c37) | Đối chiếu thông tin giao dịch | 2 | general_review | C04/C37 hướng dẫn kiểm tra đầu vào và nguồn thay vì so sánh lịch sử chưa có. Nguồn: “đối chiếu số tiền, thời gian và mã tham chiếu ở nguồn đó với transaction đang xem.” |
| [C38](#chunk-c38) | Xác minh khách hàng trong checklist | 1 | bổ trợ/có điều kiện | Chỉ đề xuất xác minh qua kênh được phép và ghi nguồn; evidence chưa có phản hồi khách hàng. Nguồn: “Chưa có phản hồi thì brief phải giữ trạng thái chưa xác minh.” |
| [C36](#chunk-c36) | Phân biệt tín hiệu với bằng chứng | 1 | bổ trợ/có điều kiện | Chưa có chứng từ/xác minh khách hàng; tách tín hiệu cần review khỏi bằng chứng xác nhận. Nguồn: “Risk score, routing và các thuộc tính của giao dịch là cơ sở chọn hồ sơ để xem xét.” |

**Không ưu tiên cho ca này:**

- [C44](#chunk-c44) — Lập yêu cầu xác minh merchant và danh mục: Không mở nhóm merchant mới chỉ từ first_use của giao dịch cold start.
- [C41](#chunk-c41) — Lập yêu cầu xác minh số tiền và chứng từ: Không có baseline cho bất thường số tiền; amt lớn hơn max mặc định 0 không phải vượt lịch sử.
- [C42](#chunk-c42) — Lập yêu cầu đối soát giao dịch liên tiếp: trans_today=1 và time_since_last_min=1440 mặc định không chứng minh tần suất cao.
- [C16](#chunk-c16) — Xác minh địa lý và khoảng cách: Không có baseline vị trí; distance=113 không chứng minh thay đổi địa lý.
- [C20](#chunk-c20) — Thời điểm: ban đêm không đồng nghĩa khác thói quen: Giờ 17 không có nhu cầu xác minh ban đêm.

<a id="case-21"></a>
## 21. mltest-18d3b58e9f01a9e7

Dữ liệu giao dịch nguồn: `{"amt": 4082.08, "category": "shopping_net", "trans_date_trans_time": "2020-10-31T22:44:03"}`.

4082,08 shopping_net lúc 22:44; amt_zscore=57,700 và vượt max lịch sử 1064,62. Năm giao dịch/ngày cách trước 189,75 phút; địa lý z=2,064 tại 137 km, merchant mới trên 480 giao dịch trước. Số tiền nổi bật nhưng vẫn phải giữ giải thích thay thế, không xác nhận thủ đoạn gian lận.

**Nhu cầu bắt buộc và đoạn đáp ứng:**

- **amount**: Ưu tiên chứng từ, đơn vị và đối chiếu khoản vượt max; giữ giả thuyết mua hiếm/thanh toán gộp ở mức cần xác minh. Nguồn chấp nhận: C41, C18, C19. C41 cho hành động cụ thể, C19 giúp không chỉ tìm bằng chứng ủng hộ fraud; C18 là cách đọc baseline thay thế.
  Evidence: `transaction.amt=4082.08`, `features.amt_zscore=57.6999494813818`, `features.amt_max_card=1064.62`.
- **frequency**: Đối soát năm giao dịch theo ngày nguồn; khoảng cách hơn ba giờ không phải rapid succession. Nguồn chấp nhận: C28, C42, C31. Phần số đếm của C28 hỗ trợ dùng chung trong budget nhiều chủ đề.
  Evidence: `features.trans_today=5.0`, `features.time_since_last_min=189.75`.
- **geography**: Đối chiếu nguồn tọa độ/baseline 137 km, không diễn giải vận tốc xấp xỉ 34 thành hành trình chủ thẻ. Nguồn chấp nhận: C43, C21, C16. C43 kiểm tra cả timestamp và tọa độ, C21 giải thích giới hạn nếu cần đào sâu.
  Evidence: `features.distance_km=137.0`, `features.distance_zscore=2.063989066686923`, `features.km_per_hour=34.0`, `features.is_impossible_travel=0.0`.
- **time**: Kiểm tra đồng hồ nguồn 22 giờ và timezone, không biến night flag thành bằng chứng khách hàng ngủ. Nguồn chấp nhận: C43, C20. C43 bao phủ thời gian và vị trí mà không cần hai chunk trùng mục đích.
  Evidence: `transaction.trans_date_trans_time="2020-10-31T22:44:03"`, `features.is_night=1.0`.
- **merchant_category**: Đối chiếu merchant mới trong phạm vi 480 giao dịch trước; category đã có, nhãn net chưa xác nhận phương thức thực hiện. Nguồn chấp nhận: C28, C44, C33. Đoạn merchant của C28 có cả giới hạn lịch sử và yêu cầu chứng từ.
  Evidence: `features.merchant_first_use=1.0`, `features.category_first_use=0.0`, `transaction.category="shopping_net"`.

**Lựa chọn tham khảo và lý do từng chunk:**

| Chunk | Mục | Grade | Hỗ trợ | Lý do và đoạn nguồn |
| --- | --- | ---: | --- | --- |
| [C41](#chunk-c41) | Lập yêu cầu xác minh số tiền và chứng từ | 2 | amount | C41 cho hành động cụ thể, C19 giúp không chỉ tìm bằng chứng ủng hộ fraud; C18 là cách đọc baseline thay thế. Nguồn: “Với nhóm số tiền, checklist cần nêu rõ đối chiếu transaction.amt với chứng từ nguồn và thống kê lịch sử nào đang có.” |
| [C28](#chunk-c28) | Đối soát tần suất và merchant mới | 2 | frequency, merchant_category | Phần số đếm của C28 hỗ trợ dùng chung trong budget nhiều chủ đề.; Đoạn merchant của C28 có cả giới hạn lịch sử và yêu cầu chứng từ. Nguồn: “trans_today là số đếm trong ngày nguồn, không phải cửa sổ hai mươi bốn giờ trượt.” Nguồn: “merchant_first_use và category_first_use chỉ cho biết merchant hoặc danh mục chưa xuất hiện trong lịch sử hệ thống quan sát.” |
| [C43](#chunk-c43) | Lập yêu cầu xác minh thời điểm và vị trí | 2 | geography, time | C43 kiểm tra cả timestamp và tọa độ, C21 giải thích giới hạn nếu cần đào sâu.; C43 bao phủ thời gian và vị trí mà không cần hai chunk trùng mục đích. Nguồn: “Với nhóm thời điểm hoặc địa lý, yêu cầu đối chiếu timestamp nguồn, quy ước múi giờ và ý nghĩa tọa độ được cung cấp.” |
| [C19](#chunk-c19) | Số tiền: kiểm tra các giải thích thay thế | 2 | amount | C41 cho hành động cụ thể, C19 giúp không chỉ tìm bằng chứng ủng hộ fraud; C18 là cách đọc baseline thay thế. Nguồn: “Số tiền cao hơn các giao dịch trước có thể xuất phát từ mua hàng không thường xuyên, thanh toán gộp hoặc khác biệt cách ghi nhận.” |
| [C38](#chunk-c38) | Xác minh khách hàng trong checklist | 1 | bổ trợ/có điều kiện | Chỉ đề xuất xác minh qua kênh được phép và ghi nguồn; evidence chưa có phản hồi khách hàng. Nguồn: “Chưa có phản hồi thì brief phải giữ trạng thái chưa xác minh.” |
| [C36](#chunk-c36) | Phân biệt tín hiệu với bằng chứng | 1 | bổ trợ/có điều kiện | Chưa có chứng từ/xác minh khách hàng; tách tín hiệu cần review khỏi bằng chứng xác nhận. Nguồn: “Risk score, routing và các thuộc tính của giao dịch là cơ sở chọn hồ sơ để xem xét.” |

**Phương án thay thế/bổ sung đã xem:**

- [C18](#chunk-c18) — Số tiền: đọc chênh lệch so với lịch sử quan sát: C41 cho hành động cụ thể, C19 giúp không chỉ tìm bằng chứng ủng hộ fraud; C18 là cách đọc baseline thay thế.
- [C42](#chunk-c42) — Lập yêu cầu đối soát giao dịch liên tiếp: Phần số đếm của C28 hỗ trợ dùng chung trong budget nhiều chủ đề.
- [C31](#chunk-c31) — Tần suất: khoảng cách thời gian và số đếm trong ngày: Phần số đếm của C28 hỗ trợ dùng chung trong budget nhiều chủ đề.
- [C21](#chunk-c21) — Địa lý: giới hạn của tọa độ và phép tính tốc độ: C43 kiểm tra cả timestamp và tọa độ, C21 giải thích giới hạn nếu cần đào sâu.
- [C16](#chunk-c16) — Xác minh địa lý và khoảng cách: C43 kiểm tra cả timestamp và tọa độ, C21 giải thích giới hạn nếu cần đào sâu.
- [C20](#chunk-c20) — Thời điểm: ban đêm không đồng nghĩa khác thói quen: C43 bao phủ thời gian và vị trí mà không cần hai chunk trùng mục đích.
- [C44](#chunk-c44) — Lập yêu cầu xác minh merchant và danh mục: Đoạn merchant của C28 có cả giới hạn lịch sử và yêu cầu chứng từ.
- [C33](#chunk-c33) — Merchant và danh mục mới trong lịch sử quan sát: Đoạn merchant của C28 có cả giới hạn lịch sử và yêu cầu chứng từ.

**Không ưu tiên cho ca này:**

- [C30](#chunk-c30) — Cold start và lịch sử ít mẫu: Có 480 giao dịch trước.
- [C39](#chunk-c39) — Ghi nhận bằng chứng mâu thuẫn: Chưa có hai nguồn mâu thuẫn chỉ vì z lớn.
- [C50](#chunk-c50) — Chuyển cấp cho lead: High và nhiều tín hiệu chưa tự động đòi chuyển lead; chỉ đề xuất có điều kiện nếu phát sinh nhu cầu vượt quyền.

<a id="case-22"></a>
## 22. mltest-46ba4ac78a5a7cb9

Dữ liệu giao dịch nguồn: `{"amt": 833.6, "category": "misc_net", "trans_date_trans_time": "2020-11-05T23:42:51"}`.

833,60 misc_net lúc 23:42; amount z=5,885 nhưng chưa vượt max 1090,29. Năm giao dịch/ngày cách trước 100,83 phút; distance z=2,149 tại 132 km; merchant mới trên 418 giao dịch trước. Category z=54,752 không được suy ra cỡ mẫu category từ số mẫu toàn thẻ.

**Nhu cầu bắt buộc và đoạn đáp ứng:**

- **amount**: Đối chiếu khoản cao so mean/std cùng chứng từ; không nói vượt max; rà độ nhạy category z=54,752 khi thiếu thống kê category. Nguồn chấp nhận: C41, C18, C19. C18 đặc biệt hữu ích về độ phân tán nhỏ/phạm vi thống kê, C41 cho hành động nguồn và đơn vị.
  Evidence: `transaction.amt=833.6`, `features.amt_zscore=5.8852949735359905`, `features.amt_max_card=1090.29`, `features.amt_zscore_category=54.75200616391556`.
- **frequency**: Đối soát năm giao dịch/ngày và mã tham chiếu; chưa có dữ kiện để gọi là chuỗi retry hay nhiều lần mua thật. Nguồn chấp nhận: C28, C42, C31. C28 có phần tần suất nguồn và đồng thời hỗ trợ merchant.
  Evidence: `features.trans_today=5.0`, `features.time_since_last_min=100.83333333333333`.
- **geography**: Kiểm tra khoảng cách 132 với baseline và ý nghĩa tọa độ; không suy chủ thẻ di chuyển với speed xấp xỉ 67,5. Nguồn chấp nhận: C43, C21, C16. C43/C21 trực tiếp kiểm tra nguồn vị trí/thời gian, không kết luận hành trình.
  Evidence: `features.distance_km=132.0`, `features.distance_zscore=2.1486992401250657`, `features.km_per_hour=67.5`, `features.is_impossible_travel=0.0`.
- **time**: Đối chiếu timestamp 23 giờ với timezone; night_rate 42,8% không xác nhận thời điểm hiếm gặp. Nguồn chấp nhận: C43, C20. C43 dùng chung để kiểm tra thời gian và địa lý.
  Evidence: `transaction.trans_date_trans_time="2020-11-05T23:42:51"`, `features.user_night_rate=0.42822966507177035`, `features.is_night=1.0`.
- **merchant_category**: Xác minh merchant mới trong lịch sử quan sát, category vẫn đã từng xuất hiện. Nguồn chấp nhận: C28, C44, C33. C28 có đủ hướng dẫn first_use; C44/C33 là phương án thay thế đúng nội dung.
  Evidence: `features.merchant_first_use=1.0`, `features.category_first_use=0.0`, `features.trans_num_per_card=419.0`.

**Lựa chọn tham khảo và lý do từng chunk:**

| Chunk | Mục | Grade | Hỗ trợ | Lý do và đoạn nguồn |
| --- | --- | ---: | --- | --- |
| [C41](#chunk-c41) | Lập yêu cầu xác minh số tiền và chứng từ | 2 | amount | C18 đặc biệt hữu ích về độ phân tán nhỏ/phạm vi thống kê, C41 cho hành động nguồn và đơn vị. Nguồn: “Với nhóm số tiền, checklist cần nêu rõ đối chiếu transaction.amt với chứng từ nguồn và thống kê lịch sử nào đang có.” |
| [C28](#chunk-c28) | Đối soát tần suất và merchant mới | 2 | frequency, merchant_category | C28 có phần tần suất nguồn và đồng thời hỗ trợ merchant.; C28 có đủ hướng dẫn first_use; C44/C33 là phương án thay thế đúng nội dung. Nguồn: “trans_today là số đếm trong ngày nguồn, không phải cửa sổ hai mươi bốn giờ trượt.” Nguồn: “merchant_first_use và category_first_use chỉ cho biết merchant hoặc danh mục chưa xuất hiện trong lịch sử hệ thống quan sát.” |
| [C43](#chunk-c43) | Lập yêu cầu xác minh thời điểm và vị trí | 2 | geography, time | C43/C21 trực tiếp kiểm tra nguồn vị trí/thời gian, không kết luận hành trình.; C43 dùng chung để kiểm tra thời gian và địa lý. Nguồn: “Với nhóm thời điểm hoặc địa lý, yêu cầu đối chiếu timestamp nguồn, quy ước múi giờ và ý nghĩa tọa độ được cung cấp.” |
| [C18](#chunk-c18) | Số tiền: đọc chênh lệch so với lịch sử quan sát | 2 | amount | C18 đặc biệt hữu ích về độ phân tán nhỏ/phạm vi thống kê, C41 cho hành động nguồn và đơn vị. Nguồn: “Đề xuất kiểm tra chứng từ và phạm vi lịch sử; nếu có điều kiện, đối chiếu nhóm danh mục tương ứng.” Nguồn: “Nếu lịch sử quá ít hoặc độ phân tán nhỏ, nêu độ nhạy của phép so sánh thay vì gọi số tiền chắc chắn bất thường đối với khách hàng.” |
| [C38](#chunk-c38) | Xác minh khách hàng trong checklist | 1 | bổ trợ/có điều kiện | Chỉ đề xuất xác minh qua kênh được phép và ghi nguồn; evidence chưa có phản hồi khách hàng. Nguồn: “Chưa có phản hồi thì brief phải giữ trạng thái chưa xác minh.” |
| [C36](#chunk-c36) | Phân biệt tín hiệu với bằng chứng | 1 | bổ trợ/có điều kiện | Chưa có chứng từ/xác minh khách hàng; tách tín hiệu cần review khỏi bằng chứng xác nhận. Nguồn: “Risk score, routing và các thuộc tính của giao dịch là cơ sở chọn hồ sơ để xem xét.” |

**Phương án thay thế/bổ sung đã xem:**

- [C19](#chunk-c19) — Số tiền: kiểm tra các giải thích thay thế: C18 đặc biệt hữu ích về độ phân tán nhỏ/phạm vi thống kê, C41 cho hành động nguồn và đơn vị.
- [C42](#chunk-c42) — Lập yêu cầu đối soát giao dịch liên tiếp: C28 có phần tần suất nguồn và đồng thời hỗ trợ merchant.
- [C31](#chunk-c31) — Tần suất: khoảng cách thời gian và số đếm trong ngày: C28 có phần tần suất nguồn và đồng thời hỗ trợ merchant.
- [C21](#chunk-c21) — Địa lý: giới hạn của tọa độ và phép tính tốc độ: C43/C21 trực tiếp kiểm tra nguồn vị trí/thời gian, không kết luận hành trình.
- [C16](#chunk-c16) — Xác minh địa lý và khoảng cách: C43/C21 trực tiếp kiểm tra nguồn vị trí/thời gian, không kết luận hành trình.
- [C20](#chunk-c20) — Thời điểm: ban đêm không đồng nghĩa khác thói quen: C43 dùng chung để kiểm tra thời gian và địa lý.
- [C44](#chunk-c44) — Lập yêu cầu xác minh merchant và danh mục: C28 có đủ hướng dẫn first_use; C44/C33 là phương án thay thế đúng nội dung.
- [C33](#chunk-c33) — Merchant và danh mục mới trong lịch sử quan sát: C28 có đủ hướng dẫn first_use; C44/C33 là phương án thay thế đúng nội dung.

**Không ưu tiên cho ca này:**

- [C30](#chunk-c30) — Cold start và lịch sử ít mẫu: Có 418 giao dịch trước.
- [C39](#chunk-c39) — Ghi nhận bằng chứng mâu thuẫn: Chưa có phản hồi/chứng từ mâu thuẫn trong evidence.
- [C47](#chunk-c47) — Sắp xếp hàng đợi và nhận việc: Nhận việc/xếp hàng không giải quyết các câu hỏi xác minh cụ thể.

<a id="case-23"></a>
## 23. mltest-43ed81bb5ddd264f

Dữ liệu giao dịch nguồn: `{"amt": 47.57, "category": "personal_care", "trans_date_trans_time": "2020-11-07T19:17:36"}`.

47,57 personal_care lúc 19:17; global z=-0,147, category z=0,160; ba giao dịch/ngày cách trước 76,5 phút, địa lý z=0,007, merchant/category không mới và không đổi category. Không có nhóm bất thường cụ thể; Low chưa xác nhận giao dịch hợp lệ.

**Nhu cầu bắt buộc và đoạn đáp ứng:**

- **general_review**: Đối chiếu dữ liệu/chứng từ nếu hồ sơ được review, nêu giới hạn chỉ có thống kê và chưa có xác minh; không tự đóng legitimate do Low. Nguồn chấp nhận: C37, C04. C37/C04 hỗ trợ kiểm tra đầu vào thay vì tạo một giả thuyết bất thường không được evidence gợi ý.
  Evidence: `transaction.amt=47.57`, `transaction.category="personal_care"`, `risk="low"`, `features.trans_num_per_card=557.0`, `limitations=["Feature lịch sử được replay causal từ đầu tập test; chưa có chứng từ gốc hoặc xác minh khách hàng."]`.

**Lựa chọn tham khảo và lý do từng chunk:**

| Chunk | Mục | Grade | Hỗ trợ | Lý do và đoạn nguồn |
| --- | --- | ---: | --- | --- |
| [C37](#chunk-c37) | Đối chiếu thông tin giao dịch | 2 | general_review | C37/C04 hỗ trợ kiểm tra đầu vào thay vì tạo một giả thuyết bất thường không được evidence gợi ý. Nguồn: “đối chiếu số tiền, thời gian và mã tham chiếu ở nguồn đó với transaction đang xem.” |
| [C12](#chunk-c12) | Vai trò của score và mức ưu tiên | 1 | bổ trợ/có điều kiện | Đọc risk/score theo phiên bản routing; không coi score là xác nhận gian lận hoặc xác suất đã hiệu chỉnh. Nguồn: “Không diễn giải score như xác suất đã hiệu chỉnh khi chưa có đánh giá calibration.” |
| [C24](#chunk-c24) | Xác định có dữ liệu lịch sử hay chưa | 1 | bổ trợ/có điều kiện | Snapshot có thống kê nhưng không có danh sách giao dịch nguồn; không nói thiếu toàn bộ lịch sử hoặc tự ghép giao dịch. Nguồn: “Phân biệt có thống kê tổng hợp với có danh sách giao dịch gốc và ghi đúng phần còn thiếu thay vì luôn nói không có lịch sử.” |
| [C38](#chunk-c38) | Xác minh khách hàng trong checklist | 1 | bổ trợ/có điều kiện | Chỉ đề xuất xác minh qua kênh được phép và ghi nguồn; evidence chưa có phản hồi khách hàng. Nguồn: “Chưa có phản hồi thì brief phải giữ trạng thái chưa xác minh.” |
| [C36](#chunk-c36) | Phân biệt tín hiệu với bằng chứng | 1 | bổ trợ/có điều kiện | Chưa có chứng từ/xác minh khách hàng; tách tín hiệu cần review khỏi bằng chứng xác nhận. Nguồn: “Risk score, routing và các thuộc tính của giao dịch là cơ sở chọn hồ sơ để xem xét.” |

**Phương án thay thế/bổ sung đã xem:**

- [C04](#chunk-c04) — Đối chiếu dữ liệu gốc: C37/C04 hỗ trợ kiểm tra đầu vào thay vì tạo một giả thuyết bất thường không được evidence gợi ý.

**Không ưu tiên cho ca này:**

- [C41](#chunk-c41) — Lập yêu cầu xác minh số tiền và chứng từ: Amount z gần không, không có khoản tăng cần ưu tiên.
- [C42](#chunk-c42) — Lập yêu cầu đối soát giao dịch liên tiếp: Ba giao dịch/ngày và không rapid.
- [C20](#chunk-c20) — Thời điểm: ban đêm không đồng nghĩa khác thói quen: Giờ 19 không nằm trong khung is_night.
- [C44](#chunk-c44) — Lập yêu cầu xác minh merchant và danh mục: Hai cờ first_use đều 0.
- [C51](#chunk-c51) — Kết thúc xử lý và giữ lịch sử: Chưa có kết quả điều tra để hướng dẫn đóng case legitimate.

<a id="case-24"></a>
## 24. mltest-272d6fb40f4a7a03

Dữ liệu giao dịch nguồn: `{"amt": 46.0, "category": "health_fitness", "trans_date_trans_time": "2020-11-19T17:32:41"}`.

46,00 health_fitness lúc 17:32; hai giao dịch/ngày cách trước 950,05 phút, amount z=-0,208, khoảng cách z=-1,706. Có 564 giao dịch trước; đổi category so với lần trước nhưng category và merchant đều không mới.

**Nhu cầu bắt buộc và đoạn đáp ứng:**

- **general_review**: Đối chiếu chứng từ và nhãn category, phân biệt đổi category với category_first_use; giữ giới hạn thống kê không phải danh sách lịch sử gốc. Nguồn chấp nhận: C37, C04, C14. C37 có hành động kiểm tra nguồn, C14/C04 giữ nghĩa đúng của category và dữ liệu đầu vào.
  Evidence: `transaction.amt=46.0`, `transaction.category="health_fitness"`, `features.category_switch=1.0`, `features.category_first_use=0.0`, `features.merchant_first_use=0.0`, `features.trans_num_per_card=565.0`.

**Lựa chọn tham khảo và lý do từng chunk:**

| Chunk | Mục | Grade | Hỗ trợ | Lý do và đoạn nguồn |
| --- | --- | ---: | --- | --- |
| [C37](#chunk-c37) | Đối chiếu thông tin giao dịch | 2 | general_review | C37 có hành động kiểm tra nguồn, C14/C04 giữ nghĩa đúng của category và dữ liệu đầu vào. Nguồn: “đối chiếu số tiền, thời gian và mã tham chiếu ở nguồn đó với transaction đang xem.” |
| [C14](#chunk-c14) | Kiểm tra danh mục giao dịch | 2 | general_review | C37 có hành động kiểm tra nguồn, C14/C04 giữ nghĩa đúng của category và dữ liệu đầu vào. Nguồn: “Các nhãn shopping_net, grocery_pos hoặc gas_transport không đủ để biết merchant cụ thể, phương thức xác thực, thiết bị hay danh tính người mua.” |
| [C24](#chunk-c24) | Xác định có dữ liệu lịch sử hay chưa | 1 | bổ trợ/có điều kiện | Snapshot có thống kê nhưng không có danh sách giao dịch nguồn; không nói thiếu toàn bộ lịch sử hoặc tự ghép giao dịch. Nguồn: “Phân biệt có thống kê tổng hợp với có danh sách giao dịch gốc và ghi đúng phần còn thiếu thay vì luôn nói không có lịch sử.” |
| [C36](#chunk-c36) | Phân biệt tín hiệu với bằng chứng | 1 | bổ trợ/có điều kiện | Chưa có chứng từ/xác minh khách hàng; tách tín hiệu cần review khỏi bằng chứng xác nhận. Nguồn: “Risk score, routing và các thuộc tính của giao dịch là cơ sở chọn hồ sơ để xem xét.” |
| [C38](#chunk-c38) | Xác minh khách hàng trong checklist | 1 | bổ trợ/có điều kiện | Chỉ đề xuất xác minh qua kênh được phép và ghi nguồn; evidence chưa có phản hồi khách hàng. Nguồn: “Chưa có phản hồi thì brief phải giữ trạng thái chưa xác minh.” |

**Phương án thay thế/bổ sung đã xem:**

- [C04](#chunk-c04) — Đối chiếu dữ liệu gốc: C37 có hành động kiểm tra nguồn, C14/C04 giữ nghĩa đúng của category và dữ liệu đầu vào.

**Không ưu tiên cho ca này:**

- [C44](#chunk-c44) — Lập yêu cầu xác minh merchant và danh mục: category_switch=1 không tự là merchant/category mới.
- [C42](#chunk-c42) — Lập yêu cầu đối soát giao dịch liên tiếp: Hai giao dịch/ngày và khoảng cách hơn mười lăm giờ không gợi ý tần suất cao.
- [C41](#chunk-c41) — Lập yêu cầu xác minh số tiền và chứng từ: Amt thấp hơn mean 108,38 và z âm.
- [C16](#chunk-c16) — Xác minh địa lý và khoảng cách: Khoảng cách thấp hơn baseline, không có cờ địa lý.
- [C30](#chunk-c30) — Cold start và lịch sử ít mẫu: Có 564 giao dịch trước, không phải cold start.

<a id="case-25"></a>
## 25. mltest-308760cd860f616d

Dữ liệu giao dịch nguồn: `{"amt": 294.9, "category": "grocery_pos", "trans_date_trans_time": "2020-11-28T22:03:25"}`.

294,90 grocery_pos lúc 22:03; merchant mới dù category_switch=0 và category đã có, trên 156 giao dịch trước. Hai giao dịch/ngày cách trước 1092,8 phút, địa lý bình thường. Global amount z=0,851 nhưng category z=2,877 cần xem cỡ mẫu trước khi diễn giải.

**Nhu cầu bắt buộc và đoạn đáp ứng:**

- **time**: Đối chiếu timestamp 22 giờ và timezone; night_rate 46,8% không xác nhận khác thói quen. Nguồn chấp nhận: C20, C43. C20 là giới hạn thời điểm và C43 là hành động xác minh nguồn.
  Evidence: `transaction.trans_date_trans_time="2020-11-28T22:03:25"`, `features.user_night_rate=0.46794871794871795`, `features.is_night=1.0`.
- **merchant_category**: Xác minh merchant mới ngay cả khi category không đổi; giữ giới hạn hậu tố pos không xác nhận thiết bị/kênh. Nguồn chấp nhận: C44, C33, C14. C44/C33 trả lời trực tiếp first_use; C14 là hỗ trợ khi diễn giải category.
  Evidence: `features.merchant_first_use=1.0`, `features.category_first_use=0.0`, `features.category_switch=0.0`, `transaction.category="grocery_pos"`.

**Có điều kiện — amount:** Có thể kiểm tra chênh lệch riêng category và chứng từ; thiếu mean/std/count category nên không tự coi là unusual_amount hoặc áp ngưỡng global cho category.

**Lựa chọn tham khảo và lý do từng chunk:**

| Chunk | Mục | Grade | Hỗ trợ | Lý do và đoạn nguồn |
| --- | --- | ---: | --- | --- |
| [C20](#chunk-c20) | Thời điểm: ban đêm không đồng nghĩa khác thói quen | 2 | time | C20 là giới hạn thời điểm và C43 là hành động xác minh nguồn. Nguồn: “Đề xuất kiểm tra thời gian giao dịch gốc và quy ước nguồn, rồi mới xem có thể đối chiếu hành vi trước đây hay không.” |
| [C44](#chunk-c44) | Lập yêu cầu xác minh merchant và danh mục | 2 | merchant_category | C44/C33 trả lời trực tiếp first_use; C14 là hỗ trợ khi diễn giải category. Nguồn: “Với nhóm merchant hoặc danh mục, đối chiếu thông tin merchant và chứng từ qua nguồn được phép, kiểm tra có khác cách mã hóa hay cách phân loại không.” |
| [C18](#chunk-c18) | Số tiền: đọc chênh lệch so với lịch sử quan sát | 1 | bổ trợ/có điều kiện | Kiểm tra độ nhạy và phạm vi baseline category cho z=2,877, chưa xác nhận bất thường. Nguồn: “Đề xuất kiểm tra chứng từ và phạm vi lịch sử; nếu có điều kiện, đối chiếu nhóm danh mục tương ứng.” Nguồn: “Nếu lịch sử quá ít hoặc độ phân tán nhỏ, nêu độ nhạy của phép so sánh thay vì gọi số tiền chắc chắn bất thường đối với khách hàng.” |
| [C43](#chunk-c43) | Lập yêu cầu xác minh thời điểm và vị trí | 2 | time | C20 là giới hạn thời điểm và C43 là hành động xác minh nguồn. Nguồn: “Với nhóm thời điểm hoặc địa lý, yêu cầu đối chiếu timestamp nguồn, quy ước múi giờ và ý nghĩa tọa độ được cung cấp.” |
| [C38](#chunk-c38) | Xác minh khách hàng trong checklist | 1 | bổ trợ/có điều kiện | Chỉ đề xuất xác minh qua kênh được phép và ghi nguồn; evidence chưa có phản hồi khách hàng. Nguồn: “Chưa có phản hồi thì brief phải giữ trạng thái chưa xác minh.” |
| [C36](#chunk-c36) | Phân biệt tín hiệu với bằng chứng | 1 | bổ trợ/có điều kiện | Chưa có chứng từ/xác minh khách hàng; tách tín hiệu cần review khỏi bằng chứng xác nhận. Nguồn: “Risk score, routing và các thuộc tính của giao dịch là cơ sở chọn hồ sơ để xem xét.” |

**Phương án thay thế/bổ sung đã xem:**

- [C33](#chunk-c33) — Merchant và danh mục mới trong lịch sử quan sát: C44/C33 trả lời trực tiếp first_use; C14 là hỗ trợ khi diễn giải category.
- [C14](#chunk-c14) — Kiểm tra danh mục giao dịch: C44/C33 trả lời trực tiếp first_use; C14 là hỗ trợ khi diễn giải category.
- [C41](#chunk-c41) — Lập yêu cầu xác minh số tiền và chứng từ: Nếu bổ sung baseline category, đối chiếu số tiền/đơn vị với chứng từ nguồn.

**Không ưu tiên cho ca này:**

- [C42](#chunk-c42) — Lập yêu cầu đối soát giao dịch liên tiếp: Hai giao dịch/ngày và khoảng cách hơn mười tám giờ không phải hoạt động cao.
- [C16](#chunk-c16) — Xác minh địa lý và khoảng cách: distance_zscore=-1,100, không có cờ địa lý.
- [C30](#chunk-c30) — Cold start và lịch sử ít mẫu: Không thiếu lịch sử toàn thẻ; phần thiếu là baseline chi tiết category, không phải cold start.

<a id="case-26"></a>
## 26. mltest-becb8d2577e32887

Dữ liệu giao dịch nguồn: `{"amt": 133.43, "category": "food_dining", "trans_date_trans_time": "2020-12-06T23:17:55"}`.

133,43 food_dining lúc 23:17; một giao dịch/ngày, cách trước 1594,6 phút, global z=0,368 và category z=1,522. Merchant/category đã có; có 187 giao dịch trước và night_rate 34,2%. Không chọn nhóm amount chỉ vì cờ số tiền tuyệt đối trên 100.

**Nhu cầu bắt buộc và đoạn đáp ứng:**

- **time**: Kiểm tra timestamp ban đêm và quy ước timezone; không kết luận trái thói quen hay tự suy giờ đóng cửa quán ăn. Nguồn chấp nhận: C20, C43, C15. Các đoạn này trực tiếp phục vụ câu hỏi thời điểm, không biến food_dining thành bằng chứng về giờ hoạt động merchant.
  Evidence: `transaction.trans_date_trans_time="2020-12-06T23:17:55"`, `features.is_night=1.0`, `features.user_night_rate=0.3422459893048128`, `transaction.category="food_dining"`.

**Lựa chọn tham khảo và lý do từng chunk:**

| Chunk | Mục | Grade | Hỗ trợ | Lý do và đoạn nguồn |
| --- | --- | ---: | --- | --- |
| [C20](#chunk-c20) | Thời điểm: ban đêm không đồng nghĩa khác thói quen | 2 | time | Các đoạn này trực tiếp phục vụ câu hỏi thời điểm, không biến food_dining thành bằng chứng về giờ hoạt động merchant. Nguồn: “Đề xuất kiểm tra thời gian giao dịch gốc và quy ước nguồn, rồi mới xem có thể đối chiếu hành vi trước đây hay không.” |
| [C43](#chunk-c43) | Lập yêu cầu xác minh thời điểm và vị trí | 2 | time | Các đoạn này trực tiếp phục vụ câu hỏi thời điểm, không biến food_dining thành bằng chứng về giờ hoạt động merchant. Nguồn: “Với nhóm thời điểm hoặc địa lý, yêu cầu đối chiếu timestamp nguồn, quy ước múi giờ và ý nghĩa tọa độ được cung cấp.” |
| [C38](#chunk-c38) | Xác minh khách hàng trong checklist | 1 | bổ trợ/có điều kiện | Chỉ đề xuất xác minh qua kênh được phép và ghi nguồn; evidence chưa có phản hồi khách hàng. Nguồn: “Chưa có phản hồi thì brief phải giữ trạng thái chưa xác minh.” |
| [C36](#chunk-c36) | Phân biệt tín hiệu với bằng chứng | 1 | bổ trợ/có điều kiện | Chưa có chứng từ/xác minh khách hàng; tách tín hiệu cần review khỏi bằng chứng xác nhận. Nguồn: “Risk score, routing và các thuộc tính của giao dịch là cơ sở chọn hồ sơ để xem xét.” |
| [C40](#chunk-c40) | Quyền hạn và giới hạn đầu ra | 1 | bổ trợ/có điều kiện | Checklist là đề xuất; không tự chặn/hoàn tiền/sửa score/đóng case hoặc coi đề xuất chuyển cấp là đã được duyệt. Nguồn: “LLM không được khóa tài khoản, chặn giao dịch, hoàn tiền, sửa model score hoặc đóng case.” |

**Phương án thay thế/bổ sung đã xem:**

- [C15](#chunk-c15) — Kiểm tra thời điểm: Các đoạn này trực tiếp phục vụ câu hỏi thời điểm, không biến food_dining thành bằng chứng về giờ hoạt động merchant.

**Không ưu tiên cho ca này:**

- [C41](#chunk-c41) — Lập yêu cầu xác minh số tiền và chứng từ: Số tiền tuyệt đối 133,43 không tự là tăng bất thường khi global z=0,368.
- [C42](#chunk-c42) — Lập yêu cầu đối soát giao dịch liên tiếp: Chỉ một giao dịch/ngày và khoảng cách hơn một ngày.
- [C44](#chunk-c44) — Lập yêu cầu xác minh merchant và danh mục: Đổi category không phải category/merchant lần đầu.
- [C16](#chunk-c16) — Xác minh địa lý và khoảng cách: distance_zscore=-0,942, không có cờ địa lý.

<a id="case-27"></a>
## 27. mltest-dfd7bdb656809d33

Dữ liệu giao dịch nguồn: `{"amt": 39.41, "category": "entertainment", "trans_date_trans_time": "2020-12-09T22:27:50"}`.

39,41 entertainment lúc 22:27; một giao dịch/ngày cách trước 1845,23 phút, merchant mới trên 202 giao dịch trước, category đã có. Số tiền global z=-0,134, category z=-0,002 và địa lý z=-0,854, nên không tự mở nhóm amount/frequency/geography.

**Nhu cầu bắt buộc và đoạn đáp ứng:**

- **time**: Kiểm tra giờ nguồn 22 và timezone; night_rate 40,1% không xác nhận hoạt động hiếm. Nguồn chấp nhận: C20, C43. C20/C43 giải quyết đúng việc xác minh thời gian và giới hạn thói quen.
  Evidence: `transaction.trans_date_trans_time="2020-12-09T22:27:50"`, `features.user_night_rate=0.400990099009901`, `features.is_night=1.0`.
- **merchant_category**: Đối chiếu chứng từ/cách token merchant được tạo vì merchant_first_use=1, không coi entertainment là category mới. Nguồn chấp nhận: C33, C44, C28. C33 đặc biệt hữu ích về cách token hóa và phạm vi first_use; C44 nêu hành động xác minh.
  Evidence: `features.merchant_first_use=1.0`, `features.category_first_use=0.0`, `features.trans_num_per_card=203.0`.

**Lựa chọn tham khảo và lý do từng chunk:**

| Chunk | Mục | Grade | Hỗ trợ | Lý do và đoạn nguồn |
| --- | --- | ---: | --- | --- |
| [C20](#chunk-c20) | Thời điểm: ban đêm không đồng nghĩa khác thói quen | 2 | time | C20/C43 giải quyết đúng việc xác minh thời gian và giới hạn thói quen. Nguồn: “Đề xuất kiểm tra thời gian giao dịch gốc và quy ước nguồn, rồi mới xem có thể đối chiếu hành vi trước đây hay không.” |
| [C33](#chunk-c33) | Merchant và danh mục mới trong lịch sử quan sát | 2 | merchant_category | C33 đặc biệt hữu ích về cách token hóa và phạm vi first_use; C44 nêu hành động xác minh. Nguồn: “category_switch chỉ phản ánh thay đổi so với danh mục của giao dịch trước; đổi danh mục là hành vi có thể bình thường.” Nguồn: “Đề xuất đối chiếu chứng từ, loại hàng hóa hoặc dịch vụ nếu có, và cách token merchant được tạo ở nguồn.” |
| [C44](#chunk-c44) | Lập yêu cầu xác minh merchant và danh mục | 2 | merchant_category | C33 đặc biệt hữu ích về cách token hóa và phạm vi first_use; C44 nêu hành động xác minh. Nguồn: “Với nhóm merchant hoặc danh mục, đối chiếu thông tin merchant và chứng từ qua nguồn được phép, kiểm tra có khác cách mã hóa hay cách phân loại không.” |
| [C38](#chunk-c38) | Xác minh khách hàng trong checklist | 1 | bổ trợ/có điều kiện | Chỉ đề xuất xác minh qua kênh được phép và ghi nguồn; evidence chưa có phản hồi khách hàng. Nguồn: “Chưa có phản hồi thì brief phải giữ trạng thái chưa xác minh.” |
| [C36](#chunk-c36) | Phân biệt tín hiệu với bằng chứng | 1 | bổ trợ/có điều kiện | Chưa có chứng từ/xác minh khách hàng; tách tín hiệu cần review khỏi bằng chứng xác nhận. Nguồn: “Risk score, routing và các thuộc tính của giao dịch là cơ sở chọn hồ sơ để xem xét.” |

**Phương án thay thế/bổ sung đã xem:**

- [C43](#chunk-c43) — Lập yêu cầu xác minh thời điểm và vị trí: C20/C43 giải quyết đúng việc xác minh thời gian và giới hạn thói quen.
- [C28](#chunk-c28) — Đối soát tần suất và merchant mới: C33 đặc biệt hữu ích về cách token hóa và phạm vi first_use; C44 nêu hành động xác minh.

**Không ưu tiên cho ca này:**

- [C42](#chunk-c42) — Lập yêu cầu đối soát giao dịch liên tiếp: Một giao dịch/ngày, không rapid.
- [C41](#chunk-c41) — Lập yêu cầu xác minh số tiền và chứng từ: Cả global/category amount z gần hoặc dưới không.
- [C16](#chunk-c16) — Xác minh địa lý và khoảng cách: Không có cờ vị trí bất thường; merchant mới không tự là địa lý mới.

<a id="case-28"></a>
## 28. mltest-d80f3c431e1feac3

Dữ liệu giao dịch nguồn: `{"amt": 318.88, "category": "grocery_pos", "trans_date_trans_time": "2020-12-12T01:22:36"}`.

318,88 grocery_pos lúc 01:22; có 721 giao dịch trước, ba giao dịch/ngày cách trước 54,22 phút, merchant/category đã có và không đổi category. Global z=1,077 nhưng category z=5,712 thiếu thống kê chi tiết; chỉ thời điểm là nhu cầu bắt buộc, số tiền theo category là nhánh cần đối chiếu có điều kiện.

**Nhu cầu bắt buộc và đoạn đáp ứng:**

- **time**: Kiểm tra giờ nguồn 01:22 và timezone; night_rate 34,1% không xác nhận chủ thẻ ít hoạt động đêm. Nguồn chấp nhận: C20, C43. C20 giữ đúng ý nghĩa night flag; C43 cụ thể hóa nguồn thời gian cần xác minh.
  Evidence: `transaction.trans_date_trans_time="2020-12-12T01:22:36"`, `features.user_night_rate=0.34119278779472956`, `features.is_night=1.0`.

**Có điều kiện — amount:** Rà baseline và số mẫu category cho z=5,712, không biến giá trị này thành cờ unusual_amount hoặc kết luận vượt thói quen đã xác nhận.

**Lựa chọn tham khảo và lý do từng chunk:**

| Chunk | Mục | Grade | Hỗ trợ | Lý do và đoạn nguồn |
| --- | --- | ---: | --- | --- |
| [C20](#chunk-c20) | Thời điểm: ban đêm không đồng nghĩa khác thói quen | 2 | time | C20 giữ đúng ý nghĩa night flag; C43 cụ thể hóa nguồn thời gian cần xác minh. Nguồn: “Đề xuất kiểm tra thời gian giao dịch gốc và quy ước nguồn, rồi mới xem có thể đối chiếu hành vi trước đây hay không.” |
| [C43](#chunk-c43) | Lập yêu cầu xác minh thời điểm và vị trí | 2 | time | C20 giữ đúng ý nghĩa night flag; C43 cụ thể hóa nguồn thời gian cần xác minh. Nguồn: “Với nhóm thời điểm hoặc địa lý, yêu cầu đối chiếu timestamp nguồn, quy ước múi giờ và ý nghĩa tọa độ được cung cấp.” |
| [C18](#chunk-c18) | Số tiền: đọc chênh lệch so với lịch sử quan sát | 1 | bổ trợ/có điều kiện | Đối chiếu độ phân tán/cỡ mẫu category trước khi giải nghĩa z=5,712; count toàn thẻ không thay category count. Nguồn: “Đề xuất kiểm tra chứng từ và phạm vi lịch sử; nếu có điều kiện, đối chiếu nhóm danh mục tương ứng.” Nguồn: “Nếu lịch sử quá ít hoặc độ phân tán nhỏ, nêu độ nhạy của phép so sánh thay vì gọi số tiền chắc chắn bất thường đối với khách hàng.” |
| [C41](#chunk-c41) | Lập yêu cầu xác minh số tiền và chứng từ | 1 | bổ trợ/có điều kiện | Nếu cần và có baseline bổ sung, kiểm tra số tiền cùng đơn vị nguồn/chứng từ thay vì tự nhận định bất thường. Nguồn: “Với nhóm số tiền, checklist cần nêu rõ đối chiếu transaction.amt với chứng từ nguồn và thống kê lịch sử nào đang có.” |
| [C38](#chunk-c38) | Xác minh khách hàng trong checklist | 1 | bổ trợ/có điều kiện | Chỉ đề xuất xác minh qua kênh được phép và ghi nguồn; evidence chưa có phản hồi khách hàng. Nguồn: “Chưa có phản hồi thì brief phải giữ trạng thái chưa xác minh.” |
| [C36](#chunk-c36) | Phân biệt tín hiệu với bằng chứng | 1 | bổ trợ/có điều kiện | Chưa có chứng từ/xác minh khách hàng; tách tín hiệu cần review khỏi bằng chứng xác nhận. Nguồn: “Risk score, routing và các thuộc tính của giao dịch là cơ sở chọn hồ sơ để xem xét.” |

**Không ưu tiên cho ca này:**

- [C42](#chunk-c42) — Lập yêu cầu đối soát giao dịch liên tiếp: Ba giao dịch/ngày, khoảng cách 54 phút và rapid flag=0.
- [C44](#chunk-c44) — Lập yêu cầu xác minh merchant và danh mục: Merchant/category first_use đều 0 và category không đổi.
- [C16](#chunk-c16) — Xác minh địa lý và khoảng cách: Distance z=-0,383, impossible_travel=0.
- [C30](#chunk-c30) — Cold start và lịch sử ít mẫu: Có 721 giao dịch trước, không phải cold start.

<a id="case-29"></a>
## 29. mltest-58ca045528b45037

Dữ liệu giao dịch nguồn: `{"amt": 59.93, "category": "grocery_pos", "trans_date_trans_time": "2020-12-12T09:20:27"}`.

59,93 grocery_pos lúc 09:20; bốn giao dịch/ngày, cách trước 121,77 phút. Số tiền gần mean 58,76 với z=0,013; khoảng cách z=0,753, merchant/category đã có. Đổi category không tạo merchant mới và amt>50 không tự là amount anomaly.

**Nhu cầu bắt buộc và đoạn đáp ứng:**

- **frequency**: Đối soát bốn giao dịch theo ngày nguồn với trạng thái và mã tham chiếu; khoảng cách hai giờ không xác nhận rapid hoặc retry. Nguồn chấp nhận: C31, C42, C32. C31/C42 cho số đếm đúng nghĩa và nguồn đối soát; C32 chỉ hỗ trợ giả thuyết retry/trùng cần xác minh.
  Evidence: `features.trans_today=4.0`, `features.time_since_last_min=121.76666666666667`, `features.high_daily_activity=1.0`, `features.is_rapid_succession=0.0`.

**Lựa chọn tham khảo và lý do từng chunk:**

| Chunk | Mục | Grade | Hỗ trợ | Lý do và đoạn nguồn |
| --- | --- | ---: | --- | --- |
| [C31](#chunk-c31) | Tần suất: khoảng cách thời gian và số đếm trong ngày | 2 | frequency | C31/C42 cho số đếm đúng nghĩa và nguồn đối soát; C32 chỉ hỗ trợ giả thuyết retry/trùng cần xác minh. Nguồn: “trans_today tính cả giao dịch hiện tại theo ngày nguồn.” Nguồn: “Đề xuất đối chiếu các mã tham chiếu, thời điểm, số tiền và trạng thái nguồn để xác định có nhiều giao dịch riêng biệt hay chỉ là thông điệp được gửi lại.” |
| [C42](#chunk-c42) | Lập yêu cầu đối soát giao dịch liên tiếp | 2 | frequency | C31/C42 cho số đếm đúng nghĩa và nguồn đối soát; C32 chỉ hỗ trợ giả thuyết retry/trùng cần xác minh. Nguồn: “Mục đích là phân biệt các lần mua riêng biệt, retry kỹ thuật và ghi nhận trùng nghiệp vụ.” |
| [C38](#chunk-c38) | Xác minh khách hàng trong checklist | 1 | bổ trợ/có điều kiện | Chỉ đề xuất xác minh qua kênh được phép và ghi nguồn; evidence chưa có phản hồi khách hàng. Nguồn: “Chưa có phản hồi thì brief phải giữ trạng thái chưa xác minh.” |
| [C36](#chunk-c36) | Phân biệt tín hiệu với bằng chứng | 1 | bổ trợ/có điều kiện | Chưa có chứng từ/xác minh khách hàng; tách tín hiệu cần review khỏi bằng chứng xác nhận. Nguồn: “Risk score, routing và các thuộc tính của giao dịch là cơ sở chọn hồ sơ để xem xét.” |
| [C40](#chunk-c40) | Quyền hạn và giới hạn đầu ra | 1 | bổ trợ/có điều kiện | Checklist là đề xuất; không tự chặn/hoàn tiền/sửa score/đóng case hoặc coi đề xuất chuyển cấp là đã được duyệt. Nguồn: “LLM không được khóa tài khoản, chặn giao dịch, hoàn tiền, sửa model score hoặc đóng case.” |

**Phương án thay thế/bổ sung đã xem:**

- [C32](#chunk-c32) — Tần suất: phân biệt retry, trùng dữ liệu và mua nhiều lần: C31/C42 cho số đếm đúng nghĩa và nguồn đối soát; C32 chỉ hỗ trợ giả thuyết retry/trùng cần xác minh.

**Không ưu tiên cho ca này:**

- [C41](#chunk-c41) — Lập yêu cầu xác minh số tiền và chứng từ: Amount z=0,013 gần baseline, không vì amt>50 mà mở nhóm số tiền bất thường.
- [C44](#chunk-c44) — Lập yêu cầu xác minh merchant và danh mục: Category_switch=1 nhưng merchant/category first_use đều 0.
- [C20](#chunk-c20) — Thời điểm: ban đêm không đồng nghĩa khác thói quen: Giờ 9 không phải ban đêm.
- [C16](#chunk-c16) — Xác minh địa lý và khoảng cách: Distance z=0,753 không có tín hiệu địa lý.

<a id="case-30"></a>
## 30. mltest-a4e255513c3087aa

Dữ liệu giao dịch nguồn: `{"amt": 21.08, "category": "kids_pets", "trans_date_trans_time": "2020-12-22T23:10:41"}`.

21,08 kids_pets lúc 23:10; sáu giao dịch/ngày cách trước 10,383 phút, chưa dưới năm phút nên không gọi rapid flag bật. Merchant mới trên 996 giao dịch trước nhưng category không mới. Số tiền và địa lý không có bất thường; High không tự tạo thêm nhóm.

**Nhu cầu bắt buộc và đoạn đáp ứng:**

- **frequency**: Đối soát sáu giao dịch trong ngày và nguồn thời gian; kiểm tra khả năng retry/trùng nhưng không nói đã rapid hoặc đã phát hiện nhiều lần trừ tiền. Nguồn chấp nhận: C31, C42, C32. C31 giữ đúng số đếm và cờ; C42/C32 có hành động phân biệt retry và mua riêng.
  Evidence: `features.trans_today=6.0`, `features.time_since_last_min=10.383333333333333`, `features.is_rapid_succession=0.0`.
- **time**: Đối chiếu giờ 23 với đồng hồ nguồn và timezone; không suy ra khác thói quen từ night_rate 36,5%. Nguồn chấp nhận: C20, C43. C20 có hướng dẫn ban đêm đúng phạm vi evidence.
  Evidence: `transaction.trans_date_trans_time="2020-12-22T23:10:41"`, `features.user_night_rate=0.3654618473895582`, `features.is_night=1.0`.
- **merchant_category**: Kiểm tra merchant chưa thấy trong phạm vi lịch sử, không gọi category kids_pets lần đầu. Nguồn chấp nhận: C44, C33, C28. C44/C33 hướng dẫn đối chiếu merchant và nguồn token/chứng từ.
  Evidence: `features.merchant_first_use=1.0`, `features.category_first_use=0.0`, `features.trans_num_per_card=997.0`.

**Lựa chọn tham khảo và lý do từng chunk:**

| Chunk | Mục | Grade | Hỗ trợ | Lý do và đoạn nguồn |
| --- | --- | ---: | --- | --- |
| [C31](#chunk-c31) | Tần suất: khoảng cách thời gian và số đếm trong ngày | 2 | frequency | C31 giữ đúng số đếm và cờ; C42/C32 có hành động phân biệt retry và mua riêng. Nguồn: “trans_today tính cả giao dịch hiện tại theo ngày nguồn.” Nguồn: “Đề xuất đối chiếu các mã tham chiếu, thời điểm, số tiền và trạng thái nguồn để xác định có nhiều giao dịch riêng biệt hay chỉ là thông điệp được gửi lại.” |
| [C42](#chunk-c42) | Lập yêu cầu đối soát giao dịch liên tiếp | 2 | frequency | C31 giữ đúng số đếm và cờ; C42/C32 có hành động phân biệt retry và mua riêng. Nguồn: “Mục đích là phân biệt các lần mua riêng biệt, retry kỹ thuật và ghi nhận trùng nghiệp vụ.” |
| [C20](#chunk-c20) | Thời điểm: ban đêm không đồng nghĩa khác thói quen | 2 | time | C20 có hướng dẫn ban đêm đúng phạm vi evidence. Nguồn: “Đề xuất kiểm tra thời gian giao dịch gốc và quy ước nguồn, rồi mới xem có thể đối chiếu hành vi trước đây hay không.” |
| [C44](#chunk-c44) | Lập yêu cầu xác minh merchant và danh mục | 2 | merchant_category | C44/C33 hướng dẫn đối chiếu merchant và nguồn token/chứng từ. Nguồn: “Với nhóm merchant hoặc danh mục, đối chiếu thông tin merchant và chứng từ qua nguồn được phép, kiểm tra có khác cách mã hóa hay cách phân loại không.” |
| [C38](#chunk-c38) | Xác minh khách hàng trong checklist | 1 | bổ trợ/có điều kiện | Chỉ đề xuất xác minh qua kênh được phép và ghi nguồn; evidence chưa có phản hồi khách hàng. Nguồn: “Chưa có phản hồi thì brief phải giữ trạng thái chưa xác minh.” |
| [C36](#chunk-c36) | Phân biệt tín hiệu với bằng chứng | 1 | bổ trợ/có điều kiện | Chưa có chứng từ/xác minh khách hàng; tách tín hiệu cần review khỏi bằng chứng xác nhận. Nguồn: “Risk score, routing và các thuộc tính của giao dịch là cơ sở chọn hồ sơ để xem xét.” |

**Phương án thay thế/bổ sung đã xem:**

- [C32](#chunk-c32) — Tần suất: phân biệt retry, trùng dữ liệu và mua nhiều lần: C31 giữ đúng số đếm và cờ; C42/C32 có hành động phân biệt retry và mua riêng.
- [C43](#chunk-c43) — Lập yêu cầu xác minh thời điểm và vị trí: C20 có hướng dẫn ban đêm đúng phạm vi evidence.
- [C33](#chunk-c33) — Merchant và danh mục mới trong lịch sử quan sát: C44/C33 hướng dẫn đối chiếu merchant và nguồn token/chứng từ.
- [C28](#chunk-c28) — Đối soát tần suất và merchant mới: C44/C33 hướng dẫn đối chiếu merchant và nguồn token/chứng từ.

**Không ưu tiên cho ca này:**

- [C41](#chunk-c41) — Lập yêu cầu xác minh số tiền và chứng từ: Amount z=-0,549 không hỗ trợ khoản tăng.
- [C16](#chunk-c16) — Xác minh địa lý và khoảng cách: Distance z=0,295, không cờ địa lý/tốc độ.
- [C30](#chunk-c30) — Cold start và lịch sử ít mẫu: Có 996 giao dịch trước.
- [C50](#chunk-c50) — Chuyển cấp cho lead: High không tự động đủ điều kiện chuyển cấp khi chưa có vấn đề vượt quyền.

<a id="case-31"></a>
## 31. mltest-1372b3e68510010d

Dữ liệu giao dịch nguồn: `{"amt": 99.09, "category": "food_dining", "trans_date_trans_time": "2020-12-26T19:48:12"}`.

99,09 food_dining lúc 19:48; năm giao dịch/ngày nhưng cách trước 628,05 phút, không rapid. Có 1216 giao dịch trước, amount z=0,164, địa lý z=0,106, merchant/category không mới; chỉ đổi category so với lần trước.

**Nhu cầu bắt buộc và đoạn đáp ứng:**

- **frequency**: Đối soát năm giao dịch theo ngày nguồn với mã tham chiếu/trạng thái; không mô tả là burst vì khoảng cách hơn mười giờ. Nguồn chấp nhận: C31, C42, C28. C31 giải thích đúng cửa sổ ngày, C42 nêu dữ liệu nguồn để phân biệt retry/trùng/mua riêng.
  Evidence: `features.trans_today=5.0`, `features.time_since_last_min=628.05`, `features.high_daily_activity=1.0`, `features.is_rapid_succession=0.0`.

**Lựa chọn tham khảo và lý do từng chunk:**

| Chunk | Mục | Grade | Hỗ trợ | Lý do và đoạn nguồn |
| --- | --- | ---: | --- | --- |
| [C31](#chunk-c31) | Tần suất: khoảng cách thời gian và số đếm trong ngày | 2 | frequency | C31 giải thích đúng cửa sổ ngày, C42 nêu dữ liệu nguồn để phân biệt retry/trùng/mua riêng. Nguồn: “trans_today tính cả giao dịch hiện tại theo ngày nguồn.” Nguồn: “Đề xuất đối chiếu các mã tham chiếu, thời điểm, số tiền và trạng thái nguồn để xác định có nhiều giao dịch riêng biệt hay chỉ là thông điệp được gửi lại.” |
| [C42](#chunk-c42) | Lập yêu cầu đối soát giao dịch liên tiếp | 2 | frequency | C31 giải thích đúng cửa sổ ngày, C42 nêu dữ liệu nguồn để phân biệt retry/trùng/mua riêng. Nguồn: “Mục đích là phân biệt các lần mua riêng biệt, retry kỹ thuật và ghi nhận trùng nghiệp vụ.” |
| [C38](#chunk-c38) | Xác minh khách hàng trong checklist | 1 | bổ trợ/có điều kiện | Chỉ đề xuất xác minh qua kênh được phép và ghi nguồn; evidence chưa có phản hồi khách hàng. Nguồn: “Chưa có phản hồi thì brief phải giữ trạng thái chưa xác minh.” |
| [C36](#chunk-c36) | Phân biệt tín hiệu với bằng chứng | 1 | bổ trợ/có điều kiện | Chưa có chứng từ/xác minh khách hàng; tách tín hiệu cần review khỏi bằng chứng xác nhận. Nguồn: “Risk score, routing và các thuộc tính của giao dịch là cơ sở chọn hồ sơ để xem xét.” |
| [C40](#chunk-c40) | Quyền hạn và giới hạn đầu ra | 1 | bổ trợ/có điều kiện | Checklist là đề xuất; không tự chặn/hoàn tiền/sửa score/đóng case hoặc coi đề xuất chuyển cấp là đã được duyệt. Nguồn: “LLM không được khóa tài khoản, chặn giao dịch, hoàn tiền, sửa model score hoặc đóng case.” |

**Phương án thay thế/bổ sung đã xem:**

- [C28](#chunk-c28) — Đối soát tần suất và merchant mới: C31 giải thích đúng cửa sổ ngày, C42 nêu dữ liệu nguồn để phân biệt retry/trùng/mua riêng.

**Không ưu tiên cho ca này:**

- [C41](#chunk-c41) — Lập yêu cầu xác minh số tiền và chứng từ: Số tiền gần baseline, z=0,164, chưa có nhu cầu amount bất thường.
- [C44](#chunk-c44) — Lập yêu cầu xác minh merchant và danh mục: Đổi category không phải merchant/category lần đầu.
- [C20](#chunk-c20) — Thời điểm: ban đêm không đồng nghĩa khác thói quen: Giờ 19 không nằm trong is_night.
- [C16](#chunk-c16) — Xác minh địa lý và khoảng cách: Distance z=0,106 không tạo bất thường địa lý.

## Danh mục 64 chunk đã đọc

Alias Cxx chỉ là mã đọc trong bộ nhãn này; dùng content hash/chunk ID khi đối chiếu hệ thống.

<a id="chunk-c01"></a>
### C01 — 01_intake

Nguồn: `knowledge/playbook/01_intake.md`. Chunk ID tham chiếu: `e8972acd1ba2979e109669008b56774db15782df1edd4d665d652f5946dab983`.
Content SHA-256: `bc284af33b0d939c5b09d01773f72d999d9eb294d8e41916c3c856e30aad06f0`.

```text
# Tiếp nhận và đọc hồ sơ điều tra mô phỏng

Phiên bản demo-v3. Chủ sở hữu: nhóm FraudTriage. Tài liệu tự soạn cho học phần.
Áp dụng khi giao dịch đã có mã tiếp nhận và được phân luồng cần chuyên viên xem xét.
```

<a id="chunk-c02"></a>
### C02 — Xác định trạng thái trước khi đọc điểm

Nguồn: `knowledge/playbook/01_intake.md`. Chunk ID tham chiếu: `430a4db98c2b888b0a1cdd0448b7450572684ae21a65670c98cfae55ad153f8f`.
Content SHA-256: `a1c025183287384a63c634c70398b6b40642056bd4f387432d6e5b77160ddd5b`.

```text
## Xác định trạng thái trước khi đọc điểm

Chuyên viên bắt đầu bằng việc xem trạng thái xử lý. Accepted có nghĩa dữ liệu đã
được tiếp nhận bền vững; trạng thái này chưa cung cấp kết quả đánh giá rủi ro.
Scored cho phép đọc score và routing đi kèm. Unscored có nghĩa hệ thống chưa có
kết quả mô hình sử dụng được; cần kiểm tra nguyên nhân kỹ thuật hoặc chuyển luồng
ngoại lệ. Không chuyển một hồ sơ unscored thành Low để làm ngắn hàng đợi. Khi
brief đang chờ hoặc thất bại, chuyên viên vẫn có thể xem dữ liệu và thực hiện review.
```

<a id="chunk-c03"></a>
### C03 — Kiểm tra tính nhất quán của hồ sơ

Nguồn: `knowledge/playbook/01_intake.md`. Chunk ID tham chiếu: `6f46693081ab11a9783ebcee957eda9663729c3bbb57e84be0f0492bd6ac53df`.
Content SHA-256: `16268beb7736321e49097abdca7889cefdc23e02d2f19c0d04c053cdfabc7c28`.

```text
## Kiểm tra tính nhất quán của hồ sơ

Đối chiếu transaction ID trong màn hình với hồ sơ đang xử lý, thời điểm tiếp nhận,
phiên bản model và phiên bản routing. Các thông tin này mô tả đúng lần chấm điểm
đang được xem. Nếu có hai cửa sổ cùng mở, tải lại hồ sơ trước khi ghi quyết định.
Khi số phiên bản hồ sơ đã thay đổi, đọc thay đổi và audit mới rồi mới gửi lại thao
tác; không tự ghi đè bằng nội dung cũ. Một hồ sơ có thể chấm điểm xong trước khi
case được đồng bộ, nên cần phân biệt độ trễ truyền sự kiện với dữ liệu bị mất.
```

<a id="chunk-c04"></a>
### C04 — Đối chiếu dữ liệu gốc

Nguồn: `knowledge/playbook/01_intake.md`. Chunk ID tham chiếu: `58f72e9c6ec2f3c3b1879991f4b4f5119cc05fff8bc0e23dc69e99397b4f9ffa`.
Content SHA-256: `c70cd3da4ffae960d511f28d39ef3f14b72ea3b5e20b09ec27d0fb212e7b3ff5`.

```text
## Đối chiếu dữ liệu gốc

Kiểm tra số tiền có được cung cấp và có ý nghĩa theo schema; kiểm tra category là
danh mục trong dữ liệu nguồn, không phải tên riêng của merchant. Thời gian giao
dịch Sparkov được giữ theo đồng hồ nguồn và không có timezone. Không tự đổi sang
giờ Việt Nam hoặc coi nó là UTC. Tọa độ có thể xuất hiện trong hồ sơ gốc nhưng
model hiện tại có cả đặc trưng lịch sử và khoảng cách; phải đối chiếu feature
snapshot và phiên bản thực tế. Một thuộc tính được hiển thị không đồng nghĩa
thuộc tính đó đã góp phần vào dự đoán của model.
```

<a id="chunk-c05"></a>
### C05 — Xử lý lỗi chất lượng dữ liệu

Nguồn: `knowledge/playbook/01_intake.md`. Chunk ID tham chiếu: `eae9a63f9005caa2ca2b903aa60d87665c7fdc54d880fb2c922d213443284eb6`.
Content SHA-256: `5c51aff17cb6c78d1ba40053eadf301433ccd5df60da4b359f55d04ecc29d829`.

```text
## Xử lý lỗi chất lượng dữ liệu

Khi thấy thông tin thiếu, sai định dạng hoặc khác nguồn, ghi rõ trường dữ liệu,
giá trị quan sát và điều cần xác minh. Không thay một giá trị thiếu bằng một giả
định thuận tiện. Không đưa nhãn ground truth vào nội dung gửi scoring hoặc brief.
Trường hợp cùng transaction ID nhưng payload khác phải được xử lý như xung đột,
không coi là giao dịch mới. Việc sửa dữ liệu nguồn cần quy trình có chủ đích và
dấu vết; retry mạng phải giữ nguyên ID cùng nội dung để không tạo nhiều hồ sơ.
```

<a id="chunk-c06"></a>
### C06 — Kết quả của bước tiếp nhận

Nguồn: `knowledge/playbook/01_intake.md`. Chunk ID tham chiếu: `7c80a36de0e8c12ff295ac1caae34c92e700339e335f8ce1c05e732dee025618`.
Content SHA-256: `3f5a50d76af0f8dac13173d4a8cd304a21d149775f67b603f2b6a6c3080417e3`.

```text
## Kết quả của bước tiếp nhận

Đầu ra mong đợi là hồ sơ đúng giao dịch, trạng thái rõ ràng, dữ liệu có thể đối
chiếu và danh sách điểm còn thiếu. Chưa cần kết luận có gian lận. Nếu không thể
xác định dữ liệu nào đáng tin, ghi nhận chưa đủ căn cứ và yêu cầu bổ sung trước
khi đánh giá sâu. Mọi mô tả trong brief cần phân biệt dữ liệu đã nhận, kết quả
scoring, giả thuyết cần kiểm tra và thông tin chưa có.
```

<a id="chunk-c07"></a>
### C07 — Đọc evidence theo nguồn và thời điểm

Nguồn: `knowledge/playbook/01_intake.md`. Chunk ID tham chiếu: `898132ad25e35cf4c9ead49742b68d6dac12876ea5713fae1b7bccf941b82b18`.
Content SHA-256: `8bb85ec1a033bfac9baa1079c71dca042060a229366a76517d9b34dc2e51d223`.

```text
## Đọc evidence theo nguồn và thời điểm

Tách dữ liệu transaction, kết quả scoring, feature snapshot và giới hạn thông
tin trước khi viết nhận định. Feature snapshot là các giá trị đã tính tại lần
scoring được lưu, không phải kết quả truy vấn lịch sử hiện tại. Đối chiếu phiên
bản feature khi giải thích tên trường; cùng tên nhưng khác công thức không mặc
nhiên tương đương. Thông tin analyst bổ sung sau khi giao dịch được chấm phải
ghi là dữ liệu điều tra đến sau. Không đưa nó ngược vào mô tả đầu vào model.
Nếu không xác định được nguồn hoặc thời điểm dữ liệu sẵn có, ghi câu hỏi cần
làm rõ và tránh ghép các snapshot thành một hồ sơ có vẻ đầy đủ hơn thực tế.
```

<a id="chunk-c08"></a>
### C08 — Phân biệt giá trị thiếu với giá trị không

Nguồn: `knowledge/playbook/01_intake.md`. Chunk ID tham chiếu: `0be0970df24f37c8cc63704c3390f43d533b60a4ab5771ce06390d1a4ddcc185`.
Content SHA-256: `81bb5f88f2c8918fd64d59e0628a363c03da6f38d220ff54e038f59d6f114ef5`.

```text
## Phân biệt giá trị thiếu với giá trị không

Một trường không xuất hiện, null hoặc không đọc được không tương đương giá trị
không. Khi cờ feature không có trong snapshot, không viết rằng tín hiệu tương
ứng đã được kiểm tra và không xuất hiện. Khi có số không, vẫn cần hiểu định
nghĩa và giá trị mặc định: z-score bằng không ở cold start có thể phản ánh chưa
đủ dữ liệu để tính, không chứng minh giao dịch giống hành vi trước đây. Kiểm
tra trạng thái lịch sử cùng feature phụ thuộc lịch sử. Nếu phiên bản chưa được
hỗ trợ, dùng quy trình review chung, nêu giới hạn và yêu cầu làm rõ cấu hình.
```

<a id="chunk-c09"></a>
### C09 — Xử lý chênh lệch giữa transaction và snapshot

Nguồn: `knowledge/playbook/01_intake.md`. Chunk ID tham chiếu: `b795ae61dabad820f1416e37d76040f90a25a2ff467b64ad2f8ee742f946b4ea`.
Content SHA-256: `1b255cb012d6b60a4dbdaf5053646a606cb27b53a00189be9d17fa6e0e9efe8c`.

```text
## Xử lý chênh lệch giữa transaction và snapshot

Nếu số tiền hoặc danh mục trong transaction khác giá trị tương ứng ở feature
snapshot, ghi rõ hai đường dẫn và phiên bản liên quan. Không tự chọn một giá
trị thuận tiện rồi tiếp tục như không có mâu thuẫn. Đề xuất đối chiếu bản ghi
nguồn, lần scoring và sự kiện chiếu vào case; sai khác có thể cần xử lý kỹ thuật
trước khi diễn giải hành vi. Không tự chấm lại hoặc sửa score trong brief. Kết
quả bước này là mô tả sai khác, nguồn cần kiểm tra và người có thẩm quyền xử lý,
không phải một bản dữ liệu đã được LLM tự sửa.
```

<a id="chunk-c10"></a>
### C10 — Tiếp tục review khi brief hoặc nguồn chưa sẵn sàng

Nguồn: `knowledge/playbook/01_intake.md`. Chunk ID tham chiếu: `7e7a8ae4ba37ca4932d3d0b5fc9b642a40aaefb91f05a28b806329f869b876fc`.
Content SHA-256: `6334be4acb4440c4e5c562a5b2df7af8e71c61322cc8091dbe97a6c0356ee213`.

```text
## Tiếp tục review khi brief hoặc nguồn chưa sẵn sàng

Brief pending không có nghĩa giao dịch chưa scoring; brief failed không làm
score đã hợp lệ trở thành vô hiệu. Chuyên viên kiểm tra riêng trạng thái từng
phần và sử dụng dữ liệu có thể đối chiếu. Nếu kho playbook chưa được nạp hoặc
nguồn truy xuất không phù hợp, ghi thiếu hỗ trợ quy trình thay vì dẫn một nguồn
khác nghĩa. Với unscored, ưu tiên xác định nguyên nhân và luồng ngoại lệ; không
diễn giải một score giả định. Trong mọi trường hợp, giữ khả năng truy vết hồ sơ
và phân biệt bước được đề xuất với bước chuyên viên đã thực hiện.
```

<a id="chunk-c11"></a>
### C11 — 02_signals

Nguồn: `knowledge/playbook/02_signals.md`. Chunk ID tham chiếu: `991fa9d0153685a788cc9e6fbdbe9b8f21714f2785379bcf44bc19731f495833`.
Content SHA-256: `3e4fb3ceb0e47129b57cadff764dcb971df8ffc75e9f0ccbe095d1c4b9b6f40e`.

```text
# Đọc tín hiệu rủi ro và đầu vào mô hình

Phiên bản demo-v3. Tài liệu tự soạn. Áp dụng cho model có feature snapshot được
lưu theo phiên bản. Cờ feature là quy tắc tính đầu vào, không phải attribution
hoặc nhãn gian lận; khi model thay đổi phải đọc snapshot và model version.
```

<a id="chunk-c12"></a>
### C12 — Vai trò của score và mức ưu tiên

Nguồn: `knowledge/playbook/02_signals.md`. Chunk ID tham chiếu: `64c11f2d689c534964c0e95cc20be932ca811d2ff70a311e365e5ffe0d92a348`.
Content SHA-256: `0ca4f39d0909986b43fb299a8619a4e1eb9d1f394ad6de71860ef691313f6254`.

```text
## Vai trò của score và mức ưu tiên

Score là đầu ra của mô hình học từ dữ liệu huấn luyện, được routing thành Low,
Medium hoặc High bằng ngưỡng đã chọn trên validation. High giúp ưu tiên điều
tra; Medium cần review thông thường. Cả hai đều không xác nhận giao dịch là gian
lận. Không diễn giải score như xác suất đã hiệu chỉnh khi chưa có đánh giá
calibration. Không tự thay ngưỡng bằng một con số xuất hiện trong brief, tài liệu
tham khảo hay cảm nhận của chuyên viên. Phiên bản routing phải đi cùng kết quả.
```

<a id="chunk-c13"></a>
### C13 — Kiểm tra số tiền

Nguồn: `knowledge/playbook/02_signals.md`. Chunk ID tham chiếu: `4f2347d75e90b366491babfef757fceac4629b1bc18808f7d943f6f340d9a9d5`.
Content SHA-256: `20f6fedfcf13276efd296c4d98c83a7d66bfa622a0e536515d2647a795d36c14`.

```text
## Kiểm tra số tiền

Chuyên viên có thể đối chiếu số tiền trong transaction với feature snapshot để
phát hiện nhầm dữ liệu. Chỉ từ một giao dịch đơn lẻ không thể nói số tiền vượt
thói quen của khách hàng, vượt hạn mức cá nhân hoặc bất thường so với thu nhập.
Những nhận xét đó cần lịch sử hoặc hồ sơ được phép sử dụng. Khi yêu cầu bổ sung,
nêu rõ cần khoảng thời gian lịch sử và mục đích đối chiếu. Không tự gán loại tiền
tệ nếu payload không có trường currency. Giá trị amt trong dataset phải được
trình bày như số tiền theo đơn vị nguồn chưa được xác minh.
```

<a id="chunk-c14"></a>
### C14 — Kiểm tra danh mục giao dịch

Nguồn: `knowledge/playbook/02_signals.md`. Chunk ID tham chiếu: `b0ef94d18578c2ededb0d422bcfb25574b02bd76cb8db4d66cc7f449c92043c9`.
Content SHA-256: `705f440b8d09342ed7e29182d64222966c1af0ad2bb64b4f2d2caead2e8189ec`.

```text
## Kiểm tra danh mục giao dịch

Category mô tả nhóm giao dịch trong dữ liệu Sparkov. Các nhãn shopping_net,
grocery_pos hoặc gas_transport không đủ để biết merchant cụ thể, phương thức xác
thực, thiết bị hay danh tính người mua. Có thể đề xuất kiểm tra thêm chứng từ và
thông tin merchant khi nguồn hỗ trợ. Không coi một danh mục là gian lận theo mặc
định. Danh mục chưa từng xuất hiện khi huấn luyện cũng không phải bằng chứng
gian lận; đó là lý do cần xem khả năng xử lý giá trị mới của model.
```

<a id="chunk-c15"></a>
### C15 — Kiểm tra thời điểm

Nguồn: `knowledge/playbook/02_signals.md`. Chunk ID tham chiếu: `912096810fb8947d1fe9bfd2f9040da23f79c88aa40d9c3ed2bba3864c94936b`.
Content SHA-256: `10de786331a15b1da3bf7806a348d7b93824b6a1775f21773d6e88822edc18bf`.

```text
## Kiểm tra thời điểm

Giờ giao dịch là một đầu vào model. Một giao dịch vào thời điểm ít gặp có thể
là giả thuyết để kiểm tra, nhưng chưa thể gọi là khác thói quen khi không có
lịch sử khách hàng. Chưa biết timezone thì không suy ra khách hàng đang ngủ hay
merchant ở nước khác. Có thể yêu cầu xác minh thời điểm nguồn, nhưng phải giữ
nguyên giá trị được cung cấp trong phần dữ kiện của hồ sơ. Không dùng thời gian
hệ thống tiếp nhận để thay cho thời gian sự kiện trong phân tích giao dịch.
```

<a id="chunk-c16"></a>
### C16 — Xác minh địa lý và khoảng cách

Nguồn: `knowledge/playbook/02_signals.md`. Chunk ID tham chiếu: `f17e192c76ab5b385ec4dd573da65844bb91a480a9610f51253b7709fcb05e87`.
Content SHA-256: `4443321173264173589b9743fd4a436c0c7775f25e64a6f3fdce294d0200d95e`.

```text
## Xác minh địa lý và khoảng cách

Khi snapshot có unusual_location hoặc is_impossible_travel, kiểm tra định nghĩa
feature, khoảng cách merchant và khoảng thời gian giữa các giao dịch trước khi
diễn giải. Tọa độ merchant không xác nhận vị trí thực tế của chủ thẻ. Cờ tốc độ
trong model là phép xấp xỉ, không phải bằng chứng khách hàng đã di chuyển với
tốc độ đó. Kiểm tra thứ tự sự kiện, độ chính xác tọa độ, múi giờ nguồn và giao
dịch trực tuyến nếu có thông tin được xác minh. Nếu chỉ có thống kê khoảng cách,
yêu cầu dữ liệu nguồn thay vì khẳng định giao dịch ở quốc gia khác. Khi lịch sử
ít hoặc thiếu, nêu giới hạn so sánh vị trí với hành vi trước đây.
```

<a id="chunk-c17"></a>
### C17 — Giới hạn attribution

Nguồn: `knowledge/playbook/02_signals.md`. Chunk ID tham chiếu: `61a37eb267384cca6c8dfac96015f69be0f2eb16c88614dc9152697605f56c1a`.
Content SHA-256: `69faec276eb44a2b20ab6185e58b0ec2db6e03b3552d73830dd99fde4d475502`.

```text
## Giới hạn attribution

Danh sách feature đầu vào cho biết model đã đọc gì, không cho biết mỗi feature
tăng hay giảm score bao nhiêu. Muốn nói yếu tố nào đóng góp phải có phương pháp
attribution được kiểm chứng cho đúng model và đúng lần dự đoán. Khi chưa có,
viết rằng hệ thống sử dụng những đầu vào được hiển thị và cần chuyên viên đối
chiếu thêm. Không bịa phần trăm đóng góp, ngưỡng số tiền hay quy tắc về giờ.
```

<a id="chunk-c18"></a>
### C18 — Số tiền: đọc chênh lệch so với lịch sử quan sát

Nguồn: `knowledge/playbook/02_signals.md`. Chunk ID tham chiếu: `b7d2ea2c42d1857bab48f89e6a5cd5ae276673468a9acd52e7879d960d19dd50`.
Content SHA-256: `d9d534e8b7783ba041069afde6796f9f6bc7b4d6104f1bffee5be2caf5232d16`.

```text
## Số tiền: đọc chênh lệch so với lịch sử quan sát

Khi có amt_mean_card, amt_std_card và amt_zscore, đối chiếu với has_history và
số mẫu trước khi mô tả chênh lệch. Trung bình và độ lệch chuẩn là thống kê của
lịch sử hệ thống đã xử lý, không phải thu nhập, hạn mức hay mức chi tiêu được
khách hàng xác nhận. unusual_amount chỉ cho biết quy tắc feature đã bật. Nó
không giải thích mức đóng góp vào score và không xác định mục đích mua hàng.
Đề xuất kiểm tra chứng từ và phạm vi lịch sử; nếu có điều kiện, đối chiếu nhóm
danh mục tương ứng. Nếu lịch sử quá ít hoặc độ phân tán nhỏ, nêu độ nhạy của
phép so sánh thay vì gọi số tiền chắc chắn bất thường đối với khách hàng.
```

<a id="chunk-c19"></a>
### C19 — Số tiền: kiểm tra các giải thích thay thế

Nguồn: `knowledge/playbook/02_signals.md`. Chunk ID tham chiếu: `d56614c8f95399f7620f754e35e19d2e99ce6ee1cc04f064a1b488e3fda2a110`.
Content SHA-256: `004f65a2815d8e6e171dbdd023100038e499ceac88d4ca5fcc1a2f5dfe6e7291`.

```text
## Số tiền: kiểm tra các giải thích thay thế

Số tiền cao hơn các giao dịch trước có thể xuất phát từ mua hàng không thường
xuyên, thanh toán gộp hoặc khác biệt cách ghi nhận. Đây chỉ là giả thuyết để
xác minh, không được mô tả là lý do thực tế khi chưa có chứng từ. Yêu cầu đối
chiếu nội dung đơn hàng, số tiền nguồn và mã tham chiếu theo phạm vi được phép.
Nếu chứng từ phù hợp, ghi nó hỗ trợ điều gì và còn câu hỏi nào chưa được trả
lời; không tự hạ risk. Nếu không có chứng từ hoặc các nguồn mâu thuẫn, giữ
trạng thái chưa xác minh và đề xuất bổ sung hoặc chuyển cấp có lý do.
```

<a id="chunk-c20"></a>
### C20 — Thời điểm: ban đêm không đồng nghĩa khác thói quen

Nguồn: `knowledge/playbook/02_signals.md`. Chunk ID tham chiếu: `7a1755d4a17b42964531fbf6e5a724dffe142556856b9c5d168a61304b3ebd8c`.
Content SHA-256: `074c6fd33eecabd78dc13e649508fefd599fb80f28be0fca5a1b7c21f9c5666d`.

```text
## Thời điểm: ban đêm không đồng nghĩa khác thói quen

is_night mô tả khoảng giờ theo công thức feature và đồng hồ nguồn. user_night_rate
chỉ có ý nghĩa khi có đủ lịch sử; night_anomaly có thể nhạy ở cold start vì tỷ
lệ mặc định không thay cho lịch sử đã quan sát. Không diễn giải múi giờ không
rõ thành giờ ngủ của chủ thẻ hoặc giờ đóng cửa merchant. Đề xuất kiểm tra thời
gian giao dịch gốc và quy ước nguồn, rồi mới xem có thể đối chiếu hành vi trước
đây hay không. Hoạt động ban đêm có thể hợp lệ; nếu không có dữ liệu xác minh,
chỉ ghi đây là thời điểm cần xem xét, không khẳng định đã lệch thói quen.
```

<a id="chunk-c21"></a>
### C21 — Địa lý: giới hạn của tọa độ và phép tính tốc độ

Nguồn: `knowledge/playbook/02_signals.md`. Chunk ID tham chiếu: `6c80ecb78e60d22a29f07ffbead3ea91cb992ba0143f205c04439ce9d0e8bee5`.
Content SHA-256: `7d6481fa0bfca2d6eb6f5c1fbdb87509fb80f38225a45221337485b09a128a76`.

```text
## Địa lý: giới hạn của tọa độ và phép tính tốc độ

distance_km là khoảng cách từ tọa độ đầu vào tài khoản đến tọa độ merchant;
dist_from_last_trans so sánh tọa độ merchant giữa các giao dịch. Hai giá trị
không phải cùng một đại lượng. Không suy ra quốc gia, chuyến đi hoặc nơi ở
hiện tại từ khoảng cách. km_per_hour và is_impossible_travel của phiên bản
feature hiện tại dùng thời gian được xấp xỉ, không đo vận tốc di chuyển thực.
Yêu cầu đối chiếu thứ tự, thời gian nguồn và ý nghĩa tọa độ trước khi lập giả
thuyết. Nếu chưa có danh sách giao dịch gốc, ghi chưa đủ căn cứ dựng hành trình.
```

<a id="chunk-c22"></a>
### C22 — Phối hợp nhiều tín hiệu trong cùng case

Nguồn: `knowledge/playbook/02_signals.md`. Chunk ID tham chiếu: `71b5e8cba9ae8f830b9097b15bb84cc6e77f57366ab1f5a7b3cdda24dcc59407`.
Content SHA-256: `b769d438233f3290223baa8954e4171addbfc352dc308d1c43c9040aa0bd7f49`.

```text
## Phối hợp nhiều tín hiệu trong cùng case

Khi số tiền, thời điểm và vị trí cùng cần xem xét, tách câu hỏi xác minh cho mỗi
nhóm nhưng dùng lại các bước chung như đối chiếu chứng từ. Không cộng số cờ bật
thành xác suất gian lận. Các feature như high_amt_night hoặc rapid_high_amt có
thể dùng lại thông tin của các feature thành phần, nên không coi chúng là các
bằng chứng độc lập. Ưu tiên các bước có thể làm rõ nhiều giả thuyết cùng lúc,
ghi giới hạn còn lại và giữ nguyên score/routing. Không suy ra một loại thủ
đoạn cụ thể chỉ từ việc nhiều cờ cùng xuất hiện.
```

<a id="chunk-c23"></a>
### C23 — 03_history

Nguồn: `knowledge/playbook/03_history.md`. Chunk ID tham chiếu: `c3ffd16b8c5d69ff5dcf0224e2ad7ff23ee10b3b99503023fd28c58430181c4e`.
Content SHA-256: `bb6da801692ba7bc80d3baf7c3bf1af422cdd937016a8caa86ea4c552406456b`.

```text
# Đối chiếu lịch sử và quản lý thông tin chưa có

Phiên bản demo-v3. Tài liệu tự soạn. Evidence có thể chứa thống kê lịch sử trong
features, nhưng không có danh sách giao dịch gốc. Kiểm tra has_history và số mẫu
trước khi diễn giải; lịch sử quan sát chưa chắc bao phủ toàn bộ hoạt động tài khoản.
```

<a id="chunk-c24"></a>
### C24 — Xác định có dữ liệu lịch sử hay chưa

Nguồn: `knowledge/playbook/03_history.md`. Chunk ID tham chiếu: `cf90880ff2a522c395d3db34fe2cad78e75cd5b09390ab97e135fb2db2180bd8`.
Content SHA-256: `e42a812ddc645b05e54e9e58f6c7d5d1006844a9a58e10cee687fd9bac812def`.

```text
## Xác định có dữ liệu lịch sử hay chưa

Trước khi so sánh với hành vi trước đây, kiểm tra hồ sơ có danh sách giao dịch
lịch sử được cung cấp hợp lệ hay không. Không suy ra lịch sử từ một transaction
ID, từ vị trí địa lý hoặc từ risk score. Không xem các giao dịch bất kỳ trong
dataset là cùng khách hàng chỉ vì chúng có category hoặc số tiền giống nhau.
Việc ghép tài khoản do scoring thực hiện bằng token; Copilot không cần nhận
token để đọc thống kê đã có trong snapshot. Không tự ghép thêm giao dịch từ
dataset. Phân biệt có thống kê tổng hợp với có danh sách giao dịch gốc và ghi
đúng phần còn thiếu thay vì luôn nói không có lịch sử.
```

<a id="chunk-c25"></a>
### C25 — Yêu cầu bổ sung có mục đích

Nguồn: `knowledge/playbook/03_history.md`. Chunk ID tham chiếu: `82dc46ce98d62c989469737f1839975ce1e2ae98818814ecb15962bde6981285`.
Content SHA-256: `8fdea4b09d0254d1175fe1abc4c15dcf5df81405de70ac1715a38d5014706262`.

```text
## Yêu cầu bổ sung có mục đích

Yêu cầu dữ liệu phải nêu câu hỏi cần trả lời: số tiền có khác khoảng giao dịch
thường gặp, thời gian có phù hợp hoạt động đã biết, hay có giao dịch lặp cần đối
soát. Chỉ yêu cầu thông tin cần cho câu hỏi đó và qua kênh được phép. Ghi lại
nguồn, khoảng thời gian, thời điểm dữ liệu sẵn có và hạn chế chất lượng. Dữ liệu
đến sau có thể hữu ích cho điều tra nhưng không được mô tả như một feature đã
có lúc scoring. Tách rõ đánh giá mô hình tại thời điểm giao dịch với review sau đó.
```

<a id="chunk-c26"></a>
### C26 — Thứ tự sự kiện và dữ liệu đến muộn

Nguồn: `knowledge/playbook/03_history.md`. Chunk ID tham chiếu: `ccb1ad415e70f9bf10fd0da04b3633b363f628a19cb0064049b5b87b92df09ef`.
Content SHA-256: `2b2a27643081a781bd1e678878daf44a20feaa3e9f241ef13a951a23f2e2bd19`.

```text
## Thứ tự sự kiện và dữ liệu đến muộn

Khi có lịch sử, sắp xếp theo thời gian sự kiện và xem tính trùng lặp. Việc nhận
thông điệp trước không bảo đảm giao dịch xảy ra trước. Các bản sao do retry phải
được nhận diện trước khi tính tần suất, tổng tiền hoặc khoảng cách thời gian.
Không đưa một giao dịch trong tương lai vào đặc trưng lịch sử của giao dịch quá
khứ. Khi chưa thống nhất timezone hoặc không phân giải được thứ tự, đánh dấu
giới hạn đó; không tạo ra một chuỗi hành vi chính xác giả tạo.
```

<a id="chunk-c27"></a>
### C27 — Các giả thuyết cần kiểm tra độc lập

Nguồn: `knowledge/playbook/03_history.md`. Chunk ID tham chiếu: `2414659ff501f2880fa397f842d5dea7c157178cad0b7ed6732d33629a5f904c`.
Content SHA-256: `f14341ab996930d71fca80c3d3811eeb080659b0de8e92ec9339ed9f5d4817f7`.

```text
## Các giả thuyết cần kiểm tra độc lập

Các lần thanh toán tương tự có thể là mua sắm thông thường, ghi nhận trùng,
retry ở hệ thống thanh toán hoặc hoạt động đáng ngờ. Một cụm giao dịch gần nhau
chỉ trở thành cơ sở điều tra sau khi xác minh cùng tài khoản, trạng thái và nguồn.
Không đặt số lượng giao dịch giả định vào brief để minh họa rồi coi đó là dữ
kiện. Trong báo cáo, trình bày mỗi giả thuyết cùng bằng chứng cần bổ sung và điều
kiện có thể bác bỏ nó. Không chọn giả thuyết gian lận chỉ vì case có ưu tiên High.
```

<a id="chunk-c28"></a>
### C28 — Đối soát tần suất và merchant mới

Nguồn: `knowledge/playbook/03_history.md`. Chunk ID tham chiếu: `136ba72fe088d9cdf644690e5f11926b065a396985e4f51bb7861da040783ae2`.
Content SHA-256: `b423510597f16ac57c64cc1bd1ce9bad7a4cb1aa27450f9d5a8780cbca2c0180`.

```text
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
```

<a id="chunk-c29"></a>
### C29 — Giới hạn khi chưa thể bổ sung dữ liệu

Nguồn: `knowledge/playbook/03_history.md`. Chunk ID tham chiếu: `6edade2f5a3f4b5d6dca548559041b7965e5e0d71e359353fc87a927bb41d902`.
Content SHA-256: `0feda220a16adc01a3ddbb4281bc76bba0c8cc324bfd81b59d71ba77d0af539b`.

```text
## Giới hạn khi chưa thể bổ sung dữ liệu

Nếu không nhận được lịch sử hoặc quyền truy cập, chuyên viên có thể ghi nhận
awaiting_info, chuyển cấp để được hướng dẫn hoặc kết thúc mô phỏng với kết quả
inconclusive theo thẩm quyền. Nêu rõ câu hỏi còn bỏ ngỏ và ảnh hưởng của chúng
đến kết luận. Thiếu dữ liệu không chứng minh giao dịch hợp lệ, cũng không chứng
minh gian lận. Giữ nguyên model score đã lưu và tách quyết định analyst khỏi nhãn
ground truth dùng đánh giá mô hình.
```

<a id="chunk-c30"></a>
### C30 — Cold start và lịch sử ít mẫu

Nguồn: `knowledge/playbook/03_history.md`. Chunk ID tham chiếu: `e429c1f43dfb11e1075508056f2883de33638bba60e8d69e95764aad6deefece`.
Content SHA-256: `5db63fa450d92b0969c5667211423d3d84ff41ff45ba907a59a3868e4d9ff113`.

```text
## Cold start và lịch sử ít mẫu

has_history bằng không nghĩa là chưa có giao dịch trước trong trạng thái hệ
thống dùng cho lần scoring. Nó không khẳng định khách hàng chưa từng giao dịch.
trans_num_per_card trong phiên bản hiện tại tính cả giao dịch đang xét; cần
phân biệt với số mẫu trước đó khi đọc thống kê. Với lịch sử ít, không mô tả
trung bình hay tỷ lệ là thói quen ổn định. Đề xuất bổ sung khoảng lịch sử phù
hợp với câu hỏi điều tra và kiểm tra nguồn ghép tài khoản ở hệ thống có quyền.
Nếu chưa bổ sung được, ghi giới hạn và tiếp tục xác minh bằng chứng độc lập;
không biến các giá trị mặc định thành chứng cứ hợp lệ hay gian lận.
```

<a id="chunk-c31"></a>
### C31 — Tần suất: khoảng cách thời gian và số đếm trong ngày

Nguồn: `knowledge/playbook/03_history.md`. Chunk ID tham chiếu: `15685497dbde27411ad1361a1d028647057f6b573e3dae82ab53c2ad9163b6e5`.
Content SHA-256: `9150a06b609ebbc2f842e3a7ba670e1a095555d51fb1ab35ac25e60d7c0a73d6`.

```text
## Tần suất: khoảng cách thời gian và số đếm trong ngày

time_since_last_min là khoảng thời gian so với giao dịch trước đã được hệ
thống ghi nhận; is_rapid_succession là cờ từ khoảng thời gian đó. trans_today
tính cả giao dịch hiện tại theo ngày nguồn. Không gọi số đếm này là tổng giao
dịch trong một cửa sổ thời gian khác. Đề xuất đối chiếu các mã tham chiếu,
thời điểm, số tiền và trạng thái nguồn để xác định có nhiều giao dịch riêng
biệt hay chỉ là thông điệp được gửi lại. Nếu evidence chỉ có thống kê, không
tự lập danh sách giao dịch hoặc nói đã phát hiện một chuỗi giao dịch cụ thể.
```

<a id="chunk-c32"></a>
### C32 — Tần suất: phân biệt retry, trùng dữ liệu và mua nhiều lần

Nguồn: `knowledge/playbook/03_history.md`. Chunk ID tham chiếu: `cd54baac65164aa844477c67489e9faf5eeb8e6465b75549db975b5cc4c042ee`.
Content SHA-256: `0e3099209cda61a21052d53f184284fd8f8d297f148f98139d9eb4451e08922b`.

```text
## Tần suất: phân biệt retry, trùng dữ liệu và mua nhiều lần

Retry truyền thông điệp của cùng giao dịch phải giữ nguyên định danh và nội
dung; không xem số lần giao thông điệp là số lần mua hàng. Các giao dịch có
định danh khác vẫn có thể cần đối soát với nguồn để biết có trùng nghiệp vụ
hay không. Ngược lại, hai lần mua giống số tiền chưa đủ để kết luận là bản sao.
Yêu cầu chứng từ và trạng thái xử lý được phép truy cập; ghi rõ điều kiện nào
sẽ ủng hộ từng giả thuyết. Không khẳng định tiền đã bị trừ nhiều lần khi
snapshot không có thông tin hạch toán hoặc xác nhận từ nguồn tương ứng.
```

<a id="chunk-c33"></a>
### C33 — Merchant và danh mục mới trong lịch sử quan sát

Nguồn: `knowledge/playbook/03_history.md`. Chunk ID tham chiếu: `6d88dd057c4f6462a359b2550f4abe9a92e024b416aeace0fc7ca2000e95797f`.
Content SHA-256: `2143c3738b8bc3e4ea623b9e588c9bf6015a868692c939267eb2f980f2698b8b`.

```text
## Merchant và danh mục mới trong lịch sử quan sát

merchant_first_use và category_first_use so sánh với tập merchant hoặc danh
mục từng xuất hiện trong trạng thái lịch sử, không phải danh sách merchant
rủi ro hay danh sách cấm. category_switch chỉ phản ánh thay đổi so với danh
mục của giao dịch trước; đổi danh mục là hành vi có thể bình thường. Đề xuất
đối chiếu chứng từ, loại hàng hóa hoặc dịch vụ nếu có, và cách token merchant
được tạo ở nguồn. Không suy ra merchant cụ thể từ tên category. Nếu token hóa
hoặc phạm vi lịch sử thay đổi, ghi giới hạn so sánh trước khi gọi merchant là mới.
```

<a id="chunk-c34"></a>
### C34 — Lịch sử có thể bị gián đoạn hoặc khác phạm vi

Nguồn: `knowledge/playbook/03_history.md`. Chunk ID tham chiếu: `1761044486ac030ea2087f3c1a161376b213c84b46b97418879db30991b32dcb`.
Content SHA-256: `3e1aee876fd74f71c5839e9490131c19bf23bee57fb294e13b5aac3f839e7693`.

```text
## Lịch sử có thể bị gián đoạn hoặc khác phạm vi

Trạng thái tài khoản có thể bắt đầu từ thời điểm hệ thống được khởi tạo hoặc
từ ranh giới split trong đánh giá offline. Không mặc định đó là toàn bộ lịch
sử khách hàng. Nếu model hoặc chính sách lịch sử thay đổi, đối chiếu phiên
bản trước khi so thống kê giữa hai lần chạy. Khi tài khoản có giao dịch đến
muộn hoặc không chấm được, kiểm tra khoảng trống dữ liệu ở luồng có thẩm quyền.
Không đưa giao dịch tương lai vào lịch sử của case để làm lời giải thích có
vẻ đầy đủ hơn. Dữ liệu bổ sung về sau phải giữ thời điểm và nguồn riêng.
```

<a id="chunk-c35"></a>
### C35 — 04_verification

Nguồn: `knowledge/playbook/04_verification.md`. Chunk ID tham chiếu: `8ebce3c8ae91c449f129814ea765da7fc88e1d2c7e24d771c022b12a6a8a52e2`.
Content SHA-256: `850933395d3af5683d17ac04f7345903aa31ccb295d9681d9e46ed81637493a0`.

```text
# Xác minh và phân loại bằng chứng

Phiên bản demo-v3. Tài liệu tự soạn. Quy trình này chỉ tạo checklist điều tra;
FraudTriage không liên hệ khách hàng hoặc tác động lên thanh toán thực tế.
```

<a id="chunk-c36"></a>
### C36 — Phân biệt tín hiệu với bằng chứng

Nguồn: `knowledge/playbook/04_verification.md`. Chunk ID tham chiếu: `85a8d1dc2292bf6852ef3424c0062ca94b83932f9afc93ad79ca50dd96dc4808`.
Content SHA-256: `86e75fdfab2a904b465631256198ee5a79500632b0c2df8a3e78dffe3d86aff1`.

```text
## Phân biệt tín hiệu với bằng chứng

Risk score, routing và các thuộc tính của giao dịch là cơ sở chọn hồ sơ để xem
xét. Bằng chứng xác nhận cần một nguồn có thể đối chiếu và phải được đánh giá
trong bối cảnh phù hợp. Một ghi chú của analyst là nhận định có người chịu trách
nhiệm, chưa tự động là nhãn thật. Một brief do LLM tạo là sản phẩm hỗ trợ đọc hồ
sơ, không trở thành nguồn xác nhận độc lập cho những thông tin nó vừa tổng hợp.
Không dùng brief này dẫn brief khác để tạo cảm giác có nhiều nguồn chứng minh.
```

<a id="chunk-c37"></a>
### C37 — Đối chiếu thông tin giao dịch

Nguồn: `knowledge/playbook/04_verification.md`. Chunk ID tham chiếu: `83f24c9e97aecd586b3ceb1d3d9ae78a1056277a411b5fec9b5688d0bb00562b`.
Content SHA-256: `8d6e4ef8f55306ad8b5adb2b74b54775fe581be5e3f7a25f251bcc6cbcc74100`.

```text
## Đối chiếu thông tin giao dịch

Nếu quy trình mô phỏng cho phép bổ sung thông tin merchant hoặc chứng từ, đối
chiếu số tiền, thời gian và mã tham chiếu ở nguồn đó với transaction đang xem.
Ghi lại nguồn và những khác biệt; không thay dữ liệu gốc mà không để dấu vết.
Một sai khác có thể do nguồn cập nhật muộn, quy ước thời gian hoặc lỗi nhập liệu.
Chỉ mô tả những nguyên nhân đó như giả thuyết đến khi có xác minh. Nếu không có
chứng từ, ghi rõ cần bổ sung thay vì nói đã đối chiếu thành công.
```

<a id="chunk-c38"></a>
### C38 — Xác minh khách hàng trong checklist

Nguồn: `knowledge/playbook/04_verification.md`. Chunk ID tham chiếu: `6f17d444a4e1a80e6c6059c69948f36adf139eaecd5dbc4407be1e5c40fff749`.
Content SHA-256: `8fdb977b3a3e69258affb6df25c009c5ba23f199c812c15e143eff845d2652cc`.

```text
## Xác minh khách hàng trong checklist

Khi cần hỏi người liên quan, bước đề xuất là sử dụng kênh được tổ chức cho phép
và ghi nhận ai xác minh, khi nào, nội dung nào đã được xác nhận. Không tự tạo tên,
số điện thoại, địa chỉ email hoặc câu trả lời của khách hàng. Không yêu cầu gửi
thông tin đăng nhập, mật khẩu hay mã xác thực vào hồ sơ. Trong phạm vi dự án,
mọi bước liên hệ chỉ là đề xuất cho chuyên viên; hệ thống không tự thực hiện.
Chưa có phản hồi thì brief phải giữ trạng thái chưa xác minh.
```

<a id="chunk-c39"></a>
### C39 — Ghi nhận bằng chứng mâu thuẫn

Nguồn: `knowledge/playbook/04_verification.md`. Chunk ID tham chiếu: `f0514b0d7011bae65598335d654c8e6764e00ddd2a3205f4092a5409c0b8e6c5`.
Content SHA-256: `48b7b8cc6a17ebaf19f279e520bf317504a9ef2230b03a9fffbcebbeedb7351e`.

```text
## Ghi nhận bằng chứng mâu thuẫn

Khi dữ liệu từ hai nguồn khác nhau, lưu cả nguồn và nội dung mâu thuẫn cần giải
quyết. Không loại bỏ phần bất lợi cho giả thuyết đang theo đuổi. Chuyên viên có
thể yêu cầu bổ sung hoặc chuyển lead xem xét, kèm lý do cụ thể. Mức ưu tiên của
case không thay thế việc kiểm tra độ tin cậy của nguồn. Nếu chưa phân giải được,
không ghi kết luận chắc chắn. Một checklist tốt cho biết bước nào giúp làm rõ
mâu thuẫn và loại thông tin nào vẫn cần chờ.
```

<a id="chunk-c40"></a>
### C40 — Quyền hạn và giới hạn đầu ra

Nguồn: `knowledge/playbook/04_verification.md`. Chunk ID tham chiếu: `d687e4b2cbab737cc9c5905b11cbcab2bdf4c0bb4f1fe29eb841586b9523f182`.
Content SHA-256: `003c9b4ed1bfe4f6e6c47a7fe41e7e122d27e9bde06d5cf9388c451730d6f980`.

```text
## Quyền hạn và giới hạn đầu ra

LLM không được khóa tài khoản, chặn giao dịch, hoàn tiền, sửa model score hoặc
đóng case. Tài liệu truy xuất chỉ hướng dẫn review trong mô phỏng và không tạo
ra thẩm quyền ngoài hệ thống. Khi analyst ghi nhận kết quả, cần lý do và audit;
nếu thiếu bằng chứng thì chọn kết quả phản ánh giới hạn đó theo workflow. Không
biến một yêu cầu chuyển cấp thành quyết định đã được lead chấp thuận.
```

<a id="chunk-c41"></a>
### C41 — Lập yêu cầu xác minh số tiền và chứng từ

Nguồn: `knowledge/playbook/04_verification.md`. Chunk ID tham chiếu: `463c74451f9b9d9571654c0f95e649f168702ced5e4eb63aa31e55ed8032ebcc`.
Content SHA-256: `e59a8d157e1d3042d3eb6f61baa99984e93452c0e7f369715d60a461c0acfbe7`.

```text
## Lập yêu cầu xác minh số tiền và chứng từ

Với nhóm số tiền, checklist cần nêu rõ đối chiếu transaction.amt với chứng từ
nguồn và thống kê lịch sử nào đang có. Yêu cầu làm rõ đơn vị tiền nếu chưa có;
không tự quy đổi hoặc gán loại tiền. Nếu phát hiện chênh lệch, ghi cả hai nguồn
và câu hỏi cần giải quyết. Tiêu chí hoàn tất bước đối chiếu là có nguồn, nội
dung đã kiểm tra và kết quả phù hợp hoặc sai khác; không phải việc cờ feature
đã bật. Khi chưa có chứng từ, viết bước yêu cầu bổ sung thay vì nói đã xác minh.
```

<a id="chunk-c42"></a>
### C42 — Lập yêu cầu đối soát giao dịch liên tiếp

Nguồn: `knowledge/playbook/04_verification.md`. Chunk ID tham chiếu: `707aa1e1543ad1ad56a9c851ca246768cabb76b95f01adbbece3733d68730d46`.
Content SHA-256: `f6d397a6dd28096407bd7e723c70a3308ba25031f74c087e161f7063c8e24896`.

```text
## Lập yêu cầu đối soát giao dịch liên tiếp

Với nhóm tần suất, đề xuất đối chiếu các giao dịch nguồn cùng tài khoản qua
cơ chế có quyền truy cập, mã tham chiếu và trạng thái xử lý. Mục đích là phân
biệt các lần mua riêng biệt, retry kỹ thuật và ghi nhận trùng nghiệp vụ. Nếu
chỉ có trans_today hoặc khoảng thời gian tổng hợp, nêu rõ chưa có bản ghi chi
tiết. Kết quả bước này cần ghi những giao dịch nào được xác minh là riêng biệt
và điểm nào còn chưa rõ. Không đề xuất hoàn tiền, hủy hoặc chặn thanh toán;
đó không phải quyền thực thi của hệ thống mô phỏng.
```

<a id="chunk-c43"></a>
### C43 — Lập yêu cầu xác minh thời điểm và vị trí

Nguồn: `knowledge/playbook/04_verification.md`. Chunk ID tham chiếu: `fb35845b38ef982ad342cb0e233381131fc1b7f6a96838b0c93ec31cbcc62754`.
Content SHA-256: `ee35b339d7a6e84141b28ad0a379565c087e6633aa5f0f2036ebbfa69d98021f`.

```text
## Lập yêu cầu xác minh thời điểm và vị trí

Với nhóm thời điểm hoặc địa lý, yêu cầu đối chiếu timestamp nguồn, quy ước
múi giờ và ý nghĩa tọa độ được cung cấp. Dữ liệu merchant có thể chỉ là tọa
độ đăng ký trong nguồn; không mặc định đó là nơi chủ thẻ có mặt. Nếu kiểm tra
giao dịch trực tuyến là cần thiết, đặt thành câu hỏi yêu cầu bổ sung phương
thức thực hiện; category không tự xác nhận thiết bị hay cách xác thực. Khi
nguồn chưa làm rõ, giữ mô tả ở mức khoảng cách hoặc thời điểm cần xem xét,
không nói có hành trình bất khả thi hay giao dịch xuyên biên giới đã xác nhận.
```

<a id="chunk-c44"></a>
### C44 — Lập yêu cầu xác minh merchant và danh mục

Nguồn: `knowledge/playbook/04_verification.md`. Chunk ID tham chiếu: `8349bd61670b9c9865cab16dac2b3232993e038520d50a354d6c7e7548bece41`.
Content SHA-256: `99829ed3475c7153c3f117c804744c221c8ffc62e7464a01d23897767aee6e9c`.

```text
## Lập yêu cầu xác minh merchant và danh mục

Với nhóm merchant hoặc danh mục, đối chiếu thông tin merchant và chứng từ qua
nguồn được phép, kiểm tra có khác cách mã hóa hay cách phân loại không. Không
yêu cầu LLM suy ra tên merchant từ token, category hoặc vị trí. Một merchant
chưa xuất hiện trong lịch sử hệ thống có thể là lựa chọn mua hàng hợp lệ;
điều này chỉ định hướng yêu cầu xác minh. Ghi nhận kết quả đối chiếu và thông
tin còn thiếu, không tự gán merchant vào nhóm lừa đảo hoặc suy ra khách hàng
đã bị phishing khi không có thông tin xác thực tương ứng.
```

<a id="chunk-c45"></a>
### C45 — Đánh giá phản hồi và thông tin mâu thuẫn

Nguồn: `knowledge/playbook/04_verification.md`. Chunk ID tham chiếu: `6e4c95ccf03d4864a919d6ad701c711c7c6cddf57938191d0eb5e0d5d8b25c12`.
Content SHA-256: `7b7c9621cecc3291b8e803d5686f3335abcf3af184afe835007ce870e070ef4a`.

```text
## Đánh giá phản hồi và thông tin mâu thuẫn

Một phản hồi xác nhận hoặc phủ nhận giao dịch cần được chuyên viên ghi nguồn,
thời điểm và phạm vi kiểm chứng qua kênh được phép. Không coi bất kỳ văn bản
nào có chữ xác nhận là bằng chứng đã được thẩm định. Khi phản hồi mâu thuẫn
với chứng từ, giữ cả hai và chỉ rõ câu hỏi chưa giải quyết. Nếu cần lead đánh
giá, đề xuất chuyển cấp với lý do cụ thể. Không để mức risk quyết định nguồn
nào đáng tin hơn. Nếu phản hồi chưa có trong evidence, LLM chỉ được đề xuất
thu thập và phải giữ giới hạn chưa xác minh trong brief.
```

<a id="chunk-c46"></a>
### C46 — 05_workflow

Nguồn: `knowledge/playbook/05_workflow.md`. Chunk ID tham chiếu: `953a547a31c14cdc10908d038378cf52f8c6c38567e63571113100266195a157`.
Content SHA-256: `a39eb9a4f9a68de20c999b54743d448c57391148c07afc753392fbcb0a544b9a`.

```text
# Nhận việc, chuyển cấp và ghi nhận quyết định

Phiên bản demo-v3. Tài liệu tự soạn theo API workflow FraudTriage. Áp dụng cho
Analyst và Risk Lead của môi trường mô phỏng.
```

<a id="chunk-c47"></a>
### C47 — Sắp xếp hàng đợi và nhận việc

Nguồn: `knowledge/playbook/05_workflow.md`. Chunk ID tham chiếu: `645f945c805857588eb963b43dca55cb57b514dd7bdb98303af2ac3412454e7f`.
Content SHA-256: `6cd3905b2ae209e9ea7e4177396e0d1a157708d08fbb4fd7630d1e6689752e0d`.

```text
## Sắp xếp hàng đợi và nhận việc

High được ưu tiên trước, tiếp theo là hồ sơ ngoại lệ chưa chấm điểm được và
Medium; trong cùng mức ưu tiên xem tuổi hồ sơ. Chuyên viên nhận việc trước khi
ghi chú hoặc thay trạng thái. Kiểm tra assignee để tránh hai người cùng xử lý
trùng. Nếu case đã thuộc người khác, cần thẩm quyền phù hợp để thay người phụ
trách. Việc nhìn thấy case trong dashboard không có nghĩa người xem đã nhận việc
hay đã xác minh dữ kiện. Audit ghi rõ thao tác thực hiện cùng người chịu trách nhiệm.
```

<a id="chunk-c48"></a>
### C48 — Ghi chú có thể kiểm tra lại

Nguồn: `knowledge/playbook/05_workflow.md`. Chunk ID tham chiếu: `366f81572dae85a1691300229cdd0491ba951c97f9db240a830a785cb542e724`.
Content SHA-256: `12857a65fb407105446b38fd56022304d138e58ed918b01b556c7c0ce84371ad`.

```text
## Ghi chú có thể kiểm tra lại

Một ghi chú hữu ích trình bày dữ kiện đã xem, nguồn, vấn đề còn thiếu và lý do
của bước tiếp theo. Tránh ghi những cụm từ chung chung như đã kiểm tra đầy đủ
khi không nêu được điều đã đối chiếu. Không sao chép toàn bộ brief vào ghi chú
rồi coi đó là bằng chứng bổ sung. Khi có thông tin ngoài evidence của LLM, ghi
rõ đó là dữ liệu bổ sung của analyst. Không đưa secrets hay thông tin nhận dạng
không cần thiết vào lý do thao tác.
```

<a id="chunk-c49"></a>
### C49 — Yêu cầu điều tra thêm

Nguồn: `knowledge/playbook/05_workflow.md`. Chunk ID tham chiếu: `1e2d4a9909e297e9aec522ac65779591a90943b237ab5c0d34dfcf3c9b51de23`.
Content SHA-256: `9093583a58ceff89d38a2aea7b2fe7ed4b9f6c996f5180e34060a3a4f1219fb0`.

```text
## Yêu cầu điều tra thêm

Chuyển awaiting_info khi cần thông tin để trả lời câu hỏi cụ thể. Lý do phải nêu
thông tin đang thiếu, mục đích sử dụng và nguồn dự kiến nếu biết. Không tự đặt
thời hạn pháp lý hay cam kết phản hồi khi dự án chưa có quy định đó. Hồ sơ vẫn
có thể được chuyên viên và lead theo dõi trong lúc chờ. Brief thất bại không đủ
để nói đã hoàn tất điều tra; có thể review thủ công bằng dữ liệu hiện có cùng
playbook và ghi nhận giới hạn.
```

<a id="chunk-c50"></a>
### C50 — Chuyển cấp cho lead

Nguồn: `knowledge/playbook/05_workflow.md`. Chunk ID tham chiếu: `1deed2b701b4c3d29e1ef249a0e52deec147d1faa371c871084c6d2ff103c29f`.
Content SHA-256: `ddb137bbc338dfb3927690e0bf21799a357b2667bbddfecde9916e0a63bae3e0`.

```text
## Chuyển cấp cho lead

Chuyển escalated khi cần thẩm quyền hoặc đánh giá vượt phạm vi analyst, gặp bằng
chứng mâu thuẫn chưa giải quyết, hoặc không xác định được bước tiếp theo trong
quy trình mô phỏng. Lý do cần đủ để lead biết câu hỏi cần quyết định. Không viết
rằng chuyển cấp xác nhận gian lận. Case đã escalated chỉ được lead đóng. Việc
chuyển cấp không thay score, routing hoặc bằng chứng đã lưu, và không tự tạo
thêm một case khác cho cùng giao dịch.
```

<a id="chunk-c51"></a>
### C51 — Kết thúc xử lý và giữ lịch sử

Nguồn: `knowledge/playbook/05_workflow.md`. Chunk ID tham chiếu: `d4e7a0421f93ed5d85894e7301263c582b2ea8a0d09baeed8673eb66c2773c52`.
Content SHA-256: `58f1afd300e853787a5d73838df99b3a9d1cd7c827a00c75afb24e6c278c44bb`.

```text
## Kết thúc xử lý và giữ lịch sử

Khi đóng case, chọn confirmed_fraud, legitimate hoặc inconclusive dựa trên đánh
giá có căn cứ của người có thẩm quyền và ghi lý do. Từ confirmed_fraud là nhãn
quyết định mô phỏng của analyst, không tự động là ground truth huấn luyện.
Không cho LLM chọn outcome. Case đóng không nhận thêm thao tác workflow thông
thường; brief đến muộn chỉ cập nhật phần hỗ trợ và không đổi quyết định analyst.
Mỗi thao tác gửi expected_version; gặp xung đột phải tải lại và đọc audit mới.
```

<a id="chunk-c52"></a>
### C52 — Chọn bước tiếp theo từ kết quả review

Nguồn: `knowledge/playbook/05_workflow.md`. Chunk ID tham chiếu: `ec5dcff48e5c6d4704a69632c77b117fcce9b968a9fe64dd872b45332a90573b`.
Content SHA-256: `d79a1cb9807bc227618f3485ed407c6cae1fd56f70e6779493dfd4926cc2e554`.

```text
## Chọn bước tiếp theo từ kết quả review

Nếu dữ liệu đầu vào chưa thể đối chiếu, ghi rõ sai khác cần xử lý trước khi
diễn giải tín hiệu. Nếu dữ liệu nhất quán nhưng thiếu chứng từ hoặc xác minh,
đề xuất yêu cầu bổ sung với mục đích cụ thể. Nếu có bằng chứng mâu thuẫn hoặc
cần thẩm quyền ngoài analyst, chuyển cấp kèm câu hỏi cho lead. Không áp dụng
một đường xử lý tự động chỉ vì nhóm số tiền hoặc địa lý được chọn. Lựa chọn
workflow là quyết định của người có thẩm quyền; brief chỉ mô tả các bước có
điều kiện và giữ các điểm chưa biết.
```

<a id="chunk-c53"></a>
### C53 — Ghi kết quả chưa đủ căn cứ

Nguồn: `knowledge/playbook/05_workflow.md`. Chunk ID tham chiếu: `b48fcdaf3eea4433b6c088454a7500b063e0f8eabcdff997dddb3bf0228104ad`.
Content SHA-256: `a7db231ccc088243aae076660ab9d42737413ce245bfed2fe6172b316161030e`.

```text
## Ghi kết quả chưa đủ căn cứ

Inconclusive phản ánh chưa có đủ căn cứ để kết luận trong phạm vi review đã
thực hiện. Lý do cần chỉ ra thông tin còn thiếu, những bước đã làm và ảnh
hưởng của khoảng trống đó. Không viết legitimate chỉ vì không thu thập thêm
được dữ liệu, cũng không viết confirmed_fraud chỉ vì nhiều tín hiệu cùng bật.
Các outcome của analyst phục vụ workflow mô phỏng và chưa tự động là nhãn
đúng để train lại. Việc sử dụng quyết định này cho đánh giá hoặc huấn luyện
cần quy trình thẩm định nhãn riêng, không do LLM quyết định.
```

<a id="chunk-c54"></a>
### C54 — Review thủ công khi Copilot không hỗ trợ được

Nguồn: `knowledge/playbook/05_workflow.md`. Chunk ID tham chiếu: `d7c697138abc6d5930c11913f9a216a87b0268d59e9dacc45817cb7c4cc14cd9`.
Content SHA-256: `594b3884eff8ed2035168b11ec8f44b409a7a17b3d59feeff34841d53637c5fc`.

```text
## Review thủ công khi Copilot không hỗ trợ được

Khi brief lỗi hoặc nguồn chưa liên quan, chuyên viên có thể đọc snapshot và
playbook để xử lý case theo quyền hiện có. Ghi rõ không dùng được brief và
những bước review đã thực hiện; lỗi provider không phải bằng chứng về giao
dịch. Nếu yêu cầu tạo lại, giữ dấu vết lần yêu cầu và không thay quyết định
analyst bằng kết quả sinh sau. Brief đến muộn cần được hiểu theo snapshot
đã sử dụng, không mặc nhiên phản ánh bằng chứng analyst vừa bổ sung. Không
đánh dấu hoàn thành một bước điều tra chỉ vì worker tạo brief thành công.
```

<a id="chunk-c55"></a>
### C55 — 06_brief

Nguồn: `knowledge/playbook/06_brief.md`. Chunk ID tham chiếu: `85131da8af97da46016f41fa7f5fe87c188e6fa946cb1cdc61163455477bd61e`.
Content SHA-256: `d354043a5ce1be73558a7cff69be3d2417fed34cb938acc0265a5eb0456e6977`.

```text
# Soạn Case Brief và kiểm tra chất lượng

Phiên bản demo-v3. Tài liệu tự soạn cho worker copilot và chuyên viên kiểm tra
đầu ra. Brief hỗ trợ đọc hồ sơ và không thay thế quyết định của con người.
```

<a id="chunk-c56"></a>
### C56 — Nội dung tối thiểu của brief

Nguồn: `knowledge/playbook/06_brief.md`. Chunk ID tham chiếu: `7f11eb32a3b2900accd1b8167d8e1275138376950af9ad9e85864630bd701f67`.
Content SHA-256: `73db6e088bb1a550849f595ff1589452fb8a4a080e6d6d194feb3fdfbb3cff7c`.

```text
## Nội dung tối thiểu của brief

Brief cần có tóm tắt giao dịch, quan sát dựa trên evidence, checklist hành động
cần thực hiện và các giới hạn thông tin. Số tiền, danh mục, thời điểm, score,
routing cùng model version phải lấy từ snapshot của lần tạo brief. Không ghép
thông tin của một hồ sơ khác chỉ vì nó có cùng category. Không tự bổ sung tiền
tệ, tên khách hàng, merchant, thiết bị, số giao dịch ngoài snapshot hoặc kết quả xác minh.
Nếu một trường không có, nêu thiếu dữ liệu và chỉ đề xuất bước kiểm tra phù hợp.
```

<a id="chunk-c57"></a>
### C57 — Tạo checklist có hành động rõ ràng

Nguồn: `knowledge/playbook/06_brief.md`. Chunk ID tham chiếu: `77fcff81e6d169767bd1135ba1912976ac415a6505da7f1601b06743617448ca`.
Content SHA-256: `2cfe3a20d48b1543ecbe0efff05e51ddd95d583247b810ce2d27eaae7ed2909b`.

```text
## Tạo checklist có hành động rõ ràng

Mỗi mục bắt đầu bằng việc có thể thực hiện như đối chiếu, kiểm tra, yêu cầu bổ
sung, ghi nhận hoặc chuyển cấp theo thẩm quyền. Nêu mục đích của bước đó và dữ
liệu cần có. Tránh các câu giả dạng hành động nhưng thực chất kết luận như xác
nhận đây là giao dịch gian lận chỉ từ score. Phân biệt cần đối chiếu lịch sử
với đã thấy lịch sử bất thường. Khi evidence thiếu lịch sử và xác minh khách
hàng, checklist cần phản ánh hai giới hạn này mà không tạo thêm bằng chứng.
```

<a id="chunk-c58"></a>
### C58 — Trích dẫn quy trình

Nguồn: `knowledge/playbook/06_brief.md`. Chunk ID tham chiếu: `bde118a117f13c5d9dd6a295f3c14126294c4c4f838b09ff9438f51a60398458`.
Content SHA-256: `571999ea8a60893ee4ad3e7bf07f0a74548ead40d934f1057fb600e3312d0e5b`.

```text
## Trích dẫn quy trình

Mỗi hướng dẫn điều tra phải dẫn document ID và chunk ID từ bộ tài liệu thực sự
đã truy xuất trong lần tạo brief. Chỉ dẫn nguồn chung chung hoặc dẫn một chunk
không có trong snapshot đều không đủ để tái kiểm tra. Nguồn hỗ trợ hướng dẫn
phải chứa nội dung phù hợp với hành động; có ID hợp lệ chưa chứng minh nội dung
được hỗ trợ. Chuyên viên cần đọc đoạn trích trước khi dựa vào nó. Không dùng
tài liệu quy trình để chứng minh một dữ kiện riêng của giao dịch đang điều tra.
```

<a id="chunk-c59"></a>
### C59 — Thông tin chưa đủ và lỗi dịch vụ

Nguồn: `knowledge/playbook/06_brief.md`. Chunk ID tham chiếu: `52d31ccd0c8e75301add0df65dd0355c921244d23334fb5f7f8dc47e09e7c1ed`.
Content SHA-256: `2928f82e9f804d4c897647a9fd5ed2dec77dc1033c0d7711fa3663d64b104344`.

```text
## Thông tin chưa đủ và lỗi dịch vụ

Khi thiếu căn cứ để kết luận, ghi rõ điều chưa biết và bước nào có thể giúp bổ
sung. Nếu OpenAI timeout, hết quota hoặc trả cấu trúc không hợp lệ, hệ thống có
thể retry có giới hạn rồi ghi brief failed. Scoring và case review vẫn tiếp tục.
Không thay một brief lỗi bằng văn bản giả giống kết quả thành công. Một hồ sơ
không có brief vẫn phải truy vấn được dữ liệu gốc, score và audit để chuyên viên
làm việc. Việc tạo lại cần có dấu vết và không ghi đè quyết định của analyst.
```

<a id="chunk-c60"></a>
### C60 — Rubric đánh giá thủ công

Nguồn: `knowledge/playbook/06_brief.md`. Chunk ID tham chiếu: `2fe0e03baea2fcb0048ec5e6cca1af5b491f5de39a6286e2f159bc0a25f02558`.
Content SHA-256: `73a37dc2c0593a5b0133ebf935619b1a22558d4c524c1f16aeb3135ecc047c18`.

```text
## Rubric đánh giá thủ công

Người review kiểm tra riêng tính đúng số liệu, mức đầy đủ của giới hạn, độ liên
quan của checklist, khả năng đọc lại trích dẫn và việc tránh kết luận vượt dữ
kiện. Đầu ra JSON đúng schema chỉ vượt qua kiểm tra cấu trúc. Cần kiểm tra cả
brief ở case High, Medium và unscored, cùng các trường hợp không có lịch sử hoặc
tài liệu không liên quan. Lưu nhận xét và ví dụ thất bại để cải thiện prompt;
không tuyên bố chất lượng cao chỉ vì một lần gọi model đã trả lời thành công.
```

<a id="chunk-c61"></a>
### C61 — Viết quan sát từ feature và topic được chọn

Nguồn: `knowledge/playbook/06_brief.md`. Chunk ID tham chiếu: `885637454549de828f374ea614c84d6a7c1128c864b3d774b5a85a11fe9a7a34`.
Content SHA-256: `3219009f42bbae201ed665d7729fd615383cd4a08ff3fb8e36f1ea7b63d42900`.

```text
## Viết quan sát từ feature và topic được chọn

Mỗi quan sát cần trỏ đến evidence_paths hỗ trợ đúng nội dung câu. Nhóm amount,
frequency, time, geography hoặc merchant_category chỉ xác định chủ đề nên
kiểm tra, không phải kết quả điều tra. Nếu chưa tính attribution, không dùng
nhóm này để nói nguyên nhân model chấm điểm cao. Khi có feature lịch sử,
chỉ mô tả trong phạm vi thống kê được cung cấp; không dựng danh sách giao
dịch gốc. Các giới hạn về lịch sử và xác minh phải phản ánh case thực tế,
không sao chép một câu thiếu lịch sử cho mọi hồ sơ.
```

<a id="chunk-c62"></a>
### C62 — Checklist khi case có nhiều chủ đề

Nguồn: `knowledge/playbook/06_brief.md`. Chunk ID tham chiếu: `06cc6cadde5d9db588614359c944d5cda81ab650d7c764df876304422f14dd64`.
Content SHA-256: `a7c7c74a7b09d202164e246a1d0020b8a9ad5ec127abb8caf421cde223131a4c`.

```text
## Checklist khi case có nhiều chủ đề

Gộp các bước giống mục đích và nguồn, như yêu cầu cùng một chứng từ cho nhóm
số tiền và merchant, để tránh lặp. Giữ các bước riêng khi chúng trả lời câu
hỏi khác nhau, như kiểm tra retry và kiểm tra ý nghĩa tọa độ. Không bỏ bước
xác minh chỉ vì một nhóm không nằm trong giới hạn nhóm được truy xuất. Khi
nguồn chưa hỗ trợ bước cần thiết, nêu giới hạn thay vì gắn citation gần nghĩa
cho đủ. Checklist phải thể hiện dữ liệu cần có, mục đích và điều kiện chuyển
cấp; không biến nó thành danh sách kết luận hoặc thao tác tài chính.
```

<a id="chunk-c63"></a>
### C63 — Phân biệt nguồn quy trình với dữ kiện của case

Nguồn: `knowledge/playbook/06_brief.md`. Chunk ID tham chiếu: `626070c06e3dd43d3670eaf6e8b77c0948fc140ba0fb6f4c96b4e52811a1c3b7`.
Content SHA-256: `7d1c12122a3c9323a0b7bdc2b40dc8dab470998edef1dca5c7e82f9d82106b5f`.

```text
## Phân biệt nguồn quy trình với dữ kiện của case

Một đoạn playbook giải thích cách kiểm tra giao dịch ban đêm không chứng minh
case đang xét xảy ra ban đêm. Dữ kiện đó phải đến từ evidence. Ngược lại,
feature is_night không thay cho nguồn hướng dẫn quy trình. Khi một câu vừa
mô tả dữ kiện vừa đề xuất bước làm, kiểm tra riêng hai phần. Tài liệu tham
khảo, tình huống giả định hoặc brief khác không được dùng để lấp trường thiếu
của case. Không sao chép số liệu, merchant hay kết quả xác minh từ ví dụ vào
nhận định. Chỉ cite các chunk thực sự được đưa vào lần tạo brief đó.
```

<a id="chunk-c64"></a>
### C64 — Rà soát thiếu sót và kiểm soát thiên lệch kết luận

Nguồn: `knowledge/playbook/06_brief.md`. Chunk ID tham chiếu: `f9c00d8df3e3c41fc6109b417d751cb8fca006277b9407062df82dbb8f0f69b0`.
Content SHA-256: `6a64a3fd9c80d38fc2183817ed3b46a2ec630e95c4e65a246cd2040ef65d8cb5`.

```text
## Rà soát thiếu sót và kiểm soát thiên lệch kết luận

Người chấm cần kiểm tra cả nhận định thiếu căn cứ lẫn bước cần thiết bị bỏ
sót. Brief ngắn, không nói sai nhưng thiếu các bước xác minh vẫn chưa đủ hữu
ích. Tìm các khả năng giải thích thay thế đã được giữ ở mức giả thuyết, thay
vì chỉ tìm chi tiết ủng hộ gian lận. Đọc lại giới hạn về lịch sử ít mẫu, dữ
liệu vị trí và thời gian nguồn. Đánh dấu riêng citation tồn tại nhưng không
hỗ trợ nội dung. Lưu lỗi cụ thể với evidence và đoạn nguồn đối chiếu; không
gọi bộ ví dụ hoặc đầu ra do LLM tự tạo là gold đã được kiểm chứng.
```
