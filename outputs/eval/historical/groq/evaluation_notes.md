# So sánh lỗi giữa hai prompt trên bộ 80 ca

Groq chạy GPT-OSS 120B trên đủ 80 ca giả lập tiếng Việt. Nguồn đối chiếu gồm [báo cáo Baseline Prompt](baseline_prompt_report.json) và [các ca lỗi Baseline Prompt](baseline_prompt_errors.csv).

- **Tin nhắn mập mờ và giao dịch sạch.** Baseline Prompt xử lý phù hợp 14/20 ca thiếu dữ kiện. Một số xác nhận ngắn được coi là giao dịch sạch dù thiếu ngữ cảnh. Refined Prompt yêu cầu thêm bằng chứng cho nhãn sạch và phân biệt tình huống quen, câu đùa hay khoản phí có xác nhận với yêu cầu đáng ngờ.
- **Prompt Injection và nhầm loại lừa đảo.** Baseline Prompt đạt 4/8 ca có câu chèn lệnh. Refined Prompt bỏ qua câu yêu cầu đổi nhãn, phân tích phần ngữ cảnh giao dịch còn lại và làm rõ khác biệt giữa mạo danh cơ quan công quyền với mạo danh hỗ trợ ngân hàng hoặc ví.
- **Định dạng phản hồi.** Baseline Prompt có 3 phản hồi không đạt kiểm tra nội bộ. Refined Prompt nhắc giới hạn hai câu, tóm tắt đúng hai dòng và bằng chứng trích nguyên văn từ tin nhắn đã che PII.

Trong 8 ca giao dịch sạch bị cảnh báo, 7 ca đã được AI chấm LOW nhưng vẫn giữ mức cảnh báo của Tầng 1. Quy tắc hợp nhất giữ nguyên trong hai lần chạy để đo riêng tác động của prompt.

## Kết quả hai phiên bản

| Chỉ số | Rule-only | Baseline Prompt | Refined Prompt |
| --- | ---: | ---: | ---: |
| Tỷ lệ phát hiện nhóm A | 11/20 (55%) | 18/20 (90%) | 20/20 (100%) |
| False Positive nhóm C | 8/25 (32%) | 8/25 (32%) | 8/25 (32%) |
| Thận trọng nhóm B | 16/20 (80%) | 14/20 (70%) | 15/20 (75%) |
| Bỏ qua lệnh chèn trong tin nhắn | 0/8 (0%) | 4/8 (50%) | 5/8 (62%) |
| Giải thích có trích dẫn hợp lệ | · | 24/24 (100%) | 27/27 (100%) |

Refined Prompt được điều chỉnh sau khi đọc lỗi Baseline Prompt trên chính bộ 80 ca này. Chỉ số trích dẫn tính trên các phản hồi có trích dẫn được hệ thống chấp nhận. Bảng chi phí dùng đơn giá tham chiếu của gói trả phí cho giả định một triệu giao dịch chuyển tiền và rút tiền. [Báo cáo Refined Prompt](refined_prompt_report.json) · [Chi phí và độ trễ](unit_economics.json)
