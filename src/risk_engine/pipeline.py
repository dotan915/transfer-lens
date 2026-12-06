"""Evaluate a transaction and record the resulting demo case."""

import asyncio
import argparse
import json
import os
from time import perf_counter

from . import reason_codes as reasons
from .case_store import CaseStore
from .local_slm_classifier import LocalSLMClassifier
from .pii_masker import mask_pii
from .quota import Workload
from .rag_retriever import PatternLibrary
from .schemas import AILevel, AnalystAction, CaseRecord, FinalDecision, RealtimeAIMode, TransactionInput, WatchlistTier
from .tier1_scorer import PROJECT_ROOT, score_fintech_transaction, score_transaction
from .tier2_llm import LLMSettings, PromptVersion, Tier2Evaluation, evaluate_message


UX_ACTIONS = {
    "LOW": "ALLOW", "MEDIUM": "SOFT_WARNING", "HIGH": "STEP_UP_HIGH_RISK", "UNCERTAIN": "SOFT_WARNING",
}
SHORT_TEXT_LIMIT = 15


def _merge_risk(base: AILevel, semantic: AILevel | None, scam_checker: bool, attempted: bool) -> AILevel:
    if semantic == "HIGH":
        return "HIGH"
    if base == "LOW" and semantic == "MEDIUM":
        return "MEDIUM"
    if base == "LOW" and scam_checker and attempted and semantic in {None, "UNCERTAIN"}:
        return "UNCERTAIN"
    return base


class RiskEngine:
    def __init__(
        self, store: CaseStore, settings: LLMSettings, *,
        default_mode: RealtimeAIMode | None = None, async_enrichment_enabled: bool = False,
    ):
        self.store = store
        self.settings = settings
        self.default_mode = default_mode
        self.async_enrichment_enabled = async_enrichment_enabled
        self.pattern_library = PatternLibrary(store.directory / "scam_patterns_kb.json")
        self.local_classifier = LocalSLMClassifier(self.pattern_library)

    async def analyze_cloud(self, masked, version: PromptVersion, workload: Workload = "live", *, use_rag: bool):
        matches = self.pattern_library.retrieve(masked.masked_text) if use_rag else []
        pattern_context = tuple({
            "pattern_id": match.pattern.pattern_id, "scam_category": match.pattern.scam_category,
            "description_vi": mask_pii(match.pattern.description_vi).masked_text,
        } for match in matches)
        args = {"retrieved_patterns": pattern_context} if matches else {}
        result = await evaluate_message(
            masked, self.settings, version, workload=workload,
            quota_path=self.store.directory / "llm_quota.sqlite3", **args,
        )
        return result, [match.pattern.pattern_id for match in matches]

    async def evaluate(
        self, transaction: TransactionInput, version: PromptVersion = "baseline", *,
        persist: bool = True, baseline: bool = False, workload: Workload = "live",
        simulated_watchlist: dict[str, WatchlistTier] | None = None,
        local_checker: bool = False,
    ) -> FinalDecision:
        started = perf_counter()
        effective_mode = transaction.realtime_ai_mode or self.default_mode
        if transaction.realtime_ai_mode != effective_mode:
            transaction = transaction.model_copy(update={"realtime_ai_mode": effective_mode})
        masked = mask_pii(transaction.message_text)
        safe_transaction = transaction.model_copy(update={"message_text": masked.masked_text})
        existing, watchlist = self.store.find_evaluation(safe_transaction) if persist else (None, {})
        if existing is not None:
            return existing
        if simulated_watchlist is not None and not persist:
            watchlist = simulated_watchlist
        tier1 = (
            score_fintech_transaction(transaction, watchlist) if effective_mode
            else score_transaction(transaction, set(watchlist))
        )
        codes = tier1.reason_codes.copy()
        local = None
        tier2 = Tier2Evaluation(None)
        matched_patterns = []
        path = "TIER1_ONLY"
        attempted = False
        check_message = transaction.mode == "SCAM_CHECKER"
        if not tier1.hard_block and not baseline:
            if effective_mode and not check_message and len(transaction.message_text.strip()) < SHORT_TEXT_LIMIT:
                codes.append(reasons.RC_TEXT_TOO_SHORT_SKIPPED)
            elif effective_mode == "LOCAL_SLM_ONLY" and (not check_message or local_checker):
                local = self.local_classifier.predict(masked.masked_text)
                matched_patterns = local.matched_pattern_ids
                if local.local_risk_level in {"HIGH", "MEDIUM"}:
                    codes.append(reasons.RC_LOCAL_SLM_FLAGGED)
                if local.local_risk_level == "UNCERTAIN":
                    codes.append(reasons.RC_AI_INSUFFICIENT_CONTEXT)
                path = "LOCAL_SLM_RAG_ONPREM"
            elif tier1.should_call_ai:
                attempted = True
                tier2, matched_patterns = await self.analyze_cloud(masked, version, workload, use_rag=bool(effective_mode))
                path = "CLOUD_LLM_RAG_SYNC" if tier2.result else "FALLBACK_TIER1"
                if not tier2.result and effective_mode:
                    codes.append(
                        reasons.RC_AI_TIMEOUT_FALLBACK if tier2.failure == "timeout"
                        else reasons.RC_AI_RESPONSE_FALLBACK
                    )
                elif tier2.result and effective_mode and tier2.result.risk_level == "UNCERTAIN":
                    codes.append(reasons.RC_AI_INSUFFICIENT_CONTEXT)
        if matched_patterns:
            codes.append(reasons.RC_RAG_PATTERN_MATCH)
        semantic = local.local_risk_level if local else tier2.result.risk_level if tier2.result else None
        final_level = _merge_risk(tier1.tier1_level, semantic, check_message, attempted or local is not None)
        typology = "CLEAN"
        if tier1.hard_block:
            typology = "SANCTION_BLACKLIST"
        elif effective_mode and semantic in {"HIGH", "MEDIUM"}:
            typology = "APP_SCAM"
            if tier2.result:
                codes.append(reasons.RC_AI_APP_SCAM_DETECTED)
        elif effective_mode and (
            transaction.is_new_device or reasons.RC_SMURFING_2345 in codes or reasons.RC_COP_NAME_MISMATCH in codes
        ):
            typology = "ATO_ANOMALY"
        queued = (
            self.async_enrichment_enabled and persist and path == "LOCAL_SLM_RAG_ONPREM" and final_level == "HIGH"
        )
        elapsed = (perf_counter() - started) * 1000

        decision = FinalDecision(
            case_id=transaction.tx_id, tier1=tier1, tier2=tier2.result,
            final_risk_level=final_level, ux_action="HARD_BLOCK" if tier1.hard_block else UX_ACTIONS[final_level],
            ai_attempted=attempted, llm_provider=self.settings.provider if attempted else None,
            fallback_triggered=attempted and tier2.result is None,
            llm_request_sent=tier2.request_sent, llm_cache_hit=tier2.cache_hit,
            llm_failure_reason=tier2.failure, llm_retry_at=tier2.retry_at,
            llm_validation_issue=tier2.validation_issue,
            llm_http_status=tier2.http_status,
            latency_ms=round(elapsed),
            input_tokens=tier2.input_tokens, output_tokens=tier2.output_tokens,
            usage_available=tier2.usage_available,
            masked_text=masked.masked_text, masked_counts=masked.masked_counts,
            fraud_typology=typology, auth_requirement=tier1.auth_requirement, reason_codes=codes,
            inference_path=path, matched_pattern_ids=matched_patterns, local_slm=local,
            async_ops_enrichment_status="QUEUED" if queued else "DISABLED", elapsed_ms=elapsed,
        )
        return self.store.save_evaluation(safe_transaction, decision) if persist else decision


