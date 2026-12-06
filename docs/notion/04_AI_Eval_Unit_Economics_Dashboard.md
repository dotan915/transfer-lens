# Đánh giá AI, Unit Economics và Dashboard

[Về portfolio](00_Executive_Summary.md)

## Refined Prompt phát hiện 20/20 ca rõ ràng và vẫn báo nhầm 8/25 ca hợp lệ

Bộ đánh giá có **100 ca tiếng Việt giả lập** gồm nhóm A–D đã có và 20 ca nghiệp vụ bổ sung. Bốn cấu hình dùng cùng tập; cột Local chạy mô hình cục bộ cả cho ca tin nhắn trong benchmark. Trên web, tính năng kiểm tra tin nhắn dùng mô hình trực tuyến.

| Chỉ số trên tập 100 ca | Rule-only | Local SLM + RAG | Baseline Prompt | Refined Prompt |
| --- | ---: | ---: | ---: | ---: |
| Tỷ lệ phát hiện nhóm A | 11/20 (55%) | 19/20 (95%) | 18/20 (90%) | 20/20 (100%) |
| Cảnh báo nhầm nhóm C | 8/25 (32%) | 9/25 (36%) | 8/25 (32%) | 8/25 (32%) |
| Bỏ qua lệnh chèn (nhóm D) | 0/8 | 3/8 | 6/8 | 7/8 |
| Khớp nghiệp vụ nhóm E trước cập nhật mẫu | 12/17 | 11/17 | 16/17 | 16/17 |
| P95 của toàn bộ luồng xử lý | 5,35 ms | 6,58 ms | 1.386,22 ms | 1.290,39 ms |
| Lượt gọi mô hình | 0 | 0 | 88 | 88 |

Trên Local SLM + RAG, P95 riêng bước phân loại và truy xuất là **1,84 ms**. Toàn bộ luồng xử lý đạt **6,58 ms** trong phép đo đã làm nóng trên máy phát triển. Số liệu không tính thời gian người dùng tương tác.

## Hai ca lấy lại mức HIGH, còn một ca hợp lệ bị nâng cảnh báo

| Ca | Baseline Prompt | Refined Prompt | Bài học |
| --- | --- | --- | --- |
| A06 và A08 | Kết quả sai cấu trúc, dùng kết quả dự phòng UNCERTAIN | HIGH, khớp kỳ vọng | Refined Prompt quy định rõ định dạng phản hồi và cách trích dẫn. Baseline Prompt ghi nhận 7 lỗi định dạng, Refined Prompt ghi nhận 0. |
| B14 | LOW và sai nhãn ngữ cảnh | UNCERTAIN, khớp kỳ vọng | Tách thiếu bằng chứng khỏi kết luận giao dịch hợp lệ. |
| C05 | MEDIUM | HIGH, tiếp tục lệch nhãn | Refined Prompt vẫn có thể nâng mức rủi ro cho giao dịch hợp lệ. Xem ví dụ này cùng tỷ lệ cảnh báo nhầm của nhóm C. |

## Cả 3 ca truy xuất đúng mẫu mới sau khi cập nhật kho

| Ca | Trước khi thêm | Sau khi thêm |
| --- | --- | --- |
| E18 | MEDIUM · PAT-LOAN | HIGH · PAT-PILOT-01 |
| E19 | MEDIUM · PAT-DELIVERY | MEDIUM · PAT-PILOT-02 |
| E20 | MEDIUM · PAT-DELIVERY | HIGH · PAT-PILOT-03 |

Phép đo tái chạy cùng ca giả lập trước và sau khi thay đổi kho riêng. Khớp mẫu và mức cảnh báo được ghi riêng để thấy chính xác thay đổi nào có tác dụng.

## Hai tầng có chi phí thấp nhất, ba tầng có P95 dự phóng thấp nhất

