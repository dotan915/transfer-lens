# Kiểm thử Web App Transfer Lens

## Master v2

| Hạng mục | Kết quả |
| --- | --- |
| Python và vai trò API | 38/38 đạt. Chứng thực hai vai trò được kiểm tra tại API. Không có token đúng nhận HTTP 403, duyệt trước đề xuất nhận HTTP 409. |
| Làm giàu hồ sơ | FastAPI trả `QUEUED` cho ca cục bộ HIGH, sau đó hồ sơ ghi `COMPLETED` trong kiểm thử với Mock Mode. |
| Maker–Checker và tra soát | Trên trình duyệt, Maker đề xuất, Checker duyệt, sinh mã tra soát và thấy **Đã chặn giao dịch** khi chạy lại cùng người nhận. |
| Kho kịch bản | Thêm một mẫu tổng hợp trong Risk Ops, lượt chuyển tiếp theo nhận `RC_RAG_PATTERN_MATCH` cùng mã mẫu vừa thêm. |
| Chuyển tiền cục bộ | Ca thanh toán quen thuộc hiển thị 5 ms và 0 byte gửi tới Cloud LLM trên lượt xử lý thời gian thực. Lời nhắn ngắn hiển thị `RC_TEXT_TOO_SHORT_SKIPPED`. |
| Scam Checker | Ca giả shipper trả mức cao trong Mock Mode và giao diện hiển thị `[PHONE]` trong bản đã che. |
| Bố cục và quét mã | Mô phỏng, Risk Ops, Dashboard ở 390 × 844 và 1440 × 900 có 0 px tràn ngang ở cấp trang. Impeccable detect trên `frontend/src` trả 0 phát hiện. |
| Bản Vercel công khai | Dashboard hiện 100 ca, bốn cấu hình và bảng ba kiến trúc. Scam Checker gọi Groq và hiển thị `[PHONE]`. Tại 390 px, Dashboard không tràn ngang. |
| Luồng nghiệp vụ trên Vercel | Đã thử A05, Maker–Checker, mã tra soát, giao dịch bị chặn sau khi duyệt, mẫu mới được nhận ngay và lời nhắn ngắn đi qua luồng nhanh. Ca giả công an ở chế độ cục bộ hiển thị 1 ms và 0 byte gửi Cloud LLM. |

Kiểm thử browser trên FastAPI dùng dữ liệu tổng hợp dành riêng cho QA. Bảng bên dưới ghi kết quả của bản demo đời trước.

Rà soát giao diện theo tác vụ người gửi và hai vai trò Risk Ops. Tám cặp màu chữ và nền chủ đạo có tỷ lệ tương phản từ 6,28:1 đến 15,44:1 dựa trên token, gồm các trạng thái LOW, MEDIUM, HIGH, UNCERTAIN. Kiểm tra trực quan xác nhận vị trí cảnh báo và hành động quay lại. Kiểm tra trên trình duyệt giả lập kích cỡ, chưa thử trên thiết bị vật lý.

| Hạng mục | Kết quả |
| --- | --- |
| Bản dựng và API | Next.js build thành công, API phản hồi và tài liệu Swagger tự sinh tại `/docs` |
| Kiểm thử Python | 27/27 đạt |
| Quét mã giao diện | Impeccable trả 0 phát hiện trong `frontend/src` |
| Kiểm tra bố cục | Mô phỏng, Risk Ops và Dashboard tại 390 × 844 và 1440 × 900 trong trình duyệt, cả sáu lượt có tràn ngang bằng 0 |
| Luồng liên kết | HIGH xuất hiện ở Risk Ops, xác nhận cập nhật Watchlist, giao dịch cùng người nhận tiếp tục nhận HIGH từ Tầng 1 và dashboard ghi nhận thêm lượt |
| Trạng thái | LOW, MEDIUM, HIGH, Scam Checker, token PII được che và xác nhận có chủ đích |
| Phiên kiểm thử | Mock Mode và kho dữ liệu kiểm thử riêng. Dashboard đọc báo cáo EDA và đánh giá AI đã chạy |
| Vercel với Groq | Kịch bản giả danh công an trả kết quả HIGH và trích dẫn có `[PHONE]`. Hồ sơ xuất hiện trong Risk Ops và xác nhận thêm tài khoản giả lập vào Watchlist. Dashboard tải thành công. |

Đã sửa cách trình bày lý do khi tài khoản khớp Watchlist và giữ các số liệu trên bảng Mobile trên cùng một dòng. Checklist No Slop UI được đối chiếu trực tiếp trên ba màn hình gồm cấu trúc theo nhiệm vụ, dữ liệu thực hoặc trạng thái rỗng có nhãn, điều khiển quen thuộc, tương phản và bố cục đáp ứng. Quét URL tự động của Impeccable gặp lỗi kết nối trình duyệt. Kết quả bố cục và tương tác ở trên được xác minh qua trình duyệt. [Checklist tham chiếu](https://github.com/LeoStehlik/no-slop-ui/blob/master/examples/review-checklist.md)
