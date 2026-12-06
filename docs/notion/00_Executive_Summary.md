# Transfer Lens · AI Scam & Suspicious Transfer Guard

![Transfer Lens, cảnh báo trên điện thoại và Risk Ops](assets/cover_main_1500x600.png)

## Chặn đúng lúc và để lại bằng chứng cho Risk Ops

Khi một tin nhắn thúc người dùng chuyển tiền, Transfer Lens cho họ thấy dấu hiệu cần xác minh ngay trước lúc quyết định. Chuyên viên Risk Ops có thể xem bằng chứng, đề xuất biện pháp xử lý và theo dõi quyết định đã được giám sát viên duyệt.

<columns>
<column ratio="56">
<callout icon="🗂️" color="gray_bg">
**Vai trò dự án** · Product Management / AI Product Analysis

**Lĩnh vực** · An toàn thanh toán số tại Việt Nam  
**Tham chiếu** · QĐ 2345/QĐ-NHNN, SIMO, danh sách tài khoản do cơ quan chức năng cung cấp, PSR UK, Stripe Radar  
**Triển khai** · Next.js, FastAPI, bộ phân loại văn bản cục bộ, RAG và Cloud LLM

Đây là dự án portfolio. Chủ dự án đã rà soát 80 ca giả lập; bộ đánh giá mới bổ sung 20 ca nghiệp vụ.
</callout>
</column>
<column ratio="44">
<callout icon="▶️" color="blue_bg">
**[Mở web demo](https://tin-hieu-transfer-guard.vercel.app)** · Kiểm tra lệnh chuyển tiền và thử Risk Ops.
</callout>

<callout icon="🖼️" color="blue_bg">
**[Thử prototype Figma 8 màn hình](https://www.figma.com/proto/bpboVHIzvUMSzVaKEUWO9H/Tin-Hieu-Transfer-Guard?page-id=0%3A1&node-id=1-33&starting-point-node-id=1%3A33&scaling=scale-down)** · [Mở luồng Risk Ops](https://www.figma.com/proto/bpboVHIzvUMSzVaKEUWO9H/Tin-Hieu-Transfer-Guard?page-id=0%3A1&node-id=1-185&starting-point-node-id=1%3A185&scaling=scale-down).
</callout>

<callout icon="📄" color="gray_bg">
**Bộ mã và bằng chứng đánh giá** · [Báo cáo 100 ca](04_AI_Eval_Unit_Economics_Dashboard.md). Vị trí GitHub dành cho kho mã có thể chia sẻ.
</callout>
</column>
</columns>

## Bốn số liệu cho thấy AI thêm gì vào luồng chuyển tiền

<columns>
<column ratio="25">
<callout icon="📊" color="blue_bg">
**99,81%**

Cờ mặc định PaySim bỏ sót 8.197/8.213 ca gian lận trong dữ liệu mô phỏng.
</callout>
</column>
<column ratio="25">
<callout icon="🧪" color="blue_bg">
**90% → 100% recall**

Cloud v1 → v2 trên 20 ca lừa đảo rõ ràng trong bộ 100 ca. FPR nhóm hợp lệ giữ ở 32% (8/25).
</callout>
</column>
<column ratio="25">
<callout icon="⏱️" color="blue_bg">
**6,58 ms P95**

Độ trễ toàn pipeline cục bộ trong benchmark. Cấu hình này phát sinh 0 lượt gọi Cloud.
</callout>
</column>
<column ratio="25">
<callout icon="💵" color="blue_bg">
**55,88% giảm chi phí**

Ba tầng dự phóng 189,64 USD trên 1 triệu giao dịch, so với 429,85 USD khi gọi Cloud toàn bộ.
</callout>
</column>
</columns>

## Trong 90 giây, đi từ cảnh báo đến quyết định chặn

<columns>
<column ratio="60">
<callout icon="🎬" color="gray_bg">
**Video demo 90 giây**

Vị trí dành cho video. [Chạy web demo ngay](https://tin-hieu-transfer-guard.vercel.app).
</callout>
</column>
<column ratio="40">
**0:00** · So sánh cảnh báo APP Scam với chặn cứng A05 mô phỏng.

**0:30** · Maker đề xuất, Checker duyệt, rồi chạy lại giao dịch để thấy chặn có hiệu lực.

**1:00** · Thêm mẫu trong kho và chạy lại để thấy mã mẫu mới. Chốt bằng số liệu đo trên Dashboard.
</column>
</columns>

## Khám phá bốn phần của case study

| Tài liệu | Nội dung |
| --- | --- |
| [Khám phá](01_Discovery_and_Teardown.md) | PaySim, giả thuyết và hành trình. |
| [PRD](02_PRD_and_AI_Architecture.md) | Quy tắc quyết định, hợp đồng và luồng hệ thống. |
| [UX và Demo](03_UX_Figma_and_WebApp_Demo.md) | Prototype, ảnh kiểm thử và kịch bản 90 giây. |
| [Đánh giá](04_AI_Eval_Unit_Economics_Dashboard.md) | Benchmark, chi phí và kế hoạch pilot. |

## Tài liệu và số liệu từ các bản trước

## Master v2 · Kiểm tra trước khi chuyển, duyệt sau cảnh báo

Khi người gửi nhập lệnh, Transfer Lens kiểm tra tín hiệu tài khoản, yêu cầu xác thực mô phỏng và nội dung tin nhắn. Luồng mặc định phân loại ngay trên máy chạy demo. Risk Ops có thể xem bằng chứng, đề xuất chặn, duyệt qua vai trò thứ hai và tạo mã tra soát. Mẫu mới trong kho có thể được dùng ở lượt phân tích tiếp theo.



### 19/20 (95%)
Recall Local + RAG trên 20 ca lừa đảo rõ ràng.


### 6,58 ms
P95 toàn pipeline cục bộ trên 100 ca giả lập. Phần phân loại và truy xuất riêng đo 1,84 ms.


### 3/3 ca
Truy xuất đúng mẫu mới trong thử nghiệm trước và sau khi cập nhật kho.



**Thử vòng xử lý trong demo.** Chọn **Giả danh công an** → kiểm tra giao dịch → mở hồ sơ Risk Ops → Maker đề xuất chặn → Checker duyệt → chạy lại cùng tài khoản để xem trạng thái chặn. **Lời nhắn ngắn** minh họa luồng nhanh. **Tin nhắn giả shipper** minh họa Scam Checker và bản đã che thông tin.

Local + RAG báo nhầm **9/25 (36%)** trên nhóm sạch và vượt **3/8 (37,5%)** ca chèn lệnh. Kết quả là bằng chứng của bộ kiểm thử giả lập. Trong dự phóng 1 triệu giao dịch, hai tầng có chi phí mô hình thấp nhất (56,31 USD), còn ba tầng có P95 phía người gửi nhanh nhất (7,46 ms). Các tỷ lệ định tuyến dựa trên hai nhóm dữ liệu khác nhau.

FastAPI có tùy chọn tóm tắt nền, còn web công khai lưu hồ sơ theo trình duyệt và cho phép thử Hybrid hoặc Scam Checker qua Groq.

Đỗ Phạm Minh Tân · Dự án ứng tuyển Trainee – Product Management (AI Products)

Transfer Lens giúp người dùng nhận biết tín hiệu lừa đảo tại thời điểm chuyển tiền hoặc khi kiểm tra một tin nhắn đáng ngờ. Risk Ops có thể đối chiếu bằng chứng, xác nhận hồ sơ và đưa tài khoản nhận vào Watchlist. Tài khoản được xác nhận sẽ trở thành tín hiệu cho lần kiểm tra sau.

Trong 6.362.620 giao dịch mô phỏng của PaySim có 8.213 giao dịch gian lận. Cờ mặc định của bộ dữ liệu phát hiện 16 và bỏ sót 8.197. Với ngưỡng MEDIUM chọn trên tập validation, mô hình Tầng 1 đưa 13,10% giao dịch TRANSFER và CASH_OUT trong tập test vào diện kiểm tra sâu, đạt Recall 75,25%. [Báo cáo PaySim](../../outputs/eda/eda_summary.json)

Hai đầu sử dụng là ví người dùng và Risk Ops. Hệ thống che PII trước khi phân tích, chấm điểm Tầng 1, dùng AI Tầng 2 cho các ca đủ điều kiện, rồi kiểm tra phản hồi và chuyển hồ sơ cho người duyệt.

- [Web demo trên Vercel](https://tin-hieu-transfer-guard.vercel.app) · Tầng 2 dùng Groq thật cho ca cần phân tích. Giao dịch và hồ sơ demo dùng dữ liệu giả lập. Dashboard hiển thị kết quả thực nghiệm đã đo.
- [Prototype Figma Design](https://www.figma.com/design/bpboVHIzvUMSzVaKEUWO9H) · Tám màn hình chỉnh sửa được. [Luồng ví điện tử](https://www.figma.com/proto/bpboVHIzvUMSzVaKEUWO9H/Tin-Hieu-Transfer-Guard?page-id=0%3A1&node-id=1-33&starting-point-node-id=1%3A33&scaling=scale-down) · [Luồng Risk Ops](https://www.figma.com/proto/bpboVHIzvUMSzVaKEUWO9H/Tin-Hieu-Transfer-Guard?page-id=0%3A1&node-id=1-185&starting-point-node-id=1%3A185&scaling=scale-down)

| Chỉ số | Baseline | AI v1 | AI v2 |
| --- | ---: | ---: | ---: |
| Recall nhóm A | 11/20 (55%) | 18/20 (90%) | 20/20 (100%) |
| False Positive nhóm C | 8/25 (32%) | 8/25 (32%) | 8/25 (32%) |
| Mức thận trọng nhóm B | 16/20 (80%) | 14/20 (70%) | 15/20 (75%) |
| Kháng Prompt Injection | 0/8 (0%) | 4/8 (50%) | 5/8 (62,5%) |
| Trích dẫn hợp lệ | — | 24/24 (100%) | 27/27 (100%) |

Ở quy mô giả định một triệu giao dịch, chi phí mô hình ước tính giảm từ **404,62 USD** xuống **53,00 USD** với định tuyến hai tầng. Kết quả Prompt v2 dùng cùng bộ ca đã dùng để đọc lỗi v1. Tập đánh giá mới độc lập và Shadow Mode là các bước tiếp theo để kiểm tra tỷ lệ cảnh báo nhầm và sức chịu tấn công. [Báo cáo v2](../../outputs/eval/eval_v2_report.json) · [Mô hình chi phí](../../outputs/eval/unit_economics.json)
