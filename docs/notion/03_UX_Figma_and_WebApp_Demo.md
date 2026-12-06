# UX, prototype và Web App demo

[Về portfolio](00_Executive_Summary.md)

## Bốn trạng thái giúp người gửi biết phải làm gì tiếp theo

**[Chạy web demo](https://tin-hieu-transfer-guard.vercel.app)** · **[Thử prototype ví](https://www.figma.com/proto/bpboVHIzvUMSzVaKEUWO9H/Tin-Hieu-Transfer-Guard?page-id=0%3A1&node-id=1-33&starting-point-node-id=1%3A33&scaling=scale-down)** · **[Thử prototype Risk Ops](https://www.figma.com/proto/bpboVHIzvUMSzVaKEUWO9H/Tin-Hieu-Transfer-Guard?page-id=0%3A1&node-id=1-185&starting-point-node-id=1%3A185&scaling=scale-down)**

[Mở tám màn hình Figma](https://www.figma.com/design/bpboVHIzvUMSzVaKEUWO9H)

### Cảnh báo APP hiển thị bằng chứng và hành động xác minh

<columns>
<column ratio="46">
![Cảnh báo HIGH và xác thực sinh trắc học mô phỏng.](assets/screenshots/user_app_high_risk.png)
</column>
<column ratio="54">
Người gửi thấy mức rủi ro, tín hiệu chính và bước xác minh. Sinh trắc học xuất hiện như một yêu cầu mô phỏng. Nội dung dùng hành động cụ thể để giảm tải khi người gửi đang vội.
</column>
</columns>

### Chặn A05 dừng luồng trước khi gọi AI

<columns>
<column ratio="46">
![Trạng thái chặn cứng A05 mô phỏng.](assets/screenshots/user_app_hard_block.png)
</column>
<column ratio="54">
Giao dịch đi vào trạng thái chặn, có lý do và đường quay lại. Cảnh báo mềm dành cho trường hợp người dùng còn có thể đối chiếu. Nội dung và hành động đổi theo chính sách để giảm mệt mỏi vì cảnh báo.
</column>
</columns>

### Scam Checker cho người dùng kiểm tra bản đã che

<columns>
<column ratio="46">
![Scam Checker hiển thị bản đã che PII và bằng chứng.](assets/screenshots/user_app_scam_checker.png)
</column>
<column ratio="54">
Ứng dụng trình bày dấu hiệu đáng ngờ cùng bản đã che thông tin cá nhân. Kết quả được gắn với bằng chứng đã kiểm tra. Ca thiếu dữ kiện hoặc Cloud gặp lỗi có hành vi dự phòng quy định trong PRD.
</column>
</columns>

### Risk Ops rà soát và duyệt chặn

<columns>
<column ratio="56">
![Hồ sơ Risk Ops với vai trò Checker và quyết định đã duyệt.](assets/screenshots/risk_ops_queue.png)
</column>
<column ratio="44">
Hàng đợi và chi tiết cùng một màn hình để đối chiếu. Vai trò Maker đề xuất. Checker duyệt và có thể tạo mã tra soát. Nhật ký ghi rõ hành động, vai trò và thời điểm.
</column>
</columns>

### Risk Ops có thể thử một mẫu mới ở lượt phân tích kế tiếp

[Biểu mẫu cập nhật kho kịch bản trong Risk Ops.](https://tin-hieu-transfer-guard.vercel.app/#risk-ops)

**Thiết kế.** Mỗi mức rủi ro có nhãn chữ và màu riêng. Số tiền dùng chữ số có cùng độ rộng trong phông Be Vietnam Pro để dễ đọc theo cột. Kiểm tra ở 390 px và 1440 px. Công cụ rà soát mã giao diện ghi nhận 0 phát hiện.

## Kịch bản 90 giây kết thúc bằng bằng chứng đo được

| Mốc | Thao tác | Lời thoại |
| --- | --- | --- |
| 0:00–0:15 | Chọn **Giả danh công an → Kiểm tra giao dịch**. | “Ngay trước khi chuyển, người gửi thấy dấu hiệu mạo danh và yêu cầu xác thực mô phỏng.” |
| 0:15–0:30 | Chọn **Tài khoản chặn cứng A05 → Kiểm tra giao dịch**. Sau đó mở hồ sơ ca mạo danh trong Risk Ops. | “Khi tài khoản khớp danh sách chặn mô phỏng, quyết định được trả tại tầng giao dịch.” |
| 0:30–0:50 | Ở vai Chuyên viên, bấm **Đề xuất chặn cứng**. Chuyển sang vai Giám sát viên và bấm **Duyệt chặn cứng**. | “Chuyên viên đề xuất dựa trên bằng chứng. Chỉ sau quyết định của giám sát viên, Watchlist mới áp dụng chặn cứng.” |
| 0:50–1:00 | Bấm **Tạo mã bàn giao tra soát**, rồi kiểm tra lại cùng tài khoản. | “Mã tra soát lưu dấu vết. Lượt chuyển kế tiếp hiển thị lý do bị chặn.” |
| 1:00–1:20 | Tạo mẫu giả lập trong **Kho kịch bản**. Dùng cùng cụm từ trên giao dịch mới. | “Mẫu đang hoạt động được truy xuất ở lượt kế tiếp và xuất hiện trong bằng chứng.” |
| 1:20–1:30 | Mở **Dashboard**, chỉ vào recall, FPR và P95. | “Chúng tôi đo khả năng bắt ca rõ ràng cùng tỷ lệ cảnh báo nhầm và thời gian phản hồi.” |

## Tài liệu và số liệu từ các bản trước

## Kịch bản demo 90 giây

| Thời gian | Thao tác | Kết quả cần nhìn thấy |
| --- | --- | --- |
| 0–15 giây | Chọn **Lời nhắn ngắn**, kiểm tra bằng đường **Cục bộ** | Luồng nhanh, OTP mô phỏng và mã `RC_TEXT_TOO_SHORT_SKIPPED`. |
| 15–30 giây | Chọn **Giả danh công an**, kiểm tra rồi mở **Risk Ops** từ kết quả | Mức cao, mã mẫu đã khớp, dấu hiệu sinh trắc học và hồ sơ mới. |
| 30–55 giây | Chuyên viên đề xuất chặn. Chuyển sang vai Giám sát viên rồi duyệt và tạo mã tra soát | Nhật ký hai vai trò, Watchlist cập nhật, mã tra soát hiển thị. |
| 55–65 giây | Nạp lại **Giả danh công an** và chạy cùng tài khoản | Trạng thái **Đã chặn giao dịch**. |
| 65–80 giây | Mở **Kho kịch bản**, thêm cụm từ tổng hợp và phân tích ca mới có cùng cụm | Lượt kế tiếp hiển thị mã mẫu vừa thêm. |
| 80–90 giây | Mở **Dashboard** | So sánh bốn cấu hình, tỷ lệ xác thực và dự phóng chi phí ba kiến trúc. |

Prototype giữ 5 màn hình 390 × 844 và 3 màn hình 1440 × 900. Sáu lớp tương tác bao phủ chặn cứng, lời nhắn ngắn, chờ duyệt, duyệt thành công, mã bàn giao và xem kho kịch bản. Figma dùng các trạng thái dựng sẵn. Web lưu dữ liệu thao tác theo phiên demo trong trình duyệt.

[Mở web](https://tin-hieu-transfer-guard.vercel.app) · [Figma Design](https://www.figma.com/design/bpboVHIzvUMSzVaKEUWO9H) · [Prototype ví](https://www.figma.com/proto/bpboVHIzvUMSzVaKEUWO9H/Tin-Hieu-Transfer-Guard?page-id=0%3A1&node-id=1-33&starting-point-node-id=1%3A33&scaling=scale-down) · [Prototype Risk Ops](https://www.figma.com/proto/bpboVHIzvUMSzVaKEUWO9H/Tin-Hieu-Transfer-Guard?page-id=0%3A1&node-id=1-185&starting-point-node-id=1%3A185&scaling=scale-down)

[Mở bản demo trên Vercel](https://tin-hieu-transfer-guard.vercel.app) · Chỉ nhập dữ liệu giả lập. Bản web chấm điểm giao dịch và truy xuất kho mẫu trong trình duyệt. Khi dùng chế độ kết hợp hoặc kiểm tra tin nhắn, máy chủ gửi nội dung đã che thông tin cá nhân đến DeepSeek Flash. Hồ sơ và danh sách theo dõi lưu trong trình duyệt. Dashboard hiển thị kết quả kiểm thử đã đo bằng Groq.

[File Figma Design](https://www.figma.com/design/bpboVHIzvUMSzVaKEUWO9H) có năm màn hình Mobile và ba màn hình Desktop. Mở [luồng ví điện tử](https://www.figma.com/proto/bpboVHIzvUMSzVaKEUWO9H/Tin-Hieu-Transfer-Guard?page-id=0%3A1&node-id=1-33&starting-point-node-id=1%3A33&scaling=scale-down) để thử cảnh báo và xác minh người nhận. Mở [luồng Risk Ops](https://www.figma.com/proto/bpboVHIzvUMSzVaKEUWO9H/Tin-Hieu-Transfer-Guard?page-id=0%3A1&node-id=1-185&starting-point-node-id=1%3A185&scaling=scale-down) để kiểm tra hồ sơ TH-001, xem xác nhận Watchlist và đi tiếp đến Dashboard. Trạng thái Watchlist trong Figma được trình diễn bằng hộp xác nhận. [Blueprint tám màn hình](../figma_spec/Figma_8_Screens_Blueprint.md)

| Màn hình | Hành động chính |
| --- | --- |
| Nhập lệnh chuyển tiền | Xem giao dịch mẫu hoặc chọn kịch bản cảnh báo. |
| Cảnh báo mức Trung bình | Đọc tín hiệu rồi quay lại xác minh hoặc tiếp tục. |
| Cảnh báo mức Cao | Xem bằng chứng, mở hồ sơ hoặc xác minh trước khi tiếp tục. |
| Kiểm tra tin nhắn | Xem ví dụ mạo danh và bằng chứng đã che PII. |
| Phản hồi người dùng | Nhận thông báo và bắt đầu lượt kiểm tra khác. |
| Hàng đợi Risk Ops | Chọn hồ sơ để xem bằng chứng và hành động. |
| Chi tiết hồ sơ và Watchlist | Xác nhận hồ sơ hoặc ghi nhận cảnh báo nhầm, tham chiếu Watchlist. |
| Dashboard | Xem tình trạng phiên, kết quả đánh giá và chi phí dự phóng. |

Thiết kế dùng Be Vietnam Pro, bố cục đọc theo nhiệm vụ, xanh teal cho thao tác chính và nhãn chữ đi cùng màu cảnh báo. Số tiền và mã dùng chữ số có độ rộng cố định trong web. [Hệ thống thiết kế](../../DESIGN.md) · [Kiểm thử giao diện](../UI_QA.md)

## Kịch bản quay 90 giây

| Thời gian | Thao tác | Lời dẫn |
| --- | --- | --- |
| 0–12 giây | Mở demo và chọn kịch bản giả danh công an trong Mô phỏng. | Người gửi đang cân nhắc một yêu cầu chuyển tiền khẩn cấp. |
| 12–27 giây | Bấm **Kiểm tra giao dịch**, mở bằng chứng trong cảnh báo và ghi lại tài khoản giả lập. | Cảnh báo nêu tín hiệu cụ thể và đề nghị xác minh qua kênh đáng tin cậy. |
| 27–47 giây | Mở **Risk Ops**, chọn hồ sơ vừa phát sinh và bấm xác nhận để thêm Watchlist. | Chuyên viên kiểm tra lại bằng chứng trước khi đưa người nhận vào Watchlist. |
| 47–65 giây | Về **Mô phỏng**. Chạy lại cùng tài khoản với nội dung giao dịch bình thường. | Lần kiểm tra sau nhận tín hiệu Watchlist từ quyết định đã xác minh. |
| 65–83 giây | Mở **Dashboard**, chỉ số liệu phiên và bốn cấu hình Rule-only, Local SLM + RAG, Baseline Prompt và Refined Prompt. | Dashboard phản ánh hành động vừa thực hiện và kết quả đánh giá ngoại tuyến. |
| 83–90 giây | Dừng ở phần chi phí hai tầng. | Tầng 1 giảm tỷ lệ gọi AI. Số liệu trên màn hình là chi phí ước tính. |
