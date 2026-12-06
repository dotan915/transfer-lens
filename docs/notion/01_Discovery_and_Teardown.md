# Discovery và phân tích PaySim

[Về portfolio](00_Executive_Summary.md)

## Cờ mặc định PaySim chỉ nhận ra 16 trong 8.213 ca gian lận

PaySim gồm **6.362.620 giao dịch mô phỏng**. Phân tích định tuyến tập trung vào **2.770.409** giao dịch TRANSFER và CASH_OUT. Cờ mặc định trên toàn tập bỏ sót **8.197 ca** đã gắn nhãn gian lận. Dự án dùng khoảng trống này để đặt câu hỏi về điều kiện can thiệp. [Tập dữ liệu PaySim](https://www.kaggle.com/datasets/ealaxi/paysim1)

| Cách đánh giá | Điều quan sát trên dữ liệu giả lập |
| --- | --- |
| Cờ mặc định PaySim | Recall 16/8.213 (0,19%), bỏ sót 8.197. |
| Ngưỡng MEDIUM trên tập test theo thời gian | 13,10% giao dịch TRANSFER/CASH_OUT được định tuyến, recall 75,25%, FPR 12,62%. |
| Ngưỡng HIGH trên cùng phạm vi | 1,90% vượt ngưỡng, recall 49,32%, FPR 1,53%. |

Để hạn chế rò rỉ nhãn, mô hình loại bốn trường số dư `oldbalanceOrg`, `newbalanceOrig`, `oldbalanceDest` và `newbalanceDest`. Mô hình dùng loại giao dịch, số tiền và giờ mô phỏng. Mốc thời gian ngăn thông tin từ tập test ảnh hưởng việc chọn ngưỡng trên validation.

![Gian lận theo loại giao dịch trong PaySim.](../../outputs/eda/01_fraud_by_type.png)

![Quy tắc mặc định nhận ra 16 trong 8.213 ca gian lận.](../../outputs/eda/02_static_rule_gap.png)

![Phân bố theo số tiền và thời điểm giao dịch.](../../outputs/eda/03_amount_and_hour_patterns.png)

![Đường đánh đổi giữa recall, FPR và tỷ lệ định tuyến.](../../outputs/eda/04_tier1_tradeoff_curve.png)

## ATO và APP cần tín hiệu khác nhau ở thời điểm xác nhận

<callout icon="🧭" color="blue_bg">
**ATO** gợi ý khả năng tài khoản bị chiếm quyền. Thiết bị mới, nhịp giao dịch và xác thực tăng cường là các tín hiệu cần xem xét. **APP** xảy ra khi chính người gửi bị dụ chấp thuận khoản chuyển, vì vậy cần đọc ngữ cảnh yêu cầu và cho người dùng cách xác minh độc lập.

PaySim hỗ trợ mô phỏng tín hiệu giao dịch. Nhóm tiếng Việt giả lập hỗ trợ đánh giá khả năng đọc ngữ cảnh APP. Sinh trắc học, CoP và các danh sách SIMO/A05 trong demo đều là mô phỏng.
</callout>

### Bốn nguồn tham chiếu cho quyết định thiết kế

- [Cổng Thông tin điện tử Chính phủ · Hướng dẫn triển khai QĐ 2345](https://xaydungchinhsach.chinhphu.vn/ngan-hang-nha-nuoc-ho-tro-xu-ly-vuong-mac-trong-su-dung-xac-thuc-bang-sinh-trac-hoc-tu-1-7-119240626190753292.htm)
- [Bảo hiểm Tiền gửi Việt Nam · SIMO và thông tin từ Bộ Công an](https://div.gov.vn/ngan-ngua-gian-lan-trong-mo-va-su-dung-tai-khoan-thanh-toan)
- [Payment Systems Regulator · APP scam reimbursement](https://www.psr.org.uk/information-for-consumers/app-fraud-reimbursement-protections/)
- [Stripe · Radar Risk Settings](https://docs.stripe.com/radar/risk-settings)

Stripe Radar là tham chiếu cho cách phân biệt quy tắc, yêu cầu rà soát và quyết định chặn. Nguồn PSR mô tả APP trong bối cảnh UK. Phạm vi pháp lý của demo là minh họa luồng sản phẩm.

## Người gửi cần cách xác minh, Risk Ops cần dấu vết sau quyết định

| Thời điểm | Người gửi | Risk Ops |
| --- | --- | --- |
| Trước khi chuyển | Nhận lời yêu cầu chuyển tiền, đọc số tiền và người nhận. | Chờ tín hiệu giao dịch hoặc báo cáo từ người dùng. |
| Xuất hiện cảnh báo | Cân nhắc dừng hoặc xác minh qua kênh đáng tin cậy. | Kiểm tra lý do, bằng chứng và lịch sử ca. |
| Sau khi quyết định | Tiếp tục, hủy hoặc ghi phản hồi. | Ghi quyết định và cập nhật Watchlist khi có thẩm quyền. |

**Problem statement.** Người dùng ví đang ở bước xác nhận cần hiểu dấu hiệu nào đáng nghi và phải xác minh điều gì, vì áp lực thời gian có thể khiến họ chuyển tiền trước khi kiểm tra lại người nhận. Risk Ops cần bằng chứng có thể đối chiếu để áp dụng cùng một chính sách nhất quán ở các lần chuyển sau.

<toggle heading="h3" color="gray_bg">
Năm câu hỏi để truy đến nguyên nhân

1. Vì sao người dùng tiếp tục? Họ thiếu dấu hiệu cụ thể ngay tại điểm xác nhận.
2. Vì sao dấu hiệu khó thuyết phục? Cảnh báo chung ít phản ánh nội dung yêu cầu chuyển tiền.
3. Vì sao thiếu ngữ cảnh? Chi phí và thời gian khiến phân tích mọi giao dịch kém khả thi.
4. Vì sao quyết định khó khép vòng? Bằng chứng, phản hồi và trạng thái tài khoản có thể nằm ở các bước rời nhau.
5. Vì sao tín hiệu khó cải tiến? Kết quả rà soát cần quay về Watchlist và tập kiểm thử.
</toggle>

## Tài liệu và số liệu từ các bản trước

## Master v2 · Từ tín hiệu giao dịch đến hành vi can thiệp

Tách hai tình huống trong hành trình. Với dấu hiệu chiếm quyền, tín hiệu đến từ thiết bị, nhịp giao dịch, số tiền hoặc lệch thông tin người nhận. Với APP scam, người gửi tự thao tác dưới tác động của một lời dụ. Nội dung tin nhắn và bằng chứng trích xuất làm rõ phần ngữ cảnh mà dữ liệu giao dịch một mình khó thể hiện.

| Quyết định trải nghiệm | Triển khai mô phỏng |
| --- | --- |
| Tăng xác thực tại điểm chuyển tiền | Thử ngưỡng số tiền, tổng ngày và thiết bị mới. |
| Cho người gửi cơ hội sửa sai người nhận | Phân biệt khớp, lệch một phần và không khớp theo cách tiếp cận CoP. |
| Phân biệt cảnh báo và chặn cứng | SIMO kích hoạt tín hiệu cảnh báo. A05 giả lập và chặn nội bộ đã duyệt kích hoạt trạng thái chặn. |
| Khép vòng xử lý với Risk Ops | Hai vai trò duyệt, lịch sử thay đổi, và mã bàn giao mô phỏng. |

PaySim hỗ trợ chọn ngưỡng cho mô phỏng hành vi. Bộ tiếng Việt bổ sung các tình huống đối chiếu tên, giao dịch lặp, APP và danh sách. Hai bộ phục vụ câu hỏi nghiên cứu khác nhau. [Bảo hiểm Tiền gửi Việt Nam về xác thực giao dịch số](https://www.div.gov.vn/gia-tang-bao-mat-va-an-toan-cho-khach-hang-su-dung-dich-vu-ngan-hang-so), [PSR về Confirmation of Payee](https://www.psr.org.uk/our-work/app-scams/confirmation-of-payee/) · [Bảo hiểm Tiền gửi Việt Nam về chia sẻ thông tin qua SIMO](https://div.gov.vn/mua-ban-cho-thue-cho-muon-tai-khoan-thanh-toan-canh-bao-rui-ro-va-che-tai-xu-ly) · [Bộ Công an về kịch bản lừa đảo trên không gian mạng](https://www.mps.gov.vn/bai-viet/nang-cao-canh-giac-truoc-25-kich-ban-lua-dao-tren-khong-gian-mang-nam-2026-1788865614)

## Câu hỏi sản phẩm

Người gửi cần đủ thông tin để dừng hoặc xác minh đúng lúc. Risk Ops cần các tín hiệu có thể đối chiếu để ưu tiên ca cần xử lý. Một cảnh báo chung chung làm tăng thời gian xác minh và có thể làm gián đoạn giao dịch hợp lệ.

## Hành trình hiện tại cần kiểm chứng

| Người dùng ví | Risk Ops |
| --- | --- |
| Nhận yêu cầu chuyển tiền qua một kênh bên ngoài và chuẩn bị giao dịch. | Nhận cảnh báo định lượng hoặc báo cáo từ người dùng. |
| Tự đánh giá người nhận, lý do và độ tin cậy của bên yêu cầu. | Thu thập bằng chứng, đối chiếu tài khoản và xếp ưu tiên hồ sơ. |
| Quyết định dừng, xác minh qua kênh chính thức hoặc tiếp tục. | Ghi quyết định và cập nhật tín hiệu dùng cho các giao dịch sau. |

## 5 Whys

1. Vì sao người dùng có thể tiếp tục? Họ thiếu một lý do rõ ràng để dừng tại bước xác nhận.
2. Vì sao cảnh báo khó thuyết phục? Tín hiệu hành vi chưa giải thích được nội dung yêu cầu chuyển tiền.
3. Vì sao ngữ cảnh chưa được phân tích đầy đủ? Chi phí và thời gian phản hồi hạn chế việc phân tích sâu toàn bộ lưu lượng.
4. Vì sao Risk Ops khó khép vòng xử lý? Bằng chứng từ giao dịch, tin nhắn và phản hồi người dùng có thể nằm rời rạc.
5. Vì sao tín hiệu khó cải thiện? Quyết định đã xác minh cần quay lại Watchlist và bộ đánh giá để đo tác động.

## Phân tích dữ liệu

PaySim cung cấp 6.362.620 giao dịch mô phỏng, trong đó 2.770.409 thuộc TRANSFER hoặc CASH_OUT. Cờ mặc định ghi nhận 16/8.213 ca gian lận. Mô hình loại bốn trường số dư để hạn chế rò rỉ nhãn, chia dữ liệu theo thời gian và chọn ngưỡng trên validation. [Nguồn PaySim](https://www.kaggle.com/datasets/ealaxi/paysim1) · [Báo cáo EDA](../../outputs/eda/eda_summary.json)

![Gian lận theo loại giao dịch](../../outputs/eda/01_fraud_by_type.png)

![Khoảng trống của quy tắc mặc định](../../outputs/eda/02_static_rule_gap.png)

![Phân bố theo số tiền và giờ](../../outputs/eda/03_amount_and_hour_patterns.png)

![Đường đánh đổi của Tầng 1](../../outputs/eda/04_tier1_tradeoff_curve.png)

| Ngưỡng | Điểm Tầng 1 | Tỷ lệ vượt ngưỡng trên tập test | Recall | False Positive Rate |
| --- | ---: | ---: | ---: | ---: |
| MEDIUM | 53,5464 | 13,10% | 75,25% | 12,62% |
| HIGH | 89,0729 | 1,90% | 49,32% | 1,53% |

## So sánh ví/ngân hàng
