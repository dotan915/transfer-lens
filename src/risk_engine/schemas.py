"""Input, result, and persistence contracts for the risk engine."""

from datetime import datetime
import re
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, field_validator, model_validator


RiskLevel = Literal["LOW", "MEDIUM", "HIGH"]
AILevel = Literal["LOW", "MEDIUM", "HIGH", "UNCERTAIN"]
ScamCategory = Literal[
    "IMPERSONATION_AUTHORITY", "FAKE_SHIPPER_DELIVERY", "JOB_TASK_SCAM", "RELATIVE_EMERGENCY",
    "ACCOUNT_TAKEOVER_PHISHING", "CLEAN_TRANSACTION", "INSUFFICIENT_INFO", "OTHER_SUSPICIOUS",
]
AnalystAction = Literal["CONFIRMED_SCAM", "FALSE_POSITIVE"]
UserAction = Literal["CANCELLED_TRANSFER", "PROCEEDED_ANYWAY", "REPORTED_FALSE_POSITIVE", "REPORTED_SCAM"]
OpsAction = Literal[
    "START_REVIEW", "MARK_FALSE_POSITIVE", "ADD_INTERNAL_WATCHLIST",
    "PROPOSE_HARD_BLACKLIST", "APPROVE_HARD_BLACKLIST",
]
ActorRole = Literal["RISK_ANALYST", "RISK_SUPERVISOR"]
RealtimeAIMode = Literal["LOCAL_SLM_ONLY", "HYBRID_CLOUD_LLM"]
WatchlistTier = Literal["A05_HARD_BLACKLIST", "SIMO_WARNING_LIST", "INTERNAL_WATCHLIST", "SUPERVISOR_HARD_BLACKLIST"]
CaseStatus = Literal[
    "LOGGED", "OPEN", "CONFIRMED_SCAM", "FALSE_POSITIVE", "UNDER_REVIEW",
    "PENDING_SUPERVISOR_APPROVAL", "CONFIRMED_SCAM_WATCHLIST", "CONFIRMED_HARD_BLACKLIST",
    "FALSE_POSITIVE_CLEARED", "DISPUTE_HANDED_OFF",
]
FailureReason = Literal[
    "daily_quota", "eval_reserve", "throttled", "provider_quota", "provider_config",
    "provider_error", "timeout", "invalid_response", "quota_store",
]
ValidationIssue = Literal["invalid_schema", "ungrounded_quote", "missing_quote", "uncertain_category"]
EvidenceQuote = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)]
Identifier = Annotated[str, StringConstraints(min_length=1, max_length=80, pattern=r"^[A-Za-z0-9_.-]+$")]


class Contract(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)


class TransactionInput(Contract):
    tx_id: Identifier
    tx_type: Literal["TRANSFER", "CASH_OUT", "PAYMENT"]
    amount_vnd: float = Field(ge=0, allow_inf_nan=False)
    hour: int = Field(ge=0, le=23)
    recipient_account: str = Field(pattern=r"^(?:[0-9]{8,16})?$")
    is_new_recipient: bool
    recent_tx_count_1h: int = Field(ge=0)
    message_text: str = Field(default="", max_length=8_000)
    mode: Literal["TRANSFER_FLOW", "SCAM_CHECKER"]
    daily_cumulative_amount_vnd: float = Field(default=0, ge=0, allow_inf_nan=False)
    is_new_device: bool = False
    recipient_name_match_status: Literal["EXACT_MATCH", "PARTIAL_MISMATCH", "NO_MATCH"] = "EXACT_MATCH"
    recent_near_threshold_tx_count: int = Field(default=0, ge=0)
    realtime_ai_mode: RealtimeAIMode | None = None

    @field_validator("recipient_account", mode="before")
    @classmethod
    def normalize_account(cls, value):
        return re.sub(r"[ -]", "", value.strip()) if isinstance(value, str) else value

    @model_validator(mode="after")
    def require_transfer_fields(self):
        if self.mode == "TRANSFER_FLOW" and (not self.recipient_account or self.amount_vnd <= 0):
            raise ValueError("A transfer requires a recipient account and a positive amount.")
        return self


class Tier1Result(Contract):
    tier1_score: float = Field(ge=0, le=100)
    tier1_level: RiskLevel
    is_watchlisted: bool
    triggered_signals: list[str]
    should_call_ai: bool
    watchlist_tier: WatchlistTier | None = None
    hard_block: bool = False
    reason_codes: list[str] = Field(default_factory=list)
    auth_requirement: Literal["OTP_STANDARD", "BIOMETRIC_REQUIRED"] = "OTP_STANDARD"


