# Design

## Định hướng

Operate Mode cho bản demo tiếng Việt. Cảm giác như một bàn kiểm soát giao dịch gọn gàng trong môi trường sáng. Nền lạnh nhẹ, chữ xanh đen và màu xanh ngọc cho thao tác chính. Các đường kẻ và cột số giúp đọc nhanh bằng chứng và chỉ số.

## Màu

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
| baseline | `#586D7C` | Cột Baseline |
| v1 | `#35728E` | Cột AI v1 |
| v2 | `#087A6A` | Cột AI v2 |
| cloud-v2 | `#7C5231` | Cột Cloud v2 + RAG trong bộ 100 ca |

## Chữ và số

Be Vietnam Pro với hỗ trợ đầy đủ dấu tiếng Việt. Mã giao dịch và số có `tabular-nums`. Thang desktop 32, 24, 18, 16, 14, 12 px. Mốc 12 px chỉ dùng cho dữ liệu phụ. Dòng văn bản thân khoảng 1,55.

## Khung và thành phần

- Hệ khoảng cách 4, 8, 12, 16, 20, 24, 32, 40 px. Viền 1 px. Bo 8 px cho điều khiển, 12 px cho khối và 20 px cho khung điện thoại trên desktop.
- Thanh đầu trang chứa tên, ba tab và trạng thái kết nối. Chiều rộng nội dung tối đa 1360 px. Khoảng lề 40 px trên desktop và 16 px trên mobile.
- Mô phỏng desktop gồm cột kịch bản, màn hình điện thoại 390 px và panel phân tích. Dưới 1160 px, panel phân tích xuống dưới. Dưới 760 px, điện thoại lên trước danh sách kịch bản và phân tích.
- Header ví cao tối thiểu 59 px. Risk Ops dùng hàng đợi bên trái, chi tiết bên phải, Watchlist ở dưới. Các panel Desktop của Risk Ops và Dashboard cách nhau 22 px. Mobile hiển thị lần lượt theo thứ tự thao tác. Lọc bằng trường chọn có nhãn.
- Dashboard dùng dải chỉ số, biểu đồ bốn cấu hình, bảng đối chiếu cập nhật kho mẫu và bảng chi phí ba kiến trúc. Dữ liệu chưa có mẫu hiển thị dấu gạch cùng mô tả mẫu số.
- Trạng thái chặn cứng dùng màu HIGH và nút quay lại. Risk Ops có bộ chọn vai trò, nhật ký duyệt và các hành động phù hợp với trạng thái. Kho kịch bản dùng danh sách mẫu và biểu mẫu chỉnh sửa.
- Kết quả trong điện thoại thay thế biểu mẫu và đưa focus đến tiêu đề. HIGH dùng xác nhận có chủ đích. Điều hướng đổi màu và gạch chân, con trỏ dùng viền focus rõ.
- Chuyển đổi tối đa 160 ms và tôn trọng thiết lập giảm chuyển động.
