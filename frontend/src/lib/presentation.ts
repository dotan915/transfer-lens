import type { CaseStatus, RiskLevel } from "./api";

export const riskLabels: Record<RiskLevel, string> = {
  LOW: "Rủi ro thấp",
  MEDIUM: "Cần kiểm tra",
  HIGH: "Rủi ro cao",
  UNCERTAIN: "Chưa đủ dữ kiện",
};

export const statusLabels: Record<CaseStatus, string> = {
  OPEN: "Chờ xử lý",
  CONFIRMED_SCAM: "Đã xác nhận",
  FALSE_POSITIVE: "Cảnh báo nhầm",
  LOGGED: "Đã ghi nhận",
  UNDER_REVIEW: "Đang rà soát",
  PENDING_SUPERVISOR_APPROVAL: "Chờ giám sát duyệt",
  CONFIRMED_SCAM_WATCHLIST: "Đã thêm vào danh sách theo dõi",
  CONFIRMED_HARD_BLACKLIST: "Đã duyệt chặn cứng",
  FALSE_POSITIVE_CLEARED: "Đã gỡ cảnh báo nhầm",
  DISPUTE_HANDED_OFF: "Đã tạo mã bàn giao",
};

export const signals: Record<string, string> = {
  WATCHLIST_MATCH: "Khớp danh sách theo dõi",
  PAYSIM_MODEL_ELEVATED: "Điểm PaySim vượt ngưỡng",
  NEW_RECIPIENT: "Người nhận mới",
  HIGH_RECENT_ACTIVITY: "Tần suất giao dịch cao",
  OVERNIGHT_HOUR: "Giao dịch vào giờ khuya",
  RC_A05_HARD_BLOCK: "Khớp danh sách A05 mô phỏng",
  RC_SUPERVISOR_HARD_BLOCK: "Giám sát viên đã duyệt chặn mô phỏng",
  RC_SIMO_WARNING: "Cảnh báo SIMO mô phỏng",
  RC_INTERNAL_WATCHLIST: "Khớp danh sách theo dõi nội bộ",
  RC_SMURFING_2345: "Nhiều giao dịch sát ngưỡng",
  RC_BIOMETRIC_STEPUP_2345: "Yêu cầu sinh trắc học mô phỏng",
  RC_COP_NAME_MISMATCH: "Tên người nhận lệch khi đối chiếu",
  RC_NEW_RECIPIENT_HIGH_AMT: "Người nhận mới và số tiền lớn",
  RC_TEXT_TOO_SHORT_SKIPPED: "Nội dung quá ngắn để phân tích",
  RC_LOCAL_SLM_FLAGGED: "Tín hiệu từ bộ phân loại cục bộ",
  RC_RAG_PATTERN_MATCH: "Khớp mẫu trong kho kịch bản",
  RC_AI_APP_SCAM_DETECTED: "AI ghi nhận dấu hiệu lừa đảo",
  RC_AI_INSUFFICIENT_CONTEXT: "Thiếu dữ kiện để kết luận",
  RC_AI_TIMEOUT_FALLBACK: "Mô hình phản hồi quá thời hạn",
  RC_AI_RESPONSE_FALLBACK: "Dùng kết quả dự phòng",
};

export const eventLabels: Record<string, string> = {
  CANCELLED_TRANSFER: "Người dùng hủy giao dịch",
  PROCEEDED_ANYWAY: "Người dùng tiếp tục chuyển",
  REPORTED_FALSE_POSITIVE: "Người dùng báo cảnh báo nhầm",
  REPORTED_SCAM: "Người dùng báo lừa đảo",
  CONFIRMED_SCAM: "Risk Ops xác nhận lừa đảo",
  FALSE_POSITIVE: "Risk Ops đánh dấu cảnh báo nhầm",
  EVALUATED: "Tạo kết quả đánh giá",
  START_REVIEW: "Bắt đầu rà soát",
  MARK_FALSE_POSITIVE: "Xác nhận cảnh báo nhầm",
  ADD_INTERNAL_WATCHLIST: "Xác nhận và thêm vào danh sách theo dõi",
  PROPOSE_HARD_BLACKLIST: "Đề xuất chặn cứng",
  APPROVE_HARD_BLACKLIST: "Giám sát viên duyệt chặn cứng",
  CREATE_DISPUTE_HANDOFF: "Tạo mã bàn giao mô phỏng",
  ENRICHMENT_STARTED: "Bắt đầu tạo tóm tắt",
  ENRICHMENT_COMPLETED: "Đã tạo tóm tắt",
  ENRICHMENT_FAILED: "Tạo tóm tắt gián đoạn",
};

export const inferenceLabels = {
  TIER1_ONLY: "Chỉ Tầng 1", LOCAL_SLM_RAG_ONPREM: "Mô hình cục bộ + kho mẫu",
  CLOUD_LLM_RAG_SYNC: "Mô hình trực tuyến + kho mẫu", FALLBACK_TIER1: "Dự phòng Tầng 1",
};

export const watchlistLabels = {
  A05_HARD_BLACKLIST: "A05 · Mô phỏng",
  SIMO_WARNING_LIST: "SIMO · Mô phỏng",
  INTERNAL_WATCHLIST: "Danh sách theo dõi nội bộ",
  SUPERVISOR_HARD_BLACKLIST: "Chặn nội bộ · Mô phỏng",
};

export const typologyLabels = {
  CLEAN: "Chưa phân loại gian lận", ATO_ANOMALY: "Bất thường tài khoản",
  APP_SCAM: "Dụ chuyển tiền", SANCTION_BLACKLIST: "Khớp danh sách chặn mô phỏng",
};

export const providerLabels = { mock: "Giả lập", gemini: "Gemini", groq: "Groq", deepseek: "DeepSeek", openai: "OpenAI" };

export const number = new Intl.NumberFormat("vi-VN", { maximumFractionDigits: 1 }).format;
export const money = new Intl.NumberFormat("vi-VN", { style: "currency", currency: "VND" }).format;
export const dollars = new Intl.NumberFormat("vi-VN", { style: "currency", currency: "USD" }).format;
export const percent = new Intl.NumberFormat("vi-VN", { style: "percent", maximumFractionDigits: 1 }).format;
export const time = new Intl.DateTimeFormat("vi-VN", {
  dateStyle: "short", timeStyle: "short", timeZone: "Asia/Ho_Chi_Minh",
}).format;

export const errorMessage = (error: unknown) => error instanceof Error ? error.message : "Có lỗi xảy ra. Thử lại.";
