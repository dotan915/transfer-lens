import data from "./demo-data.json";
import type { AuthPolicy, Decision, ScamPattern, TransactionInput, WatchlistEntry } from "./api";

const limit = 10_000_000;
const localWeights: Record<string, number[]> = data.text_model.terms;

export function applyFintechPolicy(
  tx: TransactionInput, watchlist: WatchlistEntry[], score: () => Decision["tier1"],
) {
  const entry = watchlist.find((row) => row.recipient_account === tx.recipient_account && tx.recipient_account);
  const tier = entry ? entry.tier ?? "INTERNAL_WATCHLIST" : null;
  const codes: string[] = [];
  const hard = tier === "A05_HARD_BLACKLIST" || tier === "SUPERVISOR_HARD_BLACKLIST";
  const auth: AuthPolicy = !hard && tx.mode === "TRANSFER_FLOW" &&
    (tx.amount_vnd > limit || (tx.daily_cumulative_amount_vnd ?? 0) > 20_000_000 || tx.is_new_device) ?
    "BIOMETRIC_REQUIRED" : "OTP_STANDARD";
  if (hard) {
    codes.push(tier === "A05_HARD_BLACKLIST" ? "RC_A05_HARD_BLOCK" : "RC_SUPERVISOR_HARD_BLOCK");
    const tier1: Decision["tier1"] = {
      tier1_score: 100, tier1_level: "HIGH", is_watchlisted: true, watchlist_tier: tier,
      hard_block: true, triggered_signals: ["WATCHLIST_MATCH"], should_call_ai: false,
    };
    return { tier1, codes, auth };
  }

  const tier1 = score();
  if (auth === "BIOMETRIC_REQUIRED") codes.push("RC_BIOMETRIC_STEPUP_2345");
  if (tier === "SIMO_WARNING_LIST") codes.push("RC_SIMO_WARNING");
  if (tier === "INTERNAL_WATCHLIST") codes.push("RC_INTERNAL_WATCHLIST");
  const transfer = tx.mode === "TRANSFER_FLOW";
  const repeated = transfer && tx.amount_vnd >= 8_000_000 && tx.amount_vnd < limit &&
    (tx.recent_near_threshold_tx_count ?? 0) >= 2;
  const nameMismatch = transfer && tx.recipient_name_match_status && tx.recipient_name_match_status !== "EXACT_MATCH";
  if (repeated) codes.push("RC_SMURFING_2345");
  if (nameMismatch) codes.push("RC_COP_NAME_MISMATCH");
  if (transfer && tx.is_new_recipient && tx.amount_vnd > limit) codes.push("RC_NEW_RECIPIENT_HIGH_AMT");
  if (tier === "INTERNAL_WATCHLIST" || repeated || (transfer && tx.recipient_name_match_status === "NO_MATCH")) {
    tier1.tier1_level = "HIGH";
  } else if (tier1.tier1_level === "LOW" && codes.some((code) => code !== "RC_BIOMETRIC_STEPUP_2345")) {
    tier1.tier1_level = "MEDIUM";
  }
  if (tier === "INTERNAL_WATCHLIST") tier1.tier1_score = 100;
  if (tier) tier1.triggered_signals.push("WATCHLIST_MATCH");
  tier1.is_watchlisted = tier !== null;
  tier1.watchlist_tier = tier;
  tier1.should_call_ai = tx.mode === "SCAM_CHECKER" || tier1.tier1_level !== "LOW";
  return { tier1, codes, auth };
}

function terms(text: string) {
  const words = text.toLowerCase().match(/[\p{L}\p{N}_]{2,}/gu) ?? [];
  const counts = new Map<string, number>();
  for (const term of [...words, ...words.slice(1).map((word, i) => words[i] + " " + word)]) {
    counts.set(term, (counts.get(term) ?? 0) + 1);
  }
  return counts;
}

function vector(counts: Map<string, number>, weight: (term: string) => number) {
  const values = new Map<string, number>();
  let sum = 0;
  for (const [term, count] of counts) {
    const value = weight(term) * (1 + Math.log(count));
    if (value) values.set(term, value);
    sum += value * value;
  }
  const norm = Math.sqrt(sum) || 1;
  for (const [term, value] of values) values.set(term, value / norm);
  return values;
}

let cachedPatterns: ScamPattern[] | undefined;
let indexed: { pattern: ScamPattern; values: Map<string, number> }[] = [];
let idf = new Map<string, number>();

export function retrievePatterns(text: string, patterns: ScamPattern[]) {
  if (cachedPatterns !== patterns) {
    const rows = patterns.filter((item) => item.status === "ACTIVE").flatMap((pattern) =>
      pattern.key_phrases.map((phrase) => ({pattern, words: terms(phrase)})));
    const frequency = new Map<string, number>();
    for (const {words} of rows) {
      for (const word of words.keys()) frequency.set(word, (frequency.get(word) ?? 0) + 1);
    }
    idf = new Map([...frequency].map(([word, count]) => [word, Math.log((1 + rows.length) / (1 + count)) + 1]));
    indexed = rows.map(({pattern, words}) => ({pattern, values: vector(words, (word) => idf.get(word) ?? 0)}));
    cachedPatterns = patterns;
  }
  const query = vector(terms(text), (word) => idf.get(word) ?? 0);
  const matches = new Map<string, {pattern: ScamPattern; score: number}>();
  for (const {pattern, values} of indexed) {
    let score = 0;
    for (const [term, v] of query) score += v * (values.get(term) ?? 0);
    if (score >= 0.32 && score > (matches.get(pattern.pattern_id)?.score ?? 0)) {
      matches.set(pattern.pattern_id, {pattern, score});
    }
  }
  return [...matches.values()].sort((a, b) => b.score - a.score ||
    a.pattern.pattern_id.localeCompare(b.pattern.pattern_id)).slice(0, 3);
}

export function classifyInBrowser(text: string, patterns: ScamPattern[]): NonNullable<Decision["local_slm"]> {
  const started = performance.now();
  const features = vector(terms(text), (term) => Object.hasOwn(localWeights, term) ? localWeights[term][0] : 0);
  let margin = data.text_model.intercept;
  for (const [term, weight] of features) margin += weight * localWeights[term][1];
  const probability = 1 / (1 + Math.exp(-margin));
  const matches = retrievePatterns(text, patterns);
  const first = matches[0];
  const level = first?.score >= 0.62 ? first.pattern.risk_level :
    first && probability >= 0.55 ? "MEDIUM" : probability <= 0.43 ? "LOW" : "UNCERTAIN";
  return {
    local_scam_prob: probability, local_risk_level: level, matched_pattern_ids: matches.map(({pattern}) => pattern.pattern_id),
    scam_category: first && (level === "HIGH" || level === "MEDIUM") ? first.pattern.scam_category :
      level === "LOW" ? "CLEAN_TRANSACTION" : "INSUFFICIENT_INFO",
    latency_ms: performance.now() - started,
  };
}
