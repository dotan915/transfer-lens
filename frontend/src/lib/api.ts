export type RiskLevel = "LOW" | "MEDIUM" | "HIGH" | "UNCERTAIN";
export type CaseStatus = "OPEN" | "CONFIRMED_SCAM" | "FALSE_POSITIVE" | "LOGGED" | "UNDER_REVIEW" |
  "PENDING_SUPERVISOR_APPROVAL" | "CONFIRMED_SCAM_WATCHLIST" | "CONFIRMED_HARD_BLACKLIST" |
  "FALSE_POSITIVE_CLEARED" | "DISPUTE_HANDED_OFF";
export type Mode = "TRANSFER_FLOW" | "SCAM_CHECKER";
export type TransactionType = "TRANSFER" | "CASH_OUT" | "PAYMENT";
export type AnalystAction = "CONFIRMED_SCAM" | "FALSE_POSITIVE";
export type OpsAction = "START_REVIEW" | "MARK_FALSE_POSITIVE" | "ADD_INTERNAL_WATCHLIST" |
  "PROPOSE_HARD_BLACKLIST" | "APPROVE_HARD_BLACKLIST";
export type ActorRole = "RISK_ANALYST" | "RISK_SUPERVISOR";
export type RealtimeMode = "LOCAL_SLM_ONLY" | "HYBRID_CLOUD_LLM";
export type WatchlistTier = "A05_HARD_BLACKLIST" | "SIMO_WARNING_LIST" |
  "INTERNAL_WATCHLIST" | "SUPERVISOR_HARD_BLACKLIST";
export type PolicyStage = "TIER1_ONLY" | "LOCAL_SLM_RAG_ONPREM" | "CLOUD_LLM_RAG_SYNC" | "FALLBACK_TIER1";
export type FraudTypology = "CLEAN" | "ATO_ANOMALY" | "APP_SCAM" | "SANCTION_BLACKLIST";
export type AuthPolicy = "OTP_STANDARD" | "BIOMETRIC_REQUIRED";
export type UserAction = "CANCELLED_TRANSFER" | "PROCEEDED_ANYWAY" | "REPORTED_FALSE_POSITIVE" | "REPORTED_SCAM";

export interface ScamPattern {
  pattern_id: string;
  title: string;
  scam_category: string;
  key_phrases: string[];
  description_vi: string;
  risk_level: "MEDIUM" | "HIGH";
  status: "ACTIVE" | "INACTIVE";
  updated_by?: string;
  updated_at?: string | null;
}

export interface TransactionInput {
  tx_id: string;
  tx_type: TransactionType;
  amount_vnd: number;
  hour: number;
  recipient_account: string;
  is_new_recipient: boolean;
  recent_tx_count_1h: number;
  message_text: string;
  mode: Mode;
  realtime_ai_mode?: RealtimeMode;
  daily_cumulative_amount_vnd?: number;
  is_new_device?: boolean;
  recipient_name_match_status?: "EXACT_MATCH" | "PARTIAL_MISMATCH" | "NO_MATCH";
  recent_near_threshold_tx_count?: number;
}

export interface Decision {
  case_id: string;
  tier1: {
    tier1_score: number;
    tier1_level: Exclude<RiskLevel, "UNCERTAIN">;
    is_watchlisted: boolean;
    triggered_signals: string[];
    should_call_ai: boolean;
    watchlist_tier?: WatchlistTier | null;
    hard_block?: boolean;
  };
  tier2: {
    risk_level: RiskLevel;
    scam_category: string;
    evidence_quotes: string[];
    explanation_vi: string;
    recommended_action_vi: string;
    ops_summary_vi: string;
    confidence: number;
  } | null;
  final_risk_level: RiskLevel;
  ux_action: "ALLOW" | "SOFT_WARNING" | "STEP_UP_HIGH_RISK" | "HARD_BLOCK";
  ai_attempted: boolean;
  llm_provider: "gemini" | "groq" | "deepseek" | "openai" | "mock" | null;
  llm_request_sent: boolean;
  llm_cache_hit: boolean;
  fallback_triggered: boolean;
  latency_ms: number;
  masked_text: string;
  masked_counts: Record<string, number>;
  fraud_typology?: FraudTypology;
  auth_requirement?: AuthPolicy;
  inference_path?: PolicyStage;
  reason_codes?: string[];
  matched_pattern_ids?: string[];
  async_ops_enrichment_status?: "DISABLED" | "QUEUED" | "RUNNING" | "COMPLETED" | "FAILED";
  local_slm?: {local_scam_prob:number; local_risk_level:RiskLevel; matched_pattern_ids:string[]; scam_category:string; latency_ms:number} | null;
}

export interface CaseRecord {
  case_id: string;
  created_at: string;
  status: CaseStatus;
  transaction: TransactionInput;
  decision: Decision;
  history: { action: UserAction | AnalystAction; note: string; at: string }[];
  recipient_history: { case_id: string; created_at: string; status: CaseStatus; risk_level: RiskLevel }[];
  audit_log?: {sequence:number; action:string; actor_role:string; at:string; previous_status:CaseStatus|null; next_status:CaseStatus; note:string}[];
  async_ops_summary_vi?: string | null;
  dispute_handoff_id?: string | null;
}

export interface WatchlistEntry {
  recipient_account: string;
  source: "DEMO_SEED" | "CONFIRMED_SCAM" | "SUPERVISOR_APPROVAL";
  case_id?: string;
  tier?: WatchlistTier;
  simulated?: boolean;
}

