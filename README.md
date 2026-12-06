# Transfer Lens

AI Scam & Suspicious Transfer Guard là dự án mô phỏng cách ví điện tử Việt Nam cảnh báo trước khi chuyển tiền, kiểm tra tin nhắn đáng ngờ và xử lý hồ sơ qua hai vai trò Risk Ops.

## Cách hệ thống xử lý giao dịch

Hệ thống có bộ phân loại văn bản cục bộ, kho mẫu truy xuất TF-IDF cập nhật khi đang chạy, mã lý do, quy tắc xác thực mô phỏng và tuyến duyệt Maker–Checker. Các tài khoản A05, SIMO và Watchlist, bước xác thực sinh trắc học và mã bàn giao tra soát trong bản này đều dùng dữ liệu mô phỏng.

Chạy từ thư mục gốc bằng Python trong môi trường dự án. Hai lệnh minh họa dùng phản hồi mô phỏng khi cần phân tích tin nhắn.

```powershell
python -m src.risk_engine.pipeline --mode LOCAL_SLM_ONLY
python -m src.risk_engine.pipeline --mode HYBRID_CLOUD_LLM
python -m pytest -q
```

Luồng chuyển tiền của profile `LOCAL_SLM_ONLY` không gọi nhà cung cấp đồng bộ. Bật `GUARD_ASYNC_CLOUD_ENRICHMENT=1` để FastAPI đưa ca HIGH đủ điều kiện vào bước tóm tắt Cloud sau phản hồi. Nhật ký hồ sơ lưu trong bộ lưu trữ demo JSON. Đặt hai giá trị riêng cho `GUARD_RISK_ANALYST_TOKEN` và `GUARD_RISK_SUPERVISOR_TOKEN` trên máy chủ nếu cần xác thực hai vai trò qua API.