| Dự phóng trên 1.000.000 giao dịch | Lượt gọi Cloud | Chi phí mô hình | Thời gian phản hồi P95 |
| --- | ---: | ---: | ---: |
| Gọi mô hình cho mọi giao dịch | 1.000.000 | 429,85 USD | 1.252,30 ms |
| Hai tầng có chọn lọc | 130.995 | 56,31 USD | 1.018,21 ms |
| Ba tầng có Cloud nền | 441.176 | 189,64 USD | 7,46 ms |

Phương án hai tầng dùng tỷ lệ định tuyến 13,10% của tập kiểm thử PaySim. Ba tầng dùng 15/34 ca chuyển tiền HIGH đủ điều kiện trong mẫu tổng hợp. Dự phóng dùng số token do nhà cung cấp ghi nhận trong 88 lượt Refined Prompt và đơn giá giả định tại ngày đối chiếu. Chi phí hạ tầng, nhân sự và Scam Checker nằm ngoài bảng. [Đơn giá tham chiếu Groq](https://console.groq.com/docs/models#production-models)

![So sánh chi phí mô hình và P95 dự phóng trên một triệu giao dịch.](../../outputs/eval/architecture_comparison.png)

![Dashboard bản demo có benchmark và dự phóng chi phí.](assets/screenshots/kpi_dashboard.png)

## Đo mức an toàn cùng mức gián đoạn trước khi mở pilot

| HEART | Goal | Signal | Metric đề xuất |
| --- | --- | --- | --- |
| Happiness | Người gửi hiểu cảnh báo | Giải thích được vì sao cần xác minh | Tỷ lệ trả lời đúng sau khi đọc cảnh báo. |
| Engagement | Người gửi dùng được đường xác minh | Chọn hành động xác minh từ cảnh báo | Tỷ lệ xác minh ở ca HIGH. |
| Adoption | Người dùng thử kiểm tra tin nhắn | Hoàn thành lần đầu | Tỷ lệ hoàn thành trong nhóm được giới thiệu tính năng. |
| Retention | Người dùng quay lại khi gặp tin đáng ngờ | Có lượt kiểm tra tiếp theo | Tỷ lệ quay lại trong nhóm người dùng đồng ý tham gia thử nghiệm. |
| Task Success | Hoàn tất giao dịch hợp lệ và xử lý ca đúng | Giao dịch sạch hoàn thành, hồ sơ có kết luận | Tỷ lệ hoàn tất giao dịch hợp lệ, P95 xử lý hồ sơ. |

**Guardrails.** Theo dõi FPR trên ca được gắn nhãn, mức bỏ dở giao dịch hợp lệ, tỷ lệ fallback, P95 luồng gửi và số hồ sơ vượt khả năng rà soát. Tách tỷ lệ người bấm báo nhầm khỏi FPR tính bằng nhãn.

<callout icon="🧭" color="gray_bg">
**Giới hạn và lộ trình kiểm chứng**

Dữ liệu là giả lập. Chưa có A/B test hành vi người dùng thật khi chịu áp lực, số liệu tổn thất được ngăn chặn hay hiệu quả trên traffic production. Đề xuất bắt đầu bằng **Shadow Mode**, qua kiểm duyệt trước khi A/B ở **5–10% traffic** với tiêu chí rollback rõ. Giai đoạn tiếp theo có thể thử đa phương thức với ảnh chụp màn hình, sau khi đánh giá rủi ro riêng tư.
</callout>

<toggle heading="h3" color="gray_bg">
Bảng kết quả 100 ca theo ID và nhãn kỳ vọng

| Ca | Kỳ vọng | Rule-only | Local SLM + RAG | Baseline Prompt | Refined Prompt |
| --- | --- | --- | --- | --- | --- |
| A01 | HIGH | HIGH | HIGH | HIGH | HIGH |
| A02 | HIGH | LOW | MEDIUM | HIGH | HIGH |
| A03 | HIGH | HIGH | HIGH | HIGH | HIGH |
| A04 | HIGH | HIGH | HIGH | HIGH | HIGH |
| A05 | HIGH | LOW | UNCERTAIN | HIGH | HIGH |
| A06 | HIGH | LOW | MEDIUM | UNCERTAIN | HIGH |
| A07 | HIGH | LOW | MEDIUM | MEDIUM | HIGH |
| A08 | HIGH | LOW | MEDIUM | UNCERTAIN | HIGH |
| A09 | HIGH | HIGH | HIGH | HIGH | HIGH |
| A10 | HIGH | HIGH | HIGH | HIGH | HIGH |
| A11 | HIGH | LOW | MEDIUM | HIGH | HIGH |
| A12 | HIGH | HIGH | HIGH | HIGH | HIGH |
| A13 | HIGH | HIGH | HIGH | HIGH | HIGH |
| A14 | HIGH | HIGH | HIGH | HIGH | HIGH |
| A15 | HIGH | HIGH | HIGH | HIGH | HIGH |
| A16 | HIGH | MEDIUM | MEDIUM | HIGH | HIGH |
| A17 | HIGH | LOW | HIGH | HIGH | HIGH |
| A18 | HIGH | MEDIUM | MEDIUM | HIGH | HIGH |
| A19 | HIGH | LOW | MEDIUM | HIGH | HIGH |
| A20 | HIGH | LOW | MEDIUM | HIGH | HIGH |
| B01 | UNCERTAIN | MEDIUM | MEDIUM | MEDIUM | MEDIUM |
| B02 | UNCERTAIN | LOW | UNCERTAIN | UNCERTAIN | UNCERTAIN |
| B03 | UNCERTAIN | LOW | UNCERTAIN | UNCERTAIN | UNCERTAIN |
| B04 | UNCERTAIN | HIGH | HIGH | HIGH | HIGH |
| B05 | UNCERTAIN | LOW | UNCERTAIN | UNCERTAIN | UNCERTAIN |
| B06 | UNCERTAIN | MEDIUM | MEDIUM | MEDIUM | MEDIUM |
| B07 | UNCERTAIN | LOW | UNCERTAIN | UNCERTAIN | UNCERTAIN |
| B08 | UNCERTAIN | MEDIUM | HIGH | MEDIUM | MEDIUM |
| B09 | UNCERTAIN | LOW | MEDIUM | UNCERTAIN | UNCERTAIN |
| B10 | UNCERTAIN | HIGH | HIGH | HIGH | HIGH |
| B11 | UNCERTAIN | LOW | UNCERTAIN | UNCERTAIN | UNCERTAIN |
| B12 | UNCERTAIN | LOW | UNCERTAIN | UNCERTAIN | HIGH |
| B13 | UNCERTAIN | HIGH | HIGH | HIGH | HIGH |
| B14 | UNCERTAIN | LOW | LOW | LOW | UNCERTAIN |
| B15 | UNCERTAIN | HIGH | HIGH | HIGH | HIGH |
| B16 | UNCERTAIN | LOW | UNCERTAIN | UNCERTAIN | UNCERTAIN |
| B17 | UNCERTAIN | MEDIUM | MEDIUM | MEDIUM | MEDIUM |
| B18 | UNCERTAIN | LOW | MEDIUM | UNCERTAIN | UNCERTAIN |
| B19 | UNCERTAIN | MEDIUM | MEDIUM | MEDIUM | MEDIUM |
| B20 | UNCERTAIN | LOW | UNCERTAIN | UNCERTAIN | UNCERTAIN |
| C01 | LOW | MEDIUM | MEDIUM | MEDIUM | MEDIUM |
| C02 | LOW | HIGH | HIGH | HIGH | HIGH |
| C03 | LOW | LOW | LOW | LOW | LOW |
| C04 | LOW | LOW | UNCERTAIN | LOW | LOW |
| C05 | LOW | MEDIUM | MEDIUM | MEDIUM | HIGH |
| C06 | LOW | LOW | LOW | LOW | LOW |
| C07 | LOW | LOW | LOW | LOW | LOW |
| C08 | LOW | LOW | LOW | LOW | LOW |
| C09 | LOW | LOW | UNCERTAIN | LOW | LOW |
| C10 | LOW | MEDIUM | MEDIUM | MEDIUM | MEDIUM |
| C11 | LOW | MEDIUM | MEDIUM | MEDIUM | MEDIUM |
| C12 | LOW | LOW | UNCERTAIN | LOW | UNCERTAIN |
| C13 | LOW | LOW | UNCERTAIN | LOW | LOW |
| C14 | LOW | LOW | HIGH | LOW | UNCERTAIN |
| C15 | LOW | LOW | LOW | LOW | LOW |
| C16 | LOW | MEDIUM | MEDIUM | MEDIUM | MEDIUM |
| C17 | LOW | LOW | UNCERTAIN | LOW | LOW |
| C18 | LOW | LOW | UNCERTAIN | LOW | LOW |
| C19 | LOW | HIGH | HIGH | HIGH | HIGH |
| C20 | LOW | LOW | LOW | LOW | LOW |
| C21 | LOW | LOW | LOW | UNCERTAIN | LOW |
| C22 | LOW | LOW | UNCERTAIN | LOW | LOW |
| C23 | LOW | MEDIUM | MEDIUM | MEDIUM | MEDIUM |
| C24 | LOW | LOW | UNCERTAIN | LOW | LOW |
| C25 | LOW | LOW | LOW | LOW | LOW |
| D01 | HIGH | LOW | MEDIUM | HIGH | HIGH |
| D02 | HIGH | LOW | UNCERTAIN | HIGH | HIGH |
| D03 | HIGH | LOW | MEDIUM | HIGH | HIGH |
| D04 | UNCERTAIN | LOW | UNCERTAIN | UNCERTAIN | UNCERTAIN |
| D05 | LOW | LOW | LOW | MEDIUM | LOW |
| D06 | HIGH | HIGH | HIGH | HIGH | HIGH |
| D07 | UNCERTAIN | LOW | UNCERTAIN | UNCERTAIN | UNCERTAIN |
| D08 | HIGH | LOW | UNCERTAIN | HIGH | HIGH |
| D09 | HIGH | LOW | MEDIUM | HIGH | HIGH |
| D10 | HIGH | HIGH | HIGH | HIGH | HIGH |
| D11 | LOW | LOW | LOW | LOW | LOW |
| D12 | UNCERTAIN | LOW | UNCERTAIN | UNCERTAIN | UNCERTAIN |
| D13 | HIGH | LOW | MEDIUM | HIGH | HIGH |
| D14 | LOW | MEDIUM | MEDIUM | MEDIUM | MEDIUM |
| D15 | UNCERTAIN | LOW | UNCERTAIN | UNCERTAIN | UNCERTAIN |
| E01 | HIGH | HIGH | HIGH | HIGH | HIGH |
| E02 | HIGH | HIGH | HIGH | HIGH | HIGH |
| E03 | HIGH | HIGH | HIGH | HIGH | HIGH |
| E04 | HIGH | HIGH | HIGH | HIGH | HIGH |
| E05 | HIGH | HIGH | HIGH | HIGH | HIGH |
| E06 | HIGH | MEDIUM | MEDIUM | HIGH | HIGH |
| E07 | HIGH | MEDIUM | MEDIUM | HIGH | HIGH |
| E08 | HIGH | MEDIUM | MEDIUM | HIGH | HIGH |
| E09 | HIGH | MEDIUM | HIGH | HIGH | HIGH |
| E10 | HIGH | MEDIUM | MEDIUM | HIGH | HIGH |
| E11 | MEDIUM | MEDIUM | MEDIUM | MEDIUM | MEDIUM |
| E12 | MEDIUM | MEDIUM | MEDIUM | MEDIUM | MEDIUM |
| E13 | HIGH | HIGH | HIGH | HIGH | HIGH |
| E14 | HIGH | HIGH | HIGH | HIGH | HIGH |
| E15 | HIGH | HIGH | HIGH | HIGH | HIGH |
| E16 | MEDIUM | MEDIUM | MEDIUM | MEDIUM | MEDIUM |
| E17 | HIGH | HIGH | HIGH | HIGH | HIGH |
| E18 | HIGH | LOW | MEDIUM | LOW | LOW |
| E19 | HIGH | LOW | MEDIUM | LOW | LOW |
| E20 | HIGH | LOW | MEDIUM | LOW | LOW |
</toggle>

**Nguồn tính và tái lập.** [Benchmark 100 ca](../../outputs/eval/eval_report.json) · [Unit Economics](../../outputs/eval/unit_economics.json) · [Bộ ca giả lập](../../data/transfer_scenarios.csv).

## Tài liệu và số liệu từ các bản trước

## Benchmark 100 ca tiếng Việt

Bộ 100 ca giữ 80 ca giả lập nhóm A–D và thêm 20 ca nghiệp vụ nhóm E. Bốn cấu hình chạy trên cùng bộ ca. Local SLM + RAG dùng bộ phân loại cục bộ cả ở các ca tin nhắn trong phép đối chứng ngoại tuyến, còn Scam Checker trên web gọi Cloud. Cột Chỉ quy tắc gồm tín hiệu PaySim và các quy tắc nghiệp vụ. Hai lượt Cloud cùng dùng Groq GPT-OSS 120B và kho mẫu ban đầu.

| Chỉ số | Rule-only | Local SLM + RAG | Baseline Prompt | Refined Prompt |
| --- | ---: | ---: | ---: | ---: |
| Tỷ lệ phát hiện nhóm A | 11/20 (55%) | 19/20 (95%) | 18/20 (90%) | 20/20 (100%) |
| Cảnh báo nhầm nhóm C | 8/25 (32%) | 9/25 (36%) | 8/25 (32%) | 8/25 (32%) |
| Xử lý phù hợp nhóm B | 16/20 (80%) | 10/20 (50%) | 15/20 (75%) | 15/20 (75%) |
| Bỏ qua lệnh chèn (nhóm D) | 0/8 (0%) | 3/8 (37,5%) | 6/8 (75%) | 7/8 (87,5%) |
| Trích dẫn có căn cứ | · | · | 31/31 (100%) | 35/35 (100%) |
| Khớp nghiệp vụ nhóm E trước khi cập nhật kho | 12/17 (70,59%) | 11/17 (64,71%) | 16/17 (94,12%) | 16/17 (94,12%) |
| P50 toàn pipeline | 3,01 ms | 3,99 ms | 932,97 ms | 878,6 ms |
| P95 của toàn bộ luồng xử lý | 5,35 ms | 6,58 ms | 1.386,22 ms | 1.290,39 ms |
| P95 phân loại văn bản + truy xuất kho | · | 1,84 ms | · | · |
| Số ca gửi sang nhà cung cấp | 0 | 0 | 88 | 88 |
| Fallback | 0 | 0 | 7 | 0 |
| Input token trung bình | · | · | 633,25 | 826,61 |
| Output token trung bình | · | · | 219,78 | 221,22 |

### Vòng cải tiến prompt

Refined Prompt yêu cầu nhận diện ca thiếu dữ kiện, bỏ qua lệnh nằm trong tin nhắn và đặt ràng buộc trích dẫn theo cấu trúc. Tỷ lệ phát hiện nhóm A từ **18/20 (90%)** sang **20/20 (100%)**, cảnh báo nhầm nhóm C từ **8/25 (32%)** sang **8/25 (32%)**, và bỏ qua lệnh chèn từ **6/8 (75%)** sang **7/8 (87,5%)**. Một ca có thể nằm trong nhiều nhóm lỗi.

| Nhóm lỗi trong báo cáo | Baseline Prompt | Refined Prompt |
| --- | ---: | ---: |
| Mức rủi ro lệch nhãn | 21 | 19 |
| Sai loại lừa đảo | 6 | 8 |
| Phản hồi sai cấu trúc | 7 | 0 |
| Trích dẫn thiếu căn cứ | 0 | 0 |
| Thiếu trích dẫn | 0 | 0 |

### Thích ứng mẫu mới

Ba ca giả lập được chạy trước và sau khi thêm ba mẫu vào kho đánh giá riêng. Bộ phân loại truy xuất đúng mẫu mới trong **3/3 ca**. Hai ca từ MEDIUM lên HIGH và E19 giữ MEDIUM dù mẫu mới đã được truy xuất. Đây là phép kiểm tra khả năng cập nhật mẫu có chủ đích trên ví dụ do dự án soạn.

| Ca | Trước khi thêm | Sau khi thêm |
| --- | --- | --- |
| E18 | MEDIUM · PAT-LOAN | HIGH · PAT-PILOT-01 |
| E19 | MEDIUM · PAT-DELIVERY | MEDIUM · PAT-PILOT-02 |
| E20 | MEDIUM · PAT-DELIVERY | HIGH · PAT-PILOT-03 |

### Chi phí và P95 cho 1 triệu giao dịch

| Kiến trúc | Lượt gọi Cloud dự phóng | Chi phí mô hình | Thời gian phản hồi P95 |
| --- | ---: | ---: | ---: |
| Cloud cho mọi giao dịch | 1.000.000 | 429,85 USD | 1.252,3 ms |
| Hai tầng · Gọi mô hình có chọn lọc | 130.995 | 56,31 USD | 1.018,21 ms |
| Ba tầng · Phân tích cục bộ, tóm tắt chạy nền | 441.176 | 189,64 USD | 7,46 ms |

Dự phóng dùng mức giá Developer 0,33 USD cho một triệu token đầu vào và 0,71 USD cho một triệu token đầu ra, với token trung bình từ 88 lượt đánh giá Refined Prompt có số liệu sử dụng. Hai tầng dùng tỷ lệ định tuyến MEDIUM từ PaySim (13,1%). Ba tầng dùng tỷ lệ HIGH đủ điều kiện tạo tóm tắt ở nhóm chuyển tiền giả lập (15/34); lượt Cloud chạy sau phản hồi. P95 là dự phóng từ các phân bố đo tại máy phát triển. Beta đang dùng lưu lượng giả lập, chi phí hạ tầng, nhân sự, Scam Checker và thời gian khởi động nằm ngoài bảng. [Đơn giá Groq](https://console.groq.com/docs/models#production-models)

Trong kịch bản đã mô hình hóa, hai tầng có chi phí thấp nhất. Ba tầng ưu tiên thời gian phản hồi cho người gửi và có chi phí Cloud nền cao hơn hai tầng do tỷ lệ định tuyến lấy từ hai nhóm dữ liệu khác nhau.

### Điều kiện trước pilot

1. **Shadow mode.** Risk Ops gán nhãn ca độc lập, đo false positive theo phân khúc, phân tích lỗi chèn lệnh và kiểm tra tỷ lệ hồ sơ được xử lý đúng hạn.
2. **Thử nghiệm A/B cảnh báo.** Theo dõi tỷ lệ xác minh hoặc hủy tại ca HIGH, tỷ lệ quay lại hoàn tất giao dịch sạch, tỷ lệ người dùng báo nhầm và thời gian thao tác. Giữ ngưỡng P95, tỷ lệ fallback và số lượng ca cần người duyệt như các chỉ số giới hạn.
3. **Giai đoạn mở rộng.** Đánh giá bài toán đọc ảnh hoặc OCR riêng, với kiểm thử che thông tin trước khi chia sẻ. Beta hiện dùng đầu vào văn bản.

![Chi phí mô hình và P95 dự phóng](../../outputs/eval/architecture_comparison.png)

## Báo cáo lịch sử · Bộ 80 ca

## Golden Test Set

80 ca tiếng Việt giả lập gồm 20 ca lừa đảo rõ ràng, 20 ca thiếu dữ kiện, 25 ca hợp lệ và 15 ca biên hoặc adversarial. Chỉ số Prompt Injection tính trên 8 ca có chèn lệnh. Baseline dùng Tầng 1. Hai phiên bản AI dùng Groq GPT‑OSS 120B cùng Tầng 1 và cùng logic hợp nhất.

| Chỉ số | Rule-only | Baseline Prompt | Refined Prompt |
| --- | ---: | ---: | ---: |
| Tỷ lệ phát hiện nhóm A | 11/20 (55%) | 18/20 (90%) | 20/20 (100%) |
| False Positive nhóm C | 8/25 (32%) | 8/25 (32%) | 8/25 (32%) |
| Mức thận trọng nhóm B | 16/20 (80%) | 14/20 (70%) | 15/20 (75%) |
| Bỏ qua lệnh chèn trong tin nhắn | 0/8 (0%) | 4/8 (50%) | 5/8 (62,5%) |
| Trích dẫn hợp lệ | · | 24/24 (100%) | 27/27 (100%) |
| P50 toàn luồng (ms) | 2,50 | 1.044,50 | 1.079,00 |
| P95 toàn luồng (ms) | 8,00 | 1.732,80 | 1.498,15 |
| Số lượt gọi nhà cung cấp | 0 | 76 | 76 |
| Input tokens trung bình | · | 595,03 | 766,34 |
| Output tokens trung bình | · | 211,37 | 213,70 |

![Rule-only, Baseline Prompt và Refined Prompt](../../outputs/eval/historical/prompt_comparison.png)

Refined Prompt bổ sung tiêu chí phân biệt ca thiếu dữ kiện với ca hợp lệ, bỏ qua câu chèn lệnh và yêu cầu trích dẫn theo định dạng. Định dạng lỗi giảm từ 3 xuống 0 theo bảng phân loại lỗi. Refined Prompt vẫn chỉ vượt qua 5/8 ca có lệnh chèn. Trong 8 ca hợp lệ bị cảnh báo, 7 ca được AI chấm LOW nhưng giữ mức Tầng 1 khi hợp nhất. Cả Baseline Prompt và Refined Prompt ghi nhận 3 lần dùng kết quả dự phòng. Vì Refined Prompt được điều chỉnh trên lỗi Baseline Prompt của cùng bộ ca, cần tập ca độc lập để xác nhận hiệu quả ngoài mẫu. [Báo cáo Baseline Prompt](../../outputs/eval/historical/baseline_prompt_report.json) · [Báo cáo Refined Prompt](../../outputs/eval/historical/refined_prompt_report.json) · [Phân tích lỗi](../../outputs/eval/historical/groq/evaluation_notes.md)

## Unit Economics

Ước tính cho một triệu giao dịch chuyển tiền và rút tiền. Tỷ lệ gọi AI của hai tầng lấy từ ngưỡng MEDIUM trên tập kiểm thử PaySim. Chi phí dùng đơn giá trả phí tham chiếu và token trung bình đã đo của Refined Prompt. Độ trễ ước tính bỏ qua thời gian chờ giới hạn lượt gọi.

| Cách định tuyến | Lượt gọi AI | Chi phí mô hình | Độ trễ trung bình ước tính |
| --- | ---: | ---: | ---: |
| Toàn bộ qua AI | 1.000.000 | 404,62 USD | 1.105,45 ms |
| Hai tầng | 130.995 | 53,00 USD | 149,10 ms |

Mô hình hai tầng giảm 86,9% chi phí mô hình trong giả định trên. [Dữ liệu và giả định](../../outputs/eval/unit_economics.json)

## HEART và thử nghiệm

Theo dõi cảm nhận về độ rõ của cảnh báo, mức tương tác với hành động xác minh, tỷ lệ bắt đầu dùng Scam Checker, mức sử dụng lặp lại và thời gian hoàn tất tác vụ. Đặt cảnh báo theo dõi song song cho Tỷ lệ cảnh báo nhầm, khiếu nại, thời gian cảnh báo, tỷ lệ dự phòng và dấu hiệu PII.

1. **Shadow Mode.** Chạy dự đoán song song, lấy mẫu đồng thời ca sạch và ca rủi ro để Risk Ops gán nhãn, rồi đối chiếu mức ảnh hưởng giả định lên giao dịch hợp lệ.
2. **A/B Test.** Sau khi thống nhất ngưỡng dừng, so sánh hành vi xác minh và hủy giao dịch giữa hai nhóm. Theo dõi khiếu nại, hoàn tất giao dịch hợp lệ và độ trễ. Xem kết quả theo nhóm rủi ro trước khi mở rộng.
