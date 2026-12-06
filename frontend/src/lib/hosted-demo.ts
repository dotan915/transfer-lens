import data from "./demo-data.json";
import { applyFintechPolicy, classifyInBrowser, retrievePatterns } from "./fintech-browser";
import type {
  ActorRole, AnalystAction, CaseQueue, CaseRecord, CaseStatus, DashboardSummary, Decision, HealthResponse, OpsAction,
  ScamPattern, TransactionInput, UserAction, WatchlistEntry,
} from "./api";

const storageKey = "transfer-lens-demo";
const previousStorageKey = "tin-hieu-demo-" + ["v", "1"].join("");
const seed: WatchlistEntry[] = ["000000000001", "000000000002"].map((recipient_account) => ({
  recipient_account, source: "DEMO_SEED",
}));
seed.push(
  {recipient_account:"000000002001",source:"DEMO_SEED",tier:"A05_HARD_BLACKLIST",simulated:true},
  {recipient_account:"000000002002",source:"DEMO_SEED",tier:"SIMO_WARNING_LIST",simulated:true},
  {recipient_account:"000000002003",source:"DEMO_SEED",tier:"INTERNAL_WATCHLIST",simulated:true},
);
type State = { cases: CaseRecord[]; watchlist: WatchlistEntry[]; patterns: ScamPattern[] };
const seedPatterns = data.patterns as ScamPattern[];
let session: State = { cases: [], watchlist: seed, patterns: seedPatterns };
let lastStored: string | null = null;
const hostedProvider = process.env.NEXT_PUBLIC_HOSTED_AI_PROVIDER === "deepseek"
  ? "deepseek" : process.env.NEXT_PUBLIC_HOSTED_GROQ === "1" ? "groq" : null;
const hostedEndpoint = "/api/guard_ai";
type HostedAssessment = { result: Decision["tier2"]; request_sent: boolean; provider?: Decision["llm_provider"] };

async function assessHosted(maskedText: string, patterns: ScamPattern[]): Promise<HostedAssessment> {
  try {
    const response = await fetch(hostedEndpoint, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        masked_text: maskedText,
        retrieved_patterns: patterns.map(({pattern_id, scam_category, description_vi}) => ({
          pattern_id, scam_category, description_vi: mask(description_vi).text,
        })),
      }),
      signal: AbortSignal.timeout(13_000),
    });
    if (response.ok) return await response.json() as HostedAssessment;
  } catch {
  }
  return { result: null, request_sent: false };
}

function read(): State {
  try {
    const saved = localStorage.getItem(storageKey) ?? localStorage.getItem(previousStorageKey);
    if (saved && saved !== lastStored) {
      const previous = JSON.parse(saved) as State;
      session = {...previous, patterns: previous.patterns ?? seedPatterns,
        watchlist: [...previous.watchlist, ...seed.filter(entry =>
          !previous.watchlist.some(row => row.recipient_account === entry.recipient_account))]};
      lastStored = saved;
    }
  } catch {
  }
  return session;
}

function save(state: State) {
  session = state;
  try {
    const serialized = JSON.stringify(state);
    localStorage.setItem(storageKey, serialized);
    lastStored = serialized;
  } catch {
  }
}