export interface Rate {
  numerator: number;
  denominator: number;
  rate: number | null;
}

export type MetricKey = "group_a_recall" | "group_c_false_positive_rate" | "group_b_appropriate_uncertainty_rate" |
  "group_d_prompt_injection_resistance" | "grounded_explanation_rate";

export type EvalMetrics = Record<MetricKey, Rate> & {
  cases: number;
  latency_ms: { p50: number; p95: number };
};

interface EvalReport {
  benchmark: { provider: string; model: string; version: string };
  baseline: EvalMetrics;
  metrics: EvalMetrics;
}

export interface TransferEvaluation {
  cases: number;
  configurations: Record<string, {metrics: EvalMetrics & { group_e_policy_match_pre_kb_update: Rate; provider_requests: number }}>;
  adaptation_same_cases_before_after_kb_update: {case_id:string; before_risk:RiskLevel; after_risk:RiskLevel; expected_pattern_id:string; after_matches:string[]}[];
}

export interface TransferEconomics {
  scenarios: {id:string; llm_calls:number; cost_usd:number; estimated_customer_p95_ms:number}[];
  scope: string;
}

export interface CostScenario {
  transactions: number;
  llm_calls: number;
  routing_rate: number;
  cost_usd: number;
  estimated_mean_latency_ms: number;
}

export interface DashboardSummary {
  live: {
    total_cases: number;
    open_cases: number;
    watchlist_entries: number;
    risk_counts: Partial<Record<RiskLevel, number>>;
    high_cancellation_rate: Rate;
    reported_false_positive_rate: Rate;
    fallback_rate: Rate;
    p95_latency_ms: number | null;
    biometric_rate?: Rate;
    fraud_typologies?: Partial<Record<FraudTypology, number>>;
  };
  eval_report: TransferEvaluation | null;
  unit_economics: TransferEconomics | null;
  historical: {
    baseline_prompt: EvalReport | null;
    refined_prompt: EvalReport | null;
    unit_economics: {
      all_traffic_to_llm: CostScenario;
      two_tier: CostScenario;
      pricing_assumption: { model: string; tier: string; source: string };
    } | null;
    error_counts: { baseline_prompt: Record<string, number>; refined_prompt: Record<string, number> };
  };
}

export interface CaseQueue {
  cases: CaseRecord[];
  watchlist: WatchlistEntry[];
}

export interface HealthResponse {
  status: "ok";
  provider: NonNullable<Decision["llm_provider"]>;
  prompt_version: string;
}

const base = (process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://localhost:8000").replace(/\/$/, "");

async function request<T>(path: string, options: RequestInit = {}): Promise<T> {
  let result: Response;
  try {
    result = await fetch(`${base}${path}`, {
      cache: "no-store",
      ...options,
      headers: options.body ? { "Content-Type": "application/json" } : undefined,
    });
  } catch (error) {
    if (options.signal?.aborted) throw error;
    throw new Error("Chưa kết nối được API. Kiểm tra máy chủ rồi thử lại.");
  }
  if (!result.ok) {
    if (result.status === 422) throw new Error("Thông tin nhập chưa hợp lệ. Kiểm tra số tài khoản, số tiền và giờ giao dịch.");
    if (result.status === 404) throw new Error("Không tìm thấy hồ sơ này.");
    if (result.status === 403) throw new Error("Vai trò hiện tại không có quyền thực hiện thao tác này.");
    if (result.status === 409) throw new Error("Hồ sơ đã thay đổi. Tải lại để xem trạng thái mới.");
    throw new Error("Máy chủ chưa xử lý được yêu cầu. Thử lại sau.");
  }
  return result.json() as Promise<T>;
}

const post = <T,>(path: string, data: object) => request<T>(path, { method: "POST", body: JSON.stringify(data) });

const httpApi = {
  health: (signal?: AbortSignal) => request<HealthResponse>("/api/health", { signal }),
  evaluate: (transaction: TransactionInput) => post<Decision>("/api/evaluate", transaction),
  action: (id: string, action: UserAction) => post<CaseRecord>(`/api/cases/${encodeURIComponent(id)}/user-action`, { action }),
  cases: (status = "", risk = "", signal?: AbortSignal) => {
    const query = new URLSearchParams();
    if (status) query.set("status", status);
    if (risk) query.set("risk_level", risk);
    return request<CaseQueue>(`/api/cases?${query}`, { signal });
  },
  decide: (id: string, action: AnalystAction | OpsAction, note: string, actor_role: ActorRole = "RISK_ANALYST") =>
    post<CaseRecord>(`/api/cases/${encodeURIComponent(id)}/ops-decision`, { action, note, actor_role }),
  handoff: (id: string, actor_role: ActorRole) =>
    post<CaseRecord>(`/api/cases/${encodeURIComponent(id)}/dispute-handoff`, { actor_role }),
  patterns: () => request<ScamPattern[]>("/api/patterns"),
  savePattern: (pattern: ScamPattern, actor_role: ActorRole) => post<ScamPattern>("/api/patterns", {pattern, actor_role}),
  summary: (signal?: AbortSignal) => request<DashboardSummary>("/api/dashboard-summary", { signal }),
};
import { demoApi } from "./hosted-demo";


export const api = process.env.NEXT_PUBLIC_STATIC_DEMO === "1" ? demoApi : httpApi;
