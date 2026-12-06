# Dựng prototype Transfer Lens trong Figma

Bộ dựng tạo một trang Figma Design có tám màn hình chỉnh sửa được, hai luồng trình chiếu và 44 tương tác. Nội dung giao dịch trên các màn hình là dữ liệu mẫu.

## Chạy trong Figma Desktop

1. Mở một file Figma Design mới. Trong menu **Plugins → Development → New Plugin**, tạo plugin phát triển cho **Figma Design** và chọn mẫu **Run once** viết bằng JavaScript.
2. Giữ `manifest.json` do Figma tạo. Chép nội dung của `code.js` trong bộ này vào tệp JavaScript được chỉ định tại mục `main` trong manifest.
3. Chạy plugin mới từ **Plugins → Development**. Một trang tên **Transfer Lens · Prototype** sẽ xuất hiện.
4. Chọn **Present** và thử hai luồng **Ví điện tử · Luồng chuyển tiền** và **Risk Ops · Hàng đợi hồ sơ**. Mở **Share prototype** để sao chép link phù hợp với quyền chia sẻ của bạn.

Ở luồng ví, chọn **Giả danh công an** để thử cảnh báo cao và nút xác nhận. Ở luồng Risk Ops, chọn hồ sơ, xác nhận để đi đến Dashboard, rồi mở danh sách theo dõi qua thanh điều hướng.

Trạng thái giao dịch trong prototype là mẫu đã dựng sẵn. Bạn có thể thử dữ liệu nhập, việc lưu hồ sơ và việc cập nhật danh sách theo dõi trên [web demo](https://tin-hieu-transfer-guard.workspace-664634.chatgpt.site).

[Hướng dẫn tạo plugin của Figma](https://developers.figma.com/docs/plugins/plugin-quickstart-guide/)
