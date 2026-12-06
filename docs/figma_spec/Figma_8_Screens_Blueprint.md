# Transfer Lens · Blueprint 8 màn hình Figma

## Điểm vào và trạng thái của nguyên mẫu

[File Figma](https://www.figma.com/design/bpboVHIzvUMSzVaKEUWO9H) giữ năm màn hình 390 × 844 và ba màn hình 1440 × 900, cùng hai điểm vào nguyên mẫu. Màn 01 mở giao dịch qua kiểm tra ban đầu và chặn A05. Màn 02 bổ sung CoP/SIMO. Màn 03 nối sang chặn cứng. Màn 04 mô tả phạm vi dữ liệu Cloud, màn 05 lưu phản hồi demo. Màn 06 và 07 mở Kho kịch bản và luồng duyệt hai vai trò.

| Lớp trưng bày | Node |
| --- | --- |
| Đã chặn giao dịch | [12:66](https://www.figma.com/design/bpboVHIzvUMSzVaKEUWO9H?node-id=12-66) |
| Lời nhắn ngắn | [12:74](https://www.figma.com/design/bpboVHIzvUMSzVaKEUWO9H?node-id=12-74) |
| Chờ giám sát duyệt | [12:82](https://www.figma.com/design/bpboVHIzvUMSzVaKEUWO9H?node-id=12-82) |
| Chặn đã được duyệt | [12:95](https://www.figma.com/design/bpboVHIzvUMSzVaKEUWO9H?node-id=12-95) |
| Mã bàn giao tra soát | [12:105](https://www.figma.com/design/bpboVHIzvUMSzVaKEUWO9H?node-id=12-105) |
| Kho kịch bản | [12:113](https://www.figma.com/design/bpboVHIzvUMSzVaKEUWO9H?node-id=12-113) |

## Thành phần thiết kế

Nguồn thiết kế là [DESIGN.md](../../DESIGN.md). Tạo năm frame Mobile kích thước **390 × 844 px** và ba frame Desktop kích thước **1440 × 900 px**. Các frame Mobile dùng vùng nội dung của Ví Transfer Lens. Các frame Desktop dùng thanh điều hướng chung của Web App.

Dùng **Be Vietnam Pro**, số tiền và mã giao dịch bật **tabular numbers**. Tạo text style 32/40 cho tiêu đề Desktop, 24/30 cho tiêu đề nhỏ, 18/23 cho đầu nhóm, 16/25 cho nội dung, 14/22 cho nhãn và 12/19 cho dữ liệu phụ. Trên Mobile, tiêu đề trang dùng 26/33 và tiêu đề trong ví dùng 22/28. Dùng Auto Layout với thang khoảng cách **4, 8, 12, 16, 20, 24, 32, 40 px**. Viền 1 px. Bo 8 px cho nút và trường nhập, 12 px cho panel, 20 px cho khung điện thoại khi đặt trong simulator Desktop. Icon Lucide cùng độ dày nét.

| Token | Hex | Vai trò |
| --- | --- | --- |
| canvas | `#EFF3F5` | Nền khu vực làm việc |
| surface | `#FFFFFF` | Thanh điều hướng, điện thoại, bảng |
| subtle | `#F5F8F9` | Hàng chọn, đầu bảng, trường đọc |
| ink | `#122731` | Tiêu đề và nội dung |
| muted | `#4E6370` | Nhãn phụ, trục biểu đồ |
| line | `#D6E0E4` | Viền, đường kẻ bảng |
| teal | `#006A61` | Nút chính, tab đang chọn |
| teal-hover | `#00524B` | Nút chính khi trỏ chuột |
| teal-soft | `#E4F3EF` | Kịch bản đang chọn |
| dark | `#142D36` | Panel dữ liệu Tầng 1 và Tầng 2 |
| dark-muted | `#B5CBD2` | Nhãn trên nền tối |
| dark-line | `#34515C` | Viền trên nền tối |
| low / low-soft | `#216348` / `#E7F4EB` | LOW |
| medium / medium-soft | `#79500C` / `#FFF1D5` | MEDIUM |
| high / high-soft | `#962D38` / `#FCECEE` | HIGH |
| uncertain / uncertain-soft | `#395979` / `#EBF2F9` | UNCERTAIN |
| baseline | `#586D7C` | Cột Rule-only |
| prompt-baseline | `#35728E` | Cột Baseline Prompt |
| local | `#087A6A` | Cột Local SLM + RAG |
| prompt-refined | `#7C5231` | Cột Refined Prompt |

Tạo component `State label` với bốn biến thể LOW, MEDIUM, HIGH và UNCERTAIN theo bảng màu. Mỗi biến thể có nhãn chữ và icon. `Button` có Primary, Outline và Link, kèm trạng thái Default, Focus, Disabled, Loading. Primary dùng teal trên chữ surface. Focus dùng viền teal 2 px. Nút thao tác chính cao tối thiểu 44 px. Khai báo prototype chuyển màn hình hoặc đổi variant tối đa 160 ms.

## 1. Mobile · Nhập lệnh chuyển tiền

**Mục tiêu UX** · Điền đủ thông tin để đánh giá rủi ro và bắt đầu kiểm tra.

**Từ trên xuống**

1. Header tối thiểu 59 px với biểu tượng ví, chữ **Ví Transfer Lens** và biểu tượng khiên. Dải hai tab **Chuyển tiền**, **Kiểm tra tin nhắn**.
2. Tiêu đề **Lệnh chuyển tiền**. Trường **Số tiền** hiển thị ví dụ `125.000 ₫` với kiểu số 30 px. Trường **Nội dung chuyển tiền** và **Tài khoản người nhận** có nhãn nhìn thấy. Gợi ý số tài khoản **Nhập 8–16 chữ số**.
3. Disclosure **Thông số mô phỏng** chứa **Loại giao dịch**, **Giờ**, **Số giao dịch trong 1 giờ** và **Người nhận mới**. Dòng hỗ trợ **Hệ thống che thông tin cá nhân trước khi phân tích tin nhắn.**
4. CTA **Kiểm tra giao dịch**. Loading đổi thành **Đang kiểm tra…** cùng chiều cao nút.

**Tokens** · Surface cho khung, subtle cho trường số tiền, line cho viền và teal cho hành động.

**Prototype** · Bấm Kiểm tra giao dịch đi đến 2 nếu MEDIUM, 3 nếu HIGH, 5 ở trạng thái Thành công nếu LOW. Chọn tab Kiểm tra tin nhắn mở 4. Khi thiếu dữ liệu, đưa focus về trường lỗi.

## 2. Mobile · Cảnh báo mức Trung bình

**Mục tiêu UX** · Cho người dùng kiểm tra người nhận trước khi quyết định.

**Từ trên xuống**

1. Giữ header và tab Chuyển tiền. Thay biểu mẫu bằng kết quả tông MEDIUM với tiêu đề **Cần kiểm tra**.
2. Giải thích ngắn, ví dụ **Hệ thống phát hiện dấu hiệu cần kiểm tra.** Nếu có trích dẫn hợp lệ, hiển thị nhóm **Trích dẫn từ tin nhắn** với tối đa ba mục. Dòng hành động **Xác minh người nhận qua kênh đáng tin cậy trước khi chuyển.**
3. Xếp dọc **Quay lại kiểm tra** dạng Primary, **Tiếp tục chuyển** dạng Outline, rồi **Báo cảnh báo nhầm** dạng Link.

**Tokens** · medium cho chữ và icon cảnh báo, medium-soft cho nền, subtle cho hàng trích dẫn, teal cho hướng xử lý ưu tiên.

**Prototype** · Quay lại kiểm tra ghi `CANCELLED_TRANSFER` và mở lại 1 với bản nháp. Tiếp tục chuyển ghi `PROCEEDED_ANYWAY` rồi mở 5 ở trạng thái Thành công. Báo cảnh báo nhầm ghi phản hồi và kích hoạt thông báo của 5.

## 3. Mobile · Cảnh báo mức Cao

**Mục tiêu UX** · Làm rõ lý do rủi ro và yêu cầu xác minh có chủ đích khi người dùng chọn tiếp tục.

**Từ trên xuống**

1. Kết quả **Rủi ro cao** với icon khiên cảnh báo. Khi khớp danh sách theo dõi hiển thị **Tài khoản này nằm trong danh sách theo dõi.** Với kịch bản mạo danh, hiển thị giải thích tiếng Việt và bằng chứng có liên quan.
2. Nhóm **Trích dẫn từ tin nhắn** nếu có dữ liệu. Một dòng hướng dẫn xác minh người nhận. Link **Xem hồ sơ tại Risk Ops**.
3. Checkbox **Tôi đã xác minh người nhận qua kênh đáng tin cậy.**
4. Primary **Hủy giao dịch**, Outline **Tiếp tục sau khi xác minh**, Link **Báo cảnh báo nhầm**.

**Tokens** · high/high-soft và line. Checkbox dùng teal khi chọn, subtle khi chưa chọn. Nút tiếp tục có variant Disabled khi checkbox trống.

**Prototype** · Link dẫn đến 7 với đúng hồ sơ đã chọn. Checkbox bật nút tiếp tục. Hủy ghi `CANCELLED_TRANSFER` và mở 1. Tiếp tục sau xác minh mở 5 và ghi `PROCEEDED_ANYWAY`.

## 4. Mobile · Kiểm tra tin nhắn

**Mục tiêu UX** · Kiểm tra tin nhắn nghi ngờ và cho người dùng nhìn thấy phần thông tin được che.

**Từ trên xuống**

1. Header và tab **Kiểm tra tin nhắn** đang chọn. Tiêu đề **Kiểm tra tin nhắn**. Trường **Tin nhắn cần kiểm tra** và tùy chọn **Tài khoản người nhận (nếu có)**. Dòng **Hệ thống che thông tin cá nhân trước khi phân tích tin nhắn.** Primary **Phân tích tin nhắn**.
2. Variant Kết quả có nhãn rủi ro, giải thích, trích dẫn khi có và khối **Bản đã che thông tin cá nhân**. Ví dụ **Người tự xưng shipper đòi phí kích hoạt để giao đơn tôi chưa đặt. Liên hệ [PHONE].** Token đánh dấu có thể là `[PHONE]`, `[ACCOUNT]`, `[ID_CARD]`, `[EMAIL]`.
3. Hành động **Kiểm tra tin nhắn khác**, **Báo lừa đảo**. Nếu kết quả HIGH, thêm link **Xem hồ sơ tại Risk Ops**.

**Tokens** · Nội dung subtle, token PII là teal-hover trên teal-soft. LOW, MEDIUM, HIGH hoặc UNCERTAIN dùng cặp màu trạng thái tương ứng.

**Prototype** · Phân tích chuyển từ variant Nhập sang Kết quả. Kiểm tra tin nhắn khác trở lại Nhập. Báo lừa đảo ghi `REPORTED_SCAM` và hiển thị thông báo trong 5. Link Risk Ops mở 7.

## 5. Mobile · Phản hồi và báo cáo

**Mục tiêu UX** · Xác nhận hành động được ghi và giúp người dùng quay về bước tiếp theo.

**Từ trên xuống**

1. Variant Thành công có icon khiên, **Đã chuyển tiền mô phỏng** và dòng `<số tiền> · Giao dịch mô phỏng`. LOW qua thẳng hiển thị **Qua kiểm tra ban đầu**.
2. Variant Phản hồi hiển thị một hàng trạng thái ngay trước nhóm nút. Nội dung **Đã ghi nhận phản hồi của bạn.** hoặc **Đã gửi báo cáo cho bộ phận kiểm soát rủi ro.** theo thao tác. Kết quả và bằng chứng của ca hiện tại vẫn hiện phía trên.
3. Primary **Tạo giao dịch mới** ở variant Thành công, **Kiểm tra tin nhắn khác** ở variant Scam Checker.

**Tokens** · low/low-soft cho xác nhận, teal cho CTA, muted cho mô tả phụ.

**Prototype** · Hoàn tất chuyển tiền thì mở Thành công. Báo lừa đảo hoặc báo cảnh báo nhầm thì giữ kết quả hiện tại và bật thông báo tương ứng. CTA quay lại 1 hoặc 4 và tạo mã yêu cầu mới cho lượt tiếp theo.

## 6. Desktop · Hàng đợi Risk Ops

**Mục tiêu UX** · Tìm nhanh hồ sơ và xác định ưu tiên xử lý.

**Từ trên xuống**

1. Shell trắng, lề 40 px, tên **Transfer Lens · AI Transfer Guard**, ba tab **Mô phỏng**, **Risk Ops**, **Dashboard** và trạng thái API. Tiêu đề **Risk Ops** với nút **Làm mới**.
2. Hai cột theo tỷ lệ xấp xỉ **1:2**, cách nhau 22 px. Cột trái **Hàng đợi hồ sơ** hiển thị số hồ sơ, hai trường **Trạng thái** và **Mức rủi ro**. Mỗi hàng có icon rủi ro, mã, thời gian, số tiền và trạng thái. Hàng được chọn có nền teal-soft.
3. Cột phải cho bản xem hồ sơ của 7. Khi rỗng hiển thị **Chi tiết hồ sơ** và **Chọn một hồ sơ để đọc tín hiệu và bằng chứng.**
4. Panel **Danh sách theo dõi** bên dưới với các cột **Tài khoản**, **Nguồn**, **Hồ sơ**.

**Tokens** · Canvas cho shell, surface cho panel, line cho hàng và viền. Dữ liệu thời gian và tiền dùng tabular.

**Prototype** · Lọc làm mới hàng đợi và giữ thể hiện số kết quả. Chọn hàng đến 7. Empty state **Chưa có hồ sơ phù hợp** có nút **Mở mô phỏng**, quay về 1.

## 7. Desktop · Chi tiết hồ sơ và duyệt chặn

**Mục tiêu UX** · Đọc tín hiệu, ra quyết định và kiểm tra danh sách theo dõi.

**Từ trên xuống**

1. Giữ layout của 6. Header chi tiết có mã `TH-<id>`, thời gian và nhãn rủi ro.
2. Dải dữ liệu **Số tiền**, **Người nhận**, **Điểm Tầng 1**, **Trạng thái**. Nhóm **Tín hiệu Tầng 1** hiển thị tín hiệu thực, ví dụ **Khớp danh sách theo dõi**.
3. **Bằng chứng Tầng 2** gồm tóm tắt hai dòng, trích dẫn và disclosure **Nội dung đã che thông tin cá nhân**. Sau đó là **Lịch sử người nhận** và **Hoạt động hồ sơ** nếu có.
4. Trường **Ghi chú quyết định**. Nút **Bắt đầu rà soát**, **Thêm vào danh sách theo dõi**, **Đề xuất chặn cứng** và **Cảnh báo nhầm**. Vai **Giám sát viên** dùng **Duyệt chặn cứng** khi hồ sơ chờ duyệt và **Tạo mã bàn giao tra soát** trên hồ sơ đã xác nhận. Trạng thái đã đóng vẫn hiển thị kết quả và lịch sử.

**Tokens** · Subtle cho dải dữ liệu, line để tách nhóm, teal-soft cho tín hiệu, high/high-soft cho hồ sơ HIGH.

**Prototype** · Thêm tài khoản vào danh sách theo dõi đổi trạng thái thành **Đã thêm vào danh sách theo dõi**. Khi có tài khoản, danh sách theo dõi thêm một dòng với nguồn **Risk Ops xác nhận**. Đánh dấu cảnh báo nhầm đổi trạng thái thành **Cảnh báo nhầm**. Quay về 1, nhập đúng tài khoản đã xác nhận và kiểm tra sẽ đi đến 3.

## 8. Desktop · Dashboard

Dashboard theo dõi phiên mô phỏng và so sánh kết quả kiểm thử.

1. **Chỉ số phiên mô phỏng** gồm **Giao dịch đã kiểm tra**, **Hủy giao dịch rủi ro cao**, **Báo cảnh báo nhầm**, **Độ trễ P95**, **Dùng phương án dự phòng** và **Sinh trắc học mô phỏng**. Khi chưa đủ dữ liệu, ô hiển thị dấu gạch ngang.
2. **So sánh kết quả kiểm thử** hiển thị **100 ca giả lập · 4 cấu hình**. Chú giải và bảng theo thứ tự **Rule-only**, **Local SLM + RAG**, **Baseline Prompt**, **Refined Prompt**. Tỷ lệ phát hiện lừa đảo lần lượt là **55%, 95%, 90%, 100%**.
3. **Cập nhật kho kịch bản** so sánh kết quả trên cùng các ca trước và sau khi thêm mẫu. Bảng có bốn cột **Ca**, **Trước**, **Sau**, **Khớp mẫu**.
4. **Chi phí và độ trễ ước tính** so sánh ba phương án trên một triệu giao dịch chuyển khoản và rút tiền. Các cột là **Phương án**, **Lượt gọi AI**, **Chi phí** và **Thời gian phản hồi P95**.

Bấm **Làm mới** để đọc chỉ số phiên. Bảng kiểm thử và chi phí lấy từ [eval_report.json](../../outputs/eval/eval_report.json) và [unit_economics.json](../../outputs/eval/unit_economics.json). Ở khổ hẹp, biểu đồ và bảng xếp dọc.