[Bộ 100 ca](data/transfer_scenarios.csv) thêm nhóm giả lập E01–E20 cho xác thực, CoP, danh sách mô phỏng và thích ứng kho mẫu. [Bộ 80 ca đã duyệt](data/golden_test_set.csv) là nguồn cho các báo cáo lịch sử. [Tham chiếu xác thực từ Bảo hiểm Tiền gửi Việt Nam](https://www.div.gov.vn/gia-tang-bao-mat-va-an-toan-cho-khach-hang-su-dung-dich-vu-ngan-hang-so) · [Confirmation of Payee của PSR](https://www.psr.org.uk/our-work/app-scams/confirmation-of-payee/)

## Bản demo đã triển khai

[Mở Transfer Lens trên Vercel](https://tin-hieu-transfer-guard.vercel.app). Bản web chấm điểm giao dịch, phân loại văn bản cục bộ và truy xuất kho mẫu ngay trong trình duyệt. Hybrid và Scam Checker dùng DeepSeek Flash qua máy chủ với nội dung đã che PII. Hồ sơ, kho mẫu và Watchlist của bản công khai lưu trong trình duyệt. Tạo tóm tắt chạy nền là chế độ riêng của FastAPI. Dashboard giữ kết quả benchmark lịch sử đã đo bằng Groq GPT-OSS 120B.

[Bản demo dự phòng trên ChatGPT Sites](https://tin-hieu-transfer-guard.workspace-664634.chatgpt.site) dùng bộ phân tích giả lập trong trình duyệt và yêu cầu tài khoản ChatGPT chủ sở hữu.

[Tóm tắt dự án](docs/notion/00_Executive_Summary.md) · [Kịch bản quay 90 giây](docs/notion/03_UX_Figma_and_WebApp_Demo.md) · [File Figma Design](https://www.figma.com/design/bpboVHIzvUMSzVaKEUWO9H)

## Khởi tạo trên Windows

Chạy từ thư mục dự án với Python 3.10+ và Node.js 20.9+.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m pytest
Copy-Item .env.example .env
```

Để chạy khung ứng dụng web cục bộ, dùng:

```powershell
Set-Location frontend
npm ci
npm run build
npm run dev
```

Mở [ứng dụng tại cổng 3000](http://localhost:3000). Khi cần tùy chỉnh địa chỉ backend, đặt riêng `NEXT_PUBLIC_API_BASE_URL` trong `frontend/.env.local`. Giữ khóa LLM trong `.env` ở thư mục gốc.

## Dữ liệu PaySim

Tải [PaySim từ Kaggle](https://www.kaggle.com/datasets/ealaxi/paysim1), giải nén và lưu CSV vào `data/raw/paysim.csv`. Chạy từ thư mục gốc của dự án:

```powershell
.\.venv\Scripts\python.exe -m src.data_eda.analyze_paysim
```

Kết quả gồm `eda_summary.json`, bốn biểu đồ và mô hình Tầng 1 trong `outputs/eda/`. Mô hình chỉ dùng loại giao dịch, số tiền và giờ mô phỏng. Ngưỡng được chọn trên tập xác thực theo thời gian và báo cáo trên tập kiểm thử tách riêng. Điểm mô hình dùng cho demo PaySim, theo đơn vị giả lập, và chưa được hiệu chỉnh để dùng trên giao dịch VND thực tế.

## Chạy thử bộ chấm điểm

```powershell
.\.venv\Scripts\python.exe -m src.risk_engine.pipeline
```

Lệnh trên chạy Mock Mode với một tin nhắn giả lập. Trên luồng đánh giá thông thường, cấu hình provider và khóa trong `.env`; nếu thiếu khóa, hệ thống tự dùng Mock Mode. Tài khoản mới và tần suất gửi là tín hiệu bổ sung của demo.

## Bộ ca kiểm thử tiếng Việt

`data/golden_test_set.csv` chứa 80 ca giả lập để rà soát trước khi chạy đánh giá với mô hình thật. Các cột `expected_risk` và `expected_category` ghi nhãn kỳ vọng. Giữ `recipient_account` ở dạng văn bản khi chỉnh sửa để giữ các số 0 đầu.

## Dùng Gemini miễn phí

Đặt `LLM_PROVIDER=gemini` và khóa trong `.env`. Cấu hình hiện dùng `gemini-3.5-flash-lite`. Toàn bộ dự án trên máy này dùng chung tối đa 20 lượt gọi mỗi ngày, cách nhau ít nhất 15 giây. Bộ đánh giá dừng ở lượt thứ 16 để chừa 4 lượt cho demo. Google tính hạn mức theo dự án Google Cloud và đặt lại lúc nửa đêm giờ Thái Bình Dương. [Hạn mức Gemini](https://ai.google.dev/gemini-api/docs/rate-limits)

Khi dùng demo, kết quả AI hợp lệ của cùng tin nhắn đã che PII và cùng phiên bản prompt có thể dùng lại trong 7 ngày. Luồng chuyển tiền rủi ro thấp bỏ qua Gemini. Khi hết lượt hoặc đang chờ giữa hai lượt gọi, ứng dụng dùng kết quả Tầng 1. Đặt `LLM_PROVIDER=mock` để chạy demo ngoại tuyến.

Dùng lệnh sau để chạy hoặc tiếp tục bộ đánh giá.

```powershell
.\.venv\Scripts\python.exe -m src.eval.run_eval --version baseline
```

Sau mỗi ca hoàn tất, chương trình lưu tiến độ và bỏ qua ca đó khi chạy tiếp. `outputs/eval/historical/baseline_prompt_progress.json` cho biết số ca đã xử lý và thời điểm có thể tiếp tục. Báo cáo tổng hợp chỉ được ghi khi đủ 80 ca.

## Dùng Groq với GPT-OSS 120B

Trong `.env`, đặt `LLM_PROVIDER=groq` và lưu khóa Groq vào `LLM_GROQ_API_KEY`. Kết quả đánh giá Groq nằm tại `outputs/eval/historical/groq/`. Hai phiên bản prompt dùng cùng mô hình và cùng bộ ca. Chạy lại lệnh đánh giá với `--version baseline` hoặc `--version refined` sẽ tiếp tục các ca chưa được lưu.

Bộ đánh giá giãn cách các lượt gọi Groq và tuân theo thời gian chờ do API trả về. Xem hạn mức của tài khoản tại [GroqCloud Limits](https://console.groq.com/settings/limits).

Để tái lập đánh giá 100 ca, dùng `python -m src.eval.fintech_eval --cloud --max-requests 200` từ thư mục gốc sau khi cấu hình Groq. Lệnh xử lý bốn cấu hình trên bộ 100 ca, lưu từng ca để chạy tiếp và ghi báo cáo vào `outputs/eval`. Chạy `python -m src.eval.fintech_economics` khi đủ kết quả để xuất dự phóng và biểu đồ ba kiến trúc.

## Dùng DeepSeek Flash

Đặt `LLM_PROVIDER=deepseek` và `LLM_DEEPSEEK_API_KEY` trong tệp `.env` cục bộ. Mặc định dùng `deepseek-flash` với JSON Output. [Tài liệu DeepSeek](https://api-docs.deepseek.com/guides/json_mode/)

## Thiết kế và kiểm thử giao diện

Chạy `npx impeccable detect frontend/src/` từ thư mục gốc. Xem [thiết kế](DESIGN.md), [kiểm thử Web App](docs/UI_QA.md) và [đặc tả 8 màn hình Figma](docs/figma_spec/Figma_8_Screens_Blueprint.md).

## Chạy web demo Transfer Lens

Chạy API từ thư mục gốc của dự án rồi chạy frontend trong một cửa sổ PowerShell khác.

```powershell
$env:LLM_PROVIDER = "mock"
.\.venv\Scripts\python.exe -m uvicorn src.api.main:app --host 127.0.0.1 --port 8000
```

```powershell
Set-Location frontend
npm run dev
```

Mở [Transfer Lens](http://localhost:3000) hoặc [Swagger](http://localhost:8000/docs). API mặc định dùng Refined Prompt. Để dùng cấu hình nhà cung cấp trong `.env`, bỏ biến `LLM_PROVIDER` của phiên PowerShell trước khi mở API. Khi cần kết nối từ một miền khác, thêm origin chính xác vào `GUARD_CORS_ORIGINS`.

Để trình diễn vòng lặp, dùng kịch bản **Giả danh công an** rồi mở hồ sơ trong Risk Ops. Ở vai **Chuyên viên**, chọn **Đề xuất chặn cứng**. Chuyển sang vai **Giám sát viên**, duyệt đề xuất rồi thử lại đúng tài khoản để xem trạng thái chặn. Dashboard cập nhật dữ liệu của phiên.

## Xuất bản web demo tĩnh

Chạy từ thư mục gốc sau khi đã có dữ liệu đầu ra EDA và đánh giá. Bản dựng để triển khai nằm trong `frontend/out`.

```powershell
python -m src.api.export_demo
Set-Location frontend
$env:NEXT_PUBLIC_STATIC_DEMO = "1"
npm run build
Remove-Item Env:NEXT_PUBLIC_STATIC_DEMO
```

Để dựng bản tích hợp DeepSeek, đặt `NEXT_PUBLIC_HOSTED_AI_PROVIDER=deepseek` trước khi chạy `npm run build`. Hàm máy chủ Vercel ở `deploy/vercel/api/guard_ai.py` đọc biến nhạy cảm `LLM_DEEPSEEK_API_KEY`. Bản dựng Groq dùng `NEXT_PUBLIC_HOSTED_GROQ=1` và `LLM_GROQ_API_KEY` phía máy chủ.
