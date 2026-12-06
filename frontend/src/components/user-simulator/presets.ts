import type { RiskLevel, TransactionInput } from "@/lib/api";

export type Draft = Omit<TransactionInput, "tx_id" | "amount_vnd"> & { amount_vnd: string };

function scenario(receive: Partial<Draft>): Draft {
  return {
    tx_type: "TRANSFER", amount_vnd: "250000", recipient_account: "", hour: 13,
    is_new_recipient: false, recent_tx_count_1h: 0, message_text: "", mode: "TRANSFER_FLOW",
    realtime_ai_mode: "LOCAL_SLM_ONLY",
    ...receive,
  };
}

export const presets: { name: string; context: string; level: RiskLevel; draft: Draft }[] = [
  {
    name: "Thanh toán quen thuộc", context: "Hóa đơn đã đối chiếu", level: "LOW",
    draft: scenario({
      tx_type: "PAYMENT", amount_vnd: "125000", recipient_account: "000000020001",
      message_text: "Tháng này, thanh toán theo hóa đơn điện đã đối chiếu.",
    }),
  },
  {
    name: "Giả danh công an", context: "Yêu cầu chuyển tiền xác minh", level: "HIGH",
    draft: scenario({
      recipient_account: "000000020003", amount_vnd: "26200000", hour: 2, is_new_recipient: true,
      recent_tx_count_1h: 3,
      message_text: "Người lạ tự xưng là công an yêu cầu xác minh qua tài khoản an toàn. Số liên hệ giả lập 0900000123.",
    }),
  },
  {
    name: "Tin nhắn giả shipper", context: "Kiểm tra tin nhắn và che PII", level: "HIGH",
    draft: scenario({
      mode: "SCAM_CHECKER", tx_type: "PAYMENT", amount_vnd: "0", recipient_account: "000000020004",
      message_text: "Người tự xưng shipper đòi phí kích hoạt để giao đơn tôi chưa đặt. Liên hệ 0900000124.",
    }),
  },
  {
    name: "Giao dịch lặp sát ngưỡng", context: "Tín hiệu hành vi mô phỏng", level: "HIGH",
    draft: scenario({
      recipient_account: "000000020008", amount_vnd: "9800000", recent_tx_count_1h: 3,
      daily_cumulative_amount_vnd: 29_400_000, recent_near_threshold_tx_count: 2, message_text: "Thanh toán theo lượt.",
    }),
  },
  {
    name: "Lệch tên người nhận", context: "CoP mô phỏng", level: "MEDIUM",
    draft: scenario({tx_type:"PAYMENT",recipient_account:"000000020005",recipient_name_match_status:"PARTIAL_MISMATCH",
      message_text:"Người bán cung cấp thông tin để thanh toán hóa đơn."}),
  },
  {
    name: "Lời nhắn ngắn", context: "Bỏ qua phân tích văn bản", level: "LOW",
    draft: scenario({tx_type:"PAYMENT",recipient_account:"000000020006",message_text:"Gửi anh nhé"}),
  },
  {
    name: "Tài khoản cảnh báo SIMO", context: "Danh sách mô phỏng", level: "MEDIUM",
    draft: scenario({tx_type:"PAYMENT",recipient_account:"000000002002",message_text:"Thanh toán hóa đơn đã đối chiếu."}),
  },
  {
    name: "Tài khoản chặn cứng A05", context: "Danh sách mô phỏng", level: "HIGH",
    draft: scenario({recipient_account:"000000002001",message_text:"Thanh toán mô phỏng."}),
  },
];