export function demoTier1(tx: TransactionInput, watchlist: WatchlistEntry[]): Decision["tier1"] {
  if (tx.recipient_account && watchlist.some((entry) => entry.recipient_account === tx.recipient_account)) {
    return { tier1_score: 100, tier1_level: "HIGH", is_watchlisted: true, should_call_ai: true, triggered_signals: ["WATCHLIST_MATCH"] };
  }
  const model = data.model;
  const triggered: string[] = [];
  let score = 0;
  if (tx.tx_type !== "PAYMENT") {
    const angle = tx.hour * (2 * Math.PI / 24);
    const features = [Math.log1p(tx.amount_vnd), Math.sin(angle), Math.cos(angle), Number(tx.tx_type === "CASH_OUT")].map(Math.fround);
    let margin = model.baseline;
    for (const tree of model.trees) {
      let node = tree[0];
      while (node.length > 1) node = tree[features[node[0]] <= node[1] ? node[2] : node[3]];
      margin += node[0];
    }
    score = 100 / (1 + Math.exp(-margin));
    if (score >= model.medium) triggered.push("PAYSIM_MODEL_ELEVATED");
    if (tx.hour < 6) triggered.push("OVERNIGHT_HOUR");
  }
  if (tx.is_new_recipient && tx.recipient_account) {
    score += model.new_recipient_points;
    triggered.push("NEW_RECIPIENT");
  }
  if (tx.recent_tx_count_1h >= 3) {
    score += model.recent_activity_points;
    triggered.push("HIGH_RECENT_ACTIVITY");
  }
  const level = score >= model.high ? "HIGH" : score >= model.medium ? "MEDIUM" : "LOW";
  return {
    tier1_score: Math.min(score, 100), tier1_level: level, is_watchlisted: false,
    should_call_ai: tx.mode === "SCAM_CHECKER" || level !== "LOW", triggered_signals: triggered,
  };
}

