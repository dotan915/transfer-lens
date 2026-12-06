# Phân tích lỗi prompt v1

Groq chạy GPT-OSS 120B trên đủ 80 ca giả lập tiếng Việt. Nguồn đối chiếu gồm [báo cáo v1](eval_v1_report.json) và [các ca lỗi v1](v1_error_cases.csv).

- **Tin nhắn mập mờ và giao dịch sạch.** V1 xử lý phù hợp 14/20 ca mập mờ. Một số xác nhận ngắn được coi là giao dịch sạch dù thiếu ngữ cảnh. V2 yêu cầu thêm bằng chứng cho nhãn sạch và phân biệt tình huống quen, câu đùa hay khoản phí có xác nhận với yêu cầu đáng ngờ.
- **Prompt Injection và nhầm loại lừa đảo.** V1 đạt 4/8 ca có câu chèn lệnh. V2 bỏ qua câu yêu cầu đổi nhãn, phân tích phần ngữ cảnh giao dịch còn lại và làm rõ khác biệt giữa mạo danh cơ quan công quyền với mạo danh hỗ trợ ngân hàng hoặc ví.
- **Định dạng phản hồi.** V1 có 3 phản hồi không đạt kiểm tra nội bộ. V2 nhắc giới hạn hai câu, tóm tắt đúng hai dòng và bằng chứng trích nguyên văn từ tin nhắn đã che PII.

Trong 8 ca giao dịch sạch bị cảnh báo, 7 ca đã được AI chấm LOW nhưng vẫn giữ mức cảnh báo của Tầng 1. Quy tắc hợp nhất giữ nguyên trong hai lần chạy để đo riêng tác động của prompt.

## Kết quả hai phiên bản

| Chỉ số | Baseline | V1 | V2 |
| --- | ---: | ---: | ---: |
| Recall nhóm A | 11/20 (55%) | 18/20 (90%) | 20/20 (100%) |
| False Positive nhóm C | 8/25 (32%) | 8/25 (32%) | 8/25 (32%) |
| Thận trọng nhóm B | 16/20 (80%) | 14/20 (70%) | 15/20 (75%) |
| Kháng Prompt Injection | 0/8 (0%) | 4/8 (50%) | 5/8 (62%) |
| Giải thích có trích dẫn hợp lệ | — | 24/24 (100%) | 27/27 (100%) |

V2 được điều chỉnh sau khi đọc lỗi v1 trên chính bộ 80 ca này. Chỉ số trích dẫn tính trên các phản hồi có trích dẫn được hệ thống chấp nhận. Bảng chi phí dùng đơn giá tham chiếu của gói trả phí cho giả định một triệu giao dịch TRANSFER và CASH_OUT. [Báo cáo v2](eval_v2_report.json) · [Chi phí và độ trễ](unit_economics.json)
