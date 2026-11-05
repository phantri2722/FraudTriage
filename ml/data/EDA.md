# EXPLORATORY DATA ANALYSIS

## 1. Tổng quan
| | **Train** | **Test**|
| --- | --- | --- |
| **Rows** | 1296675 | 555719 |
| **Columns** | 23 | 23 |
| **missing_cells** | 0 | 0 |
| **rows_with_missing_values**| 0 | 0 |
| **duplicate_rows** | 0 | 0 |
| **is_fraud** | 7506 | 2145


## 2. Loại giao dịch và số tiền giao dịch

Các loại giao dịch có tỉ lệ lừa đảo cao:
- shopping_net: 1.7561%
- misc_net: 1.4458%
- grocery_pos: 1.4098%
- shopping_pos: 0.7225%


`amt` cần phải đi cùng với `category` để đánh giá một giao dịch có fraud hay không. Theo dõi số tiền trong các giao dịch lừa đảo, không phải bất cứ `category` nào `amt` cũng có mean lớn hơn các giao dịch hợp pháp.

Ví dụ như:
- shopping_net có legitimate median = $8.30 và fraud median = $995.57 (fraud amt > legitimate amt)
- Nhưng gas_transport lại có có legitimate median = $62.93 và fraud median = $10.64 (fraud amt < legitimate amt)

**Phân tích chi tiết**:

| **category** | **amt_band** | **trans** | **fraud_trans** | **fraud_rate_pct** | **share_of_all_fraud_trans** | 
| --- | --- | --- | --- | --- | --- |
| grocery_pos | 250-500 | 1924 | 1739 | 90.385 | 23.168 |
| mis_net | 500-1000 | 2091 | 902 | 43.137 | 12.017 |
| shopping_net | 500-1000 | 2787 | 888 | 31.862 | 11.831 |
| | 1000+ | 1646 | 825 | 50.122 | 10.991 |
| shopping-pos | 500-1000 | 3005 | 732 | 24.359 | 9.752 |
| gas_transport | 10-25 | 495 | 371 | 74.949 | 4.943 |
| | 0-10 | 247 | 247 | 100.0 | 3.291 |
| entertainment | 500-1000 | 193 | 113 | 58.549 | 1.505 |


--> Nên sử dụng threshold cho các category khác nhau

**Chi tiết xem trong eda.ipynb**

## 3. Thời điểm giao dịch

84.8% các giao dịch lừa đảo diễn ra trong khoảng 22:00 đến trước 04:00

Tuy nhiên, chỉ cố khoảng 2.09% các giao dịch diễn ra trong khoảng thời gian đó được xác định là giao dịch lừa đảo.

-> Tỉ lệ các giao dịch lừa đảo rơi vào ban đêm nhiều hơn chứ không phải cứ giao dịch vào ban đêm là giao dịch lừa đảo

## 4. Loại giao dịch và thời điểm giao dịch
Đối với loại giao dịch `shopping_net`, tỉ lệ lừa đảo xấp xỉ 13.31% vào khoảng 22:00-22:59 và 11.05% vào khoảng 23:00-23:59.

Đối với loại giao dịch `grocery_pos`, tỉ lệ lừa đảo xấp xỉ 44% vào khoảng 22:00-23:59

Đây là 2 loại giao dịch có tỉ lệ lừa đảo cao nhất trong khung giờ ban đêm. Những loại giao dịch khác, một là không có vào khung giờ này, hai là tỉ lệ lừa đảo vẫn thấp nên chưa thể coi `giao dịch ban đêm` là một pattern đáng tin cậy được.

## 5. Số tiền giao dịch, Loại giao dịch và Thời điểm giao dịch
Khi áp dụng pattern quá kĩ (sử dụng cả 3 feature `amt`, `category`,`trans_date_trans_time`) tuy số lượng giao dịch legitimate giảm xuống (2149) nhưng số lượng giao dịch fraud cũng giảm (258).

--> Nên cân nhắc tradeoff giữa các pattern

## 4. Lịch sử giao dịch
Có thể sử dụng `cc_num` (Số thẻ) để theo dõi lịch sử giao dịch của chủ thẻ để xác định giao dịch lừa đảo

## 5. Địa điểm giao dịch
Hiện tại, khoảng cách từ địa điểm giao dịch đến nơi ở của chủ thẻ không đánh giá được giao dịch có lừa đảo hay không.

Cụ thể legitimate median distance = 78.23km và fraud median distance = 77.93km (không có sự chênh lệch đáng kể)

## 6. unix_time and trans_date_trans_time
Cả tập train và test đều có `trans_date_trans_time` = `unix_time` + 7 (tức là chênh nhau 7 năm).

Tuy nhiên chỉ có `trans_date` là thay đổi còn `trans_time` vẫn giữ nguyên.

Về lịch sử giao dịch, lịch sử giao dịch khi sử dụng 2 cột thì sẽ khác nhau một chút -> Có thể chỉ sử dụng cột `trans_date_trans_time` cho việc huấn luyện và bỏ cột `unix_time` ra khỏi input.