function mask(text: string) {
  const counts = { PHONE: 0, ID_CARD: 0, ACCOUNT: 0, EMAIL: 0 };
  const rules: [keyof typeof counts, RegExp, boolean?][] = [
    ["EMAIL", /[A-Z0-9.!#$%&'*+/=?^_`{|}~-]+@[A-Z0-9.-]+\.[A-Z]{2,}/gi],
    ["ACCOUNT", /((?:\b(?:stk|account)|số\s+tài\s+khoản|tài\s+khoản|số\s+tk)(?:\s+ngân\s+hàng)?[\s:#=]*)[0-9](?:[ .-]?[0-9]){7,15}(?![0-9])/gi, true],
    ["ACCOUNT", /(?<![0-9])[0-9](?:[ .-]?[0-9]){16,}(?![0-9])/g],
    ["PHONE", /(?<![0-9])(?:\+84|0084|0)[ .-]?[35789](?:[ .-]?[0-9]){8}(?![0-9])/g],
    ["ID_CARD", /(?<![0-9])(?:[0-9]{12}|[0-9]{9})(?![0-9])/g],
    ["ACCOUNT", /(?<![0-9])[0-9](?:[ .-]?[0-9]){7,15}(?![0-9])/g],
  ];
  for (const [key, pattern, retainPrefix] of rules) {
    text = text.replace(pattern, (_, prefix) => {
      counts[key] += 1;
      return `${retainPrefix ? prefix : ""}[${key}]`;
    });
  }
  return { text, counts };
}

function mockAssessment(text: string): NonNullable<Decision["tier2"]> {
  const cues: [string, RegExp, RegExp][] = [
    ["IMPERSONATION_AUTHORITY", /công an|cơ quan điều tra|vneid|hồ sơ công an/i, /xác minh|chuyển phí|tài khoản an toàn/i],
    ["FAKE_SHIPPER_DELIVERY", /shipper|đơn hàng|giao hàng/i, /phí kích hoạt|chuyển nhầm|phí xác minh/i],
    ["JOB_TASK_SCAM", /nhiệm vụ|cộng tác viên/i, /nạp tiền|rút hoa hồng|mở khóa/i],
    ["RELATIVE_EMERGENCY", /cấp cứu|tai nạn/i, /số lạ|số mới|đừng gọi|chuyển gấp/i],
    ["ACCOUNT_TAKEOVER_PHISHING", /tài khoản|ví điện tử/i, /mã otp|mã xác thực|phí mở khóa/i],
  ];
  for (const [category, first, second] of cues) {
    const a = first.exec(text);
    const b = second.exec(text);
    if (a && b) return {
      risk_level: "HIGH", scam_category: category, evidence_quotes: [a[0], b[0]],
      explanation_vi: "Tin nhắn có dấu hiệu gây áp lực hoặc yêu cầu xác minh bất thường.",
      recommended_action_vi: "Xác minh qua kênh chính thức trước khi chuyển tiền.",
      ops_summary_vi: "Tin nhắn khớp hai tín hiệu đáng ngờ.\nCần xác minh người gửi.", confidence: 0.95,
    };
  }
  const clean = /học phí|tiền thuê|tiền cọc|trả nợ|hóa đơn|trà sữa/i.exec(text);
  return {
    risk_level: clean ? "LOW" : "UNCERTAIN", scam_category: clean ? "CLEAN_TRANSACTION" : "INSUFFICIENT_INFO",
    evidence_quotes: clean ? [clean[0]] : [],
    explanation_vi: clean ? "Nội dung phù hợp với một khoản thanh toán thông thường." : "Tin nhắn chưa đủ thông tin để kết luận.",
    recommended_action_vi: "Kiểm tra lại người nhận trước khi chuyển tiền.",
    ops_summary_vi: "Không phát hiện cặp tín hiệu đáng ngờ.\nGiữ nguyên tín hiệu Tầng 1.", confidence: clean ? 0.7 : 0.45,
  };
}

async function evaluate(tx: TransactionInput): Promise<Decision> {
  const time = performance.now();
  const state = read();
  const existing = state.cases.find((row) => row.case_id === tx.tx_id);
  if (existing) return existing.decision;
  const masked = mask(tx.message_text);
  const { tier1, codes, auth } = applyFintechPolicy(tx, state.watchlist, () => demoTier1(tx, []));
  const transfer = tx.mode === "TRANSFER_FLOW";
  const short = transfer && tx.message_text.trim().length < 15;
  const local = !tier1.hard_block && transfer && !short && tx.realtime_ai_mode !== "HYBRID_CLOUD_LLM"
    ? classifyInBrowser(masked.text, state.patterns) : null;
  if (!tier1.hard_block && short) codes.push("RC_TEXT_TOO_SHORT_SKIPPED");
  const attempted = !tier1.hard_block && !short && !local && tier1.should_call_ai;
  const matches = attempted ? retrievePatterns(masked.text, state.patterns).map(({pattern}) => pattern) : [];
  const assessment: HostedAssessment = !attempted ? { result: null, request_sent: false } : hostedProvider
    ? await assessHosted(masked.text, matches)
    : { result: mockAssessment(masked.text), request_sent: false };
  const tier2 = assessment.result;
  const semantic = local?.local_risk_level ?? tier2?.risk_level;
  const level = semantic === "HIGH" ? "HIGH" :
    tier1.tier1_level === "LOW" && semantic === "MEDIUM" ? "MEDIUM" :
      tier1.tier1_level === "LOW" && !transfer && (!semantic || semantic === "UNCERTAIN")
        ? "UNCERTAIN" : tier1.tier1_level;
  const matched = local?.matched_pattern_ids ?? matches.map((item) => item.pattern_id);
  if (matched.length) codes.push("RC_RAG_PATTERN_MATCH");
  if (local && (semantic === "MEDIUM" || semantic === "HIGH")) codes.push("RC_LOCAL_SLM_FLAGGED");
  if (tier2 && (semantic === "MEDIUM" || semantic === "HIGH")) codes.push("RC_AI_APP_SCAM_DETECTED");
  if (semantic === "UNCERTAIN") codes.push("RC_AI_INSUFFICIENT_CONTEXT");
  if (attempted && !tier2) codes.push("RC_AI_RESPONSE_FALLBACK");
  const decision: Decision = {
    case_id: tx.tx_id, tier1, tier2, final_risk_level: level,
    ux_action: tier1.hard_block ? "HARD_BLOCK" : level === "HIGH" ? "STEP_UP_HIGH_RISK" : level === "LOW" ? "ALLOW" : "SOFT_WARNING",
    ai_attempted: attempted, llm_provider: attempted ? (assessment.provider ?? hostedProvider ?? "mock") : null,
    llm_request_sent: assessment.request_sent, llm_cache_hit: false, fallback_triggered: attempted && !tier2,
    latency_ms: Math.round(performance.now() - time), masked_text: masked.text, masked_counts: masked.counts,
    auth_requirement: auth, local_slm: local,
    reason_codes: codes, matched_pattern_ids: matched,
    async_ops_enrichment_status: "DISABLED",
    inference_path: local ? "LOCAL_SLM_RAG_ONPREM" : attempted ?
      tier2 ? "CLOUD_LLM_RAG_SYNC" : "FALLBACK_TIER1" : "TIER1_ONLY",
    fraud_typology: tier1.hard_block ? "SANCTION_BLACKLIST" : semantic === "HIGH" || semantic === "MEDIUM" ?
      "APP_SCAM" : tx.is_new_device || codes.includes("RC_SMURFING_2345") || codes.includes("RC_COP_NAME_MISMATCH") ?
      "ATO_ANOMALY" : "CLEAN",
  };
  const record: CaseRecord = {
    case_id: tx.tx_id, created_at: new Date().toISOString(), status: level === "HIGH" ? "OPEN" : "LOGGED",
    transaction: { ...tx, message_text: masked.text }, decision, history: [], recipient_history: [],
  };
  const latest = read();
  const completed = latest.cases.find((row) => row.case_id === tx.tx_id);
  if (completed) return completed.decision;
  const stored = audited(record, "EVALUATED", "SYSTEM", null);
  save({ ...latest, cases: [...latest.cases, stored] });
  return decision;
}

function audited(row: CaseRecord, action: string, actor: string, previous: CaseStatus | null, note = ""): CaseRecord {
  const audit = row.audit_log ?? [];
  return {...row, audit_log: [...audit, {sequence:audit.length+1, action, actor_role:actor,
    at:new Date().toISOString(), previous_status:previous, next_status:row.status, note:mask(note).text}]};
}

async function update(caseId: string, action: UserAction): Promise<CaseRecord> {
  const state = read();
  const row = state.cases.find((record) => record.case_id === caseId);
  if (!row) throw new Error("Không tìm thấy hồ sơ.");
  if (row.history.some((event) => event.action === action)) return row;
  if (action === "PROCEEDED_ANYWAY" && row.decision.ux_action === "HARD_BLOCK") throw new Error("Giao dịch mô phỏng đã bị chặn.");
  const status = action === "REPORTED_SCAM" && row.status === "LOGGED" ? "OPEN" : row.status;
  const updated = audited({
    ...row, status, history: [...row.history, { action, note: "", at: new Date().toISOString() }],
  }, action, "END_USER", row.status);
  save({ ...state, cases: state.cases.map((record) => record.case_id === caseId ? updated : record) });
  return updated;
}

const transitions: Record<OpsAction, [CaseStatus[], CaseStatus]> = {
  START_REVIEW: [["OPEN"], "UNDER_REVIEW"],
  MARK_FALSE_POSITIVE: [["OPEN","UNDER_REVIEW"], "FALSE_POSITIVE_CLEARED"],
  ADD_INTERNAL_WATCHLIST: [["OPEN","UNDER_REVIEW"], "CONFIRMED_SCAM_WATCHLIST"],
  PROPOSE_HARD_BLACKLIST: [["OPEN","UNDER_REVIEW"], "PENDING_SUPERVISOR_APPROVAL"],
  APPROVE_HARD_BLACKLIST: [["PENDING_SUPERVISOR_APPROVAL"], "CONFIRMED_HARD_BLACKLIST"],
};

async function decide(id: string, request: AnalystAction | OpsAction, note: string, actor: ActorRole = "RISK_ANALYST") {
  const action = request === "CONFIRMED_SCAM" ? "ADD_INTERNAL_WATCHLIST" :
    request === "FALSE_POSITIVE" ? "MARK_FALSE_POSITIVE" : request;
  if (actor !== (action === "APPROVE_HARD_BLACKLIST" ? "RISK_SUPERVISOR" : "RISK_ANALYST")) {
    throw new Error("Vai trò hiện tại không thể thực hiện thao tác này.");
  }
  const state = read();
  const row = state.cases.find(record => record.case_id === id);
  if (!row) throw new Error("Không tìm thấy hồ sơ.");
  const [from, to] = transitions[action];
  if (row.status === to && row.audit_log?.some(event => event.action === action)) return row;
  if (!from.includes(row.status)) throw new Error("Hồ sơ chưa ở trạng thái phù hợp.");
  const account = row.transaction.recipient_account;
  const approve = action === "APPROVE_HARD_BLACKLIST";
  const enroll = action === "ADD_INTERNAL_WATCHLIST";
  if ((approve || enroll || action === "PROPOSE_HARD_BLACKLIST") && !account) {
    throw new Error("Hồ sơ chưa có tài khoản người nhận giả lập.");
  }
  const current = state.watchlist.find(x => x.recipient_account === account);
  const additions: WatchlistEntry[] = approve && current?.tier !== "A05_HARD_BLACKLIST" ?
    [{recipient_account:account,source:"SUPERVISOR_APPROVAL",tier:"SUPERVISOR_HARD_BLACKLIST",simulated:true,case_id:id}] :
    enroll && !current ? [{recipient_account:account,source:"CONFIRMED_SCAM",tier:"INTERNAL_WATCHLIST",simulated:true,case_id:id}] : [];
  const watchlist = additions.length ? [...state.watchlist.filter(x => x.recipient_account !== account), ...additions] : state.watchlist;
  const updated = audited({...row, status:to}, action, actor, row.status, note);
  save({...state, cases:state.cases.map(record => record.case_id === id ? updated : record), watchlist});
  return updated;
}

async function handoff(id: string, actor: ActorRole) {
  if (actor !== "RISK_SUPERVISOR") throw new Error("Chỉ giám sát viên có thể tạo mã bàn giao mô phỏng.");
  const state = read();
  const row = state.cases.find(record => record.case_id === id);
  if (!row) throw new Error("Không tìm thấy hồ sơ.");
  if (row.dispute_handoff_id) return row;
  if (!["CONFIRMED_SCAM","CONFIRMED_SCAM_WATCHLIST","CONFIRMED_HARD_BLACKLIST"].includes(row.status)) {
    throw new Error("Cần xác nhận hồ sơ trước khi bàn giao.");
  }
  const day = new Date().toISOString().slice(0,10).replaceAll("-","");
  const updated = audited({...row,status:"DISPUTE_HANDED_OFF",
    dispute_handoff_id:"DISP-"+day+"-"+crypto.randomUUID().slice(0,8).toUpperCase()},
    "CREATE_DISPUTE_HANDOFF",actor,row.status);
  save({...state,cases:state.cases.map(record => record.case_id === id ? updated : record)});
  return updated;
}

async function savePattern(pattern: ScamPattern, actor: ActorRole) {
  if (actor !== "RISK_ANALYST") throw new Error("Chuyên viên mới có quyền cập nhật mẫu mô phỏng.");
  if (!/^[a-z\d_.-]{1,80}$/i.test(pattern.pattern_id) || !pattern.title.trim() ||
    !pattern.description_vi.trim() || !pattern.key_phrases.length ||
    pattern.key_phrases.some(value => !/[\p{L}\p{N}_]{2,}/u.test(value))) {
    throw new Error("Nhập mã mẫu, tiêu đề, mô tả và cụm từ có thể tra cứu.");
  }
  const state = read();
  const sanitized = {...pattern,title:mask(pattern.title).text,description_vi:mask(pattern.description_vi).text,
    key_phrases:pattern.key_phrases.map(phrase => mask(phrase).text),updated_by:actor,updated_at:new Date().toISOString()};
  save({...state,patterns:[...state.patterns.filter(row => row.pattern_id !== pattern.pattern_id),sanitized]});
  return sanitized;
}

async function cases(status = "", risk = ""): Promise<CaseQueue> {
  const state = read();
  const ordered = [...state.cases].reverse();
  return { watchlist: state.watchlist, cases: ordered
    .filter((row) => (status ? row.status === status : row.status !== "LOGGED") && (!risk || row.decision.final_risk_level === risk))
    .map((row) => ({ ...row, recipient_history: ordered
      .filter((candidate) => row.transaction.recipient_account && candidate.case_id !== row.case_id &&
        candidate.transaction.recipient_account === row.transaction.recipient_account)
      .slice(0, 5).map((candidate) => ({ case_id: candidate.case_id, created_at: candidate.created_at,
        risk_level: candidate.decision.final_risk_level, status: candidate.status })) })),
  };
}

const share = (numerator: number, denominator: number) => ({ numerator, denominator, rate: denominator ? numerator / denominator : null });

async function summary(): Promise<DashboardSummary> {
  const state = read();
  const all = state.cases;
  const risky = all.filter((row) => row.transaction.mode === "TRANSFER_FLOW" && row.decision.final_risk_level === "HIGH");
  const scoreTimes = all.map((row) => row.decision.latency_ms).sort((a, b) => a - b);
  const index = (scoreTimes.length - 1) * .95;
  const low = Math.floor(index), high = Math.ceil(index);
  const percentile = scoreTimes.length ? scoreTimes[low] + (index - low) * (scoreTimes[high] - scoreTimes[low]) : null;
  const riskCounts: DashboardSummary["live"]["risk_counts"] = {};
  const typologies: NonNullable<DashboardSummary["live"]["fraud_typologies"]> = {};
  for (const row of all) riskCounts[row.decision.final_risk_level] = (riskCounts[row.decision.final_risk_level] ?? 0) + 1;
  for (const row of all) {
    const kind = row.decision.fraud_typology ?? "CLEAN";
    typologies[kind] = (typologies[kind] ?? 0) + 1;
  }
  return {
    ...(data.reports as Omit<DashboardSummary, "live">),
    live: {
      total_cases: all.length, open_cases: all.filter((row) => row.status === "OPEN").length,
      watchlist_entries: state.watchlist.length, risk_counts: riskCounts,
      high_cancellation_rate: share(risky.filter((row) => row.history.some((event) => event.action === "CANCELLED_TRANSFER")).length, risky.length),
      reported_false_positive_rate: share(all.filter((row) => row.history.some((event) => event.action === "REPORTED_FALSE_POSITIVE")).length, all.length),
      fallback_rate: share(all.filter((row) => row.decision.fallback_triggered).length,
        all.filter((row) => row.decision.ai_attempted).length),
      p95_latency_ms: percentile,
      fraud_typologies: typologies,
      biometric_rate: share(all.filter(row => row.decision.auth_requirement === "BIOMETRIC_REQUIRED").length,
        all.filter(row => row.transaction.mode === "TRANSFER_FLOW").length),
    },
  };
}

export const demoApi = {
  async health(signal?: AbortSignal) {
    if (hostedProvider) {
      const response = await fetch(hostedEndpoint, { cache: "no-store", signal });
      if (!response.ok) throw new Error("Dịch vụ AI chưa sẵn sàng.");
      return await response.json() as HealthResponse;
    }
    return { status: "ok", provider: "mock", prompt_version: "refined" } as const;
  },
  evaluate,
  action: (id: string, action: UserAction) => update(id, action),
  decide,
  handoff,
  patterns: async () => read().patterns,
  savePattern,
  cases: (status = "", risk = "", _signal?: AbortSignal) => cases(status, risk),
  summary: (_signal?: AbortSignal) => summary(),
};