def default_store() -> CaseStore:
    return CaseStore(PROJECT_ROOT / "data")


def configured_mode() -> RealtimeAIMode:
    mode = os.getenv("REALTIME_AI_MODE", "LOCAL_SLM_ONLY")
    if mode not in ("LOCAL_SLM_ONLY", "HYBRID_CLOUD_LLM"):
        raise ValueError("REALTIME_AI_MODE must be LOCAL_SLM_ONLY or HYBRID_CLOUD_LLM.")
    return mode


async def evaluate_transaction(transaction: TransactionInput, version: PromptVersion = "baseline") -> FinalDecision:
    settings = LLMSettings.from_environment()
    return await RiskEngine(default_store(), settings, default_mode=configured_mode()).evaluate(transaction, version)


def update_case_decision(case_id: str, analyst_action: AnalystAction, note: str = "") -> CaseRecord:
    return default_store().update_case_decision(case_id, analyst_action, note)


async def demo(mode: RealtimeAIMode) -> None:
    transaction = TransactionInput(
        tx_id="DEMO-01", tx_type="TRANSFER", amount_vnd=25_000_001, hour=12, recipient_account="000000003001",
        is_new_recipient=False, recent_tx_count_1h=0,
        message_text="Tin nhắn tự xưng công an yêu cầu xác minh và chuyển tiền qua số 0900000123.", mode="TRANSFER_FLOW",
        realtime_ai_mode=mode,
    )
    result = await RiskEngine(default_store(), LLMSettings(provider="mock")).evaluate(transaction, persist=False)
    print(json.dumps(result.model_dump(mode="json"), indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Run the simulated transfer engine without a live provider key.")
    parser.add_argument("--mode", choices=("LOCAL_SLM_ONLY", "HYBRID_CLOUD_LLM"), default="LOCAL_SLM_ONLY")
    asyncio.run(demo(parser.parse_args().mode))
