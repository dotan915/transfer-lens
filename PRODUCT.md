# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

## Users

Người dùng ví điện tử tại Việt Nam muốn kiểm tra tin nhắn hoặc người nhận trước khi chuyển tiền. Chuyên viên Risk Ops cần đọc bằng chứng, rà soát hồ sơ và cập nhật Watchlist. Người đánh giá dự án cần tái hiện cùng luồng và đọc kết quả đo.

## Product Purpose

Giúp người dùng dừng và xác minh khi một giao dịch có dấu hiệu đáng ngờ. Risk Ops tiếp nhận hồ sơ rủi ro cao, ghi quyết định và trả tín hiệu Watchlist về các lần chuyển tiếp theo.

## Positioning

Tầng 1 chấm điểm giao dịch và đối chiếu Watchlist. Chuyển tiền mặc định dùng bộ phân loại văn bản cục bộ và truy xuất kho mẫu. Hybrid và Scam Checker dùng Cloud trên dữ liệu đã che, kiểm tra trích dẫn với bản đã che và giữ quyết định Tầng 1 khi phân tích Cloud gặp lỗi.

## Operating Context

Demo cục bộ bằng tiếng Việt, dùng khoản chuyển và tài khoản giả lập. Ba khu vực phục vụ ba nhiệm vụ gồm mô phỏng người dùng, xử lý hồ sơ và đọc dữ liệu đánh giá. Phạm vi mô hình PaySim tập trung vào TRANSFER và CASH_OUT.

## Capabilities and Constraints

- Luồng chuyển tiền có mức LOW, MEDIUM và HIGH. Chặn cứng áp dụng khi khớp danh sách mô phỏng hoặc quyết định Maker–Checker đã duyệt. Scam Checker có thể trả UNCERTAIN khi thiếu dữ kiện.
- Hành động chuyển tiền là mô phỏng. Mô hình PaySim dùng dữ liệu giả lập và cần hiệu chỉnh trước khi áp dụng cho giao dịch thật.
- Tài khoản nhận được giữ trong dữ liệu demo để đối chiếu Watchlist. API LLM nhận nội dung tin nhắn đã che.
- Nhãn và giải thích cho người dùng viết tiếng Việt. Giao diện gọi Watchlist là danh sách theo dõi và viết PII thành thông tin cá nhân.

## Evidence on Hand

- `outputs/eda/eda_summary.json` và bốn biểu đồ PaySim.
- `outputs/eval/historical/baseline_prompt_report.json`, `refined_prompt_report.json` và `unit_economics.json` từ các lượt đánh giá có theo dõi.
- `data/golden_test_set.csv` gồm 80 ca đã được rà soát.
- `data/transfer_scenarios.csv` gồm 100 ca giả lập. Báo cáo đánh giá nằm trong `outputs/eval`.

## Product Principles

1. Đưa hành động an toàn nhất lên vị trí dễ thấy khi xuất hiện cảnh báo.
2. Gắn quyết định với tín hiệu hoặc bằng chứng người dùng có thể kiểm tra.
3. Giữ rõ nguồn của từng số liệu và khoảng trống dữ liệu.
4. Tách trạng thái mô phỏng khỏi kết quả đo và xử lý nhất quán khi API gặp lỗi.

## Accessibility & Inclusion

Điều hướng bằng bàn phím, nhãn trường rõ ràng, thông báo trạng thái có văn bản, bố cục đáp ứng từ 390 px và màu ngữ nghĩa đi cùng nhãn.