class ScamPattern(Contract):
    pattern_id: Identifier
    title: str = Field(min_length=1, max_length=100)
    scam_category: ScamCategory
    key_phrases: list[Annotated[str, StringConstraints(strip_whitespace=True, min_length=3, max_length=160)]] = Field(min_length=1, max_length=12)
    description_vi: str = Field(min_length=1, max_length=360)
    risk_level: Literal["MEDIUM", "HIGH"]
    status: Literal["ACTIVE", "INACTIVE"] = "ACTIVE"
    updated_by: str = Field(default="DEMO_SEED", max_length=80)
    updated_at: datetime | None = None

    @field_validator("key_phrases")
    @classmethod
    def require_searchable_phrases(cls, phrases: list[str]) -> list[str]:
        if any(re.search(r"\w{2,}", phrase) is None for phrase in phrases):
            raise ValueError("Each pattern phrase must contain a searchable word.")
        return phrases


class LocalSLMResult(Contract):
    local_scam_prob: float = Field(ge=0, le=1, allow_inf_nan=False)
    local_risk_level: AILevel
    matched_pattern_ids: list[str]
    scam_category: ScamCategory
    latency_ms: float


class Tier2AIResult(Contract):
    risk_level: AILevel
    scam_category: ScamCategory
    evidence_quotes: list[EvidenceQuote] = Field(max_length=3)
    explanation_vi: str = Field(min_length=1, max_length=280)
    recommended_action_vi: str = Field(min_length=1, max_length=170)
    ops_summary_vi: str = Field(min_length=1, max_length=320)
    confidence: float = Field(ge=0, le=1, allow_inf_nan=False)

    @field_validator("explanation_vi")
    @classmethod
    def limit_explanation(cls, value: str) -> str:
        if len(re.split(r"(?<=[.!?])\s+", value.strip())) > 2:
            raise ValueError("Expected at most two short sentences.")
        return value

    @field_validator("ops_summary_vi")
    @classmethod
    def require_two_summary_lines(cls, value: str) -> str:
        lines = value.strip().splitlines()
        if len(lines) != 2 or not all(line.strip() for line in lines):
            raise ValueError("Expected two nonempty Risk Ops summary lines.")
        return value


class FinalDecision(Contract):
    case_id: Identifier
    tier1: Tier1Result
    tier2: Tier2AIResult | None
    final_risk_level: AILevel
    ux_action: Literal["ALLOW", "SOFT_WARNING", "STEP_UP_HIGH_RISK", "HARD_BLOCK"]
    ai_attempted: bool
    llm_provider: Literal["gemini", "groq", "deepseek", "openai", "mock"] | None
    fallback_triggered: bool
    llm_request_sent: bool = False
    llm_cache_hit: bool = False
    llm_failure_reason: FailureReason | None = None
    llm_validation_issue: ValidationIssue | None = None
    llm_http_status: int | None = None
    llm_retry_at: datetime | None = None
    latency_ms: int = Field(ge=0)
    input_tokens: int = Field(ge=0)
    output_tokens: int = Field(ge=0)
    usage_available: bool
    masked_text: str
    masked_counts: dict[str, int]
    fraud_typology: Literal["CLEAN", "ATO_ANOMALY", "APP_SCAM", "SANCTION_BLACKLIST"] = "CLEAN"
    auth_requirement: Literal["OTP_STANDARD", "BIOMETRIC_REQUIRED"] = "OTP_STANDARD"
    reason_codes: list[str] = Field(default_factory=list)
    inference_path: Literal["TIER1_ONLY", "LOCAL_SLM_RAG_ONPREM", "CLOUD_LLM_RAG_SYNC", "FALLBACK_TIER1"] = "TIER1_ONLY"
    matched_pattern_ids: list[str] = Field(default_factory=list)
    async_ops_enrichment_status: Literal["DISABLED", "QUEUED", "RUNNING", "COMPLETED", "FAILED"] = "DISABLED"
    local_slm: LocalSLMResult | None = None
    elapsed_ms: float | None = None


class CaseEvent(Contract):
    action: AnalystAction | UserAction
    at: datetime
    note: str = ""


class AuditLogEntry(Contract):
    sequence: int = Field(ge=1)
    action: str
    actor_role: Literal["RISK_ANALYST", "RISK_SUPERVISOR", "END_USER", "SYSTEM"]
    at: datetime
    previous_status: CaseStatus | None
    next_status: CaseStatus
    note: str = ""


class CaseRecord(Contract):
    case_id: Identifier
    created_at: datetime
    status: CaseStatus
    transaction: TransactionInput
    decision: FinalDecision
    history: list[CaseEvent] = Field(default_factory=list)
    audit_log: list[AuditLogEntry] = Field(default_factory=list)
    async_ops_summary_vi: str | None = None
    dispute_handoff_id: str | None = None
