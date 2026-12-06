import asyncio

import pytest

from src.risk_engine import reason_codes as reasons
from src.risk_engine.case_store import CaseConflict, CaseStore
from src.risk_engine.pipeline import RiskEngine
from src.risk_engine.rag_retriever import PatternLibrary
from src.risk_engine.schemas import ScamPattern, TransactionInput
from src.risk_engine.tier1_scorer import load_model, score_fintech_transaction
from src.risk_engine.tier2_llm import LLMSettings, Tier2Evaluation


def transfer(**changes):
    return TransactionInput.model_validate({
        "tx_id": "FIN-DEMO", "tx_type": "PAYMENT", "amount_vnd": 125_000,
        "hour": 12, "recipient_account": "000000009001", "is_new_recipient": False,
        "recent_tx_count_1h": 0, "message_text": "Thanh toán theo hóa đơn đã đối chiếu.",
        "mode": "TRANSFER_FLOW", "realtime_ai_mode": "LOCAL_SLM_ONLY", **changes,
    })


def evaluate(engine, transaction, **options):
    return asyncio.run(engine.evaluate(transaction, "refined", **options))


@pytest.mark.parametrize(("changes", "biometric"), [
    ({"amount_vnd": 10_000_000, "daily_cumulative_amount_vnd": 20_000_000}, False),
    ({"amount_vnd": 10_000_001}, True),
    ({"daily_cumulative_amount_vnd": 20_000_001}, True),
    ({"is_new_device": True}, True),
])
def test_simulated_authentication_boundaries(changes, biometric):
    decision = score_fintech_transaction(transfer(**changes), {})
    assert (decision.auth_requirement == "BIOMETRIC_REQUIRED") is biometric
    assert (reasons.RC_BIOMETRIC_STEPUP_2345 in decision.reason_codes) is biometric


def test_simulated_recipient_mismatch_and_near_threshold_activity():
    repeated = score_fintech_transaction(transfer(amount_vnd=9_800_000, recent_near_threshold_tx_count=2), {})
    assert repeated.tier1_level == "HIGH"
    assert reasons.RC_SMURFING_2345 in repeated.reason_codes
    close = score_fintech_transaction(transfer(recipient_name_match_status="PARTIAL_MISMATCH"), {})
    different = score_fintech_transaction(transfer(recipient_name_match_status="NO_MATCH"), {})
    assert (close.tier1_level, different.tier1_level) == ("MEDIUM", "HIGH")
    assert reasons.RC_COP_NAME_MISMATCH in different.reason_codes


def test_a05_takes_precedence_over_ai_and_simo_is_advisory(tmp_path, monkeypatch):
    engine = RiskEngine(CaseStore(tmp_path), LLMSettings("mock"))
    tx = transfer()

    def fail(*_args):
        pytest.fail("Hard block must short-circuit classification.")

    monkeypatch.setattr(engine.local_classifier, "predict", fail)
    decision = evaluate(engine, tx, persist=False, simulated_watchlist={tx.recipient_account: "A05_HARD_BLACKLIST"})
    assert decision.ux_action == "HARD_BLOCK"
    assert decision.reason_codes == [reasons.RC_A05_HARD_BLOCK]
    assert not decision.llm_request_sent and decision.inference_path == "TIER1_ONLY"
    warning = score_fintech_transaction(tx, {tx.recipient_account: "SIMO_WARNING_LIST"})
    assert warning.tier1_level == "MEDIUM" and not warning.hard_block


def test_local_path_never_calls_cloud_and_short_text_skips_classification(tmp_path, monkeypatch):
    engine = RiskEngine(CaseStore(tmp_path), LLMSettings("mock"), async_enrichment_enabled=True)
    engine.local_classifier.warm()
    load_model()

    async def no_cloud(*_args, **_kwargs):
        pytest.fail("The synchronous local transfer path must not call a cloud provider.")

    monkeypatch.setattr(engine, "analyze_cloud", no_cloud)
    decision = evaluate(engine, transfer(message_text="công an yêu cầu xác minh trước khi chuyển tiền, liên hệ 0900000123."))
    assert decision.inference_path == "LOCAL_SLM_RAG_ONPREM"
    assert decision.local_slm.local_risk_level == "HIGH"
    assert decision.local_slm.latency_ms < 50
    assert decision.async_ops_enrichment_status == "QUEUED"
    assert "[PHONE]" in decision.masked_text and not decision.llm_request_sent
    short = evaluate(engine, transfer(tx_id="FIN-SHORT", message_text="gửi anh nhé"), persist=False)
    assert short.local_slm is None and reasons.RC_TEXT_TOO_SHORT_SKIPPED in short.reason_codes


def test_rag_update_and_deactivation_take_effect_without_restarting(tmp_path):
    library = PatternLibrary(tmp_path / "patterns.json")
    text = "yêu cầu đóng phí sao lưu mã hồ sơ vườn cam"
    pattern = ScamPattern(
        pattern_id="PAT-NEW-DEMO", title="Mẫu mới giả lập", scam_category="OTHER_SUSPICIOUS",
        key_phrases=[text], description_vi="Khoản phí bất thường để sao lưu hồ sơ.", risk_level="HIGH",
    )
    assert all(match.pattern.pattern_id != pattern.pattern_id for match in library.retrieve(text))
    library.add_or_update_pattern(pattern, "RISK_ANALYST")
    assert library.retrieve(text)[0].pattern.pattern_id == pattern.pattern_id
    engine = RiskEngine(CaseStore(tmp_path), LLMSettings("mock"))
    engine.local_classifier.library = library
    assert engine.local_classifier.predict(text).local_risk_level == "HIGH"
    library.add_or_update_pattern(pattern.model_copy(update={"status": "INACTIVE"}), "RISK_ANALYST")
    assert pattern.pattern_id not in engine.local_classifier.predict(text).matched_pattern_ids


def test_hybrid_hook_timeout_preserves_tier1(tmp_path, monkeypatch):
    engine = RiskEngine(CaseStore(tmp_path), LLMSettings("mock"))

    async def timeout(*_args, **_kwargs):
        return Tier2Evaluation(None, failure="timeout"), []

    monkeypatch.setattr(engine, "analyze_cloud", timeout)
    decision = evaluate(engine, transfer(
        realtime_ai_mode="HYBRID_CLOUD_LLM", recipient_name_match_status="NO_MATCH",
    ), persist=False)
    assert decision.final_risk_level == "HIGH" and decision.fallback_triggered
    assert reasons.RC_AI_TIMEOUT_FALLBACK in decision.reason_codes


def test_maker_checker_and_handoff_preserve_audit_and_block_subsequent_transfers(tmp_path):
    store = CaseStore(tmp_path)
    engine = RiskEngine(store, LLMSettings("mock"))
    tx = transfer(recipient_name_match_status="NO_MATCH")
    evaluate(engine, tx)
    with pytest.raises(CaseConflict):
        store.apply_ops_action(tx.tx_id, "APPROVE_HARD_BLACKLIST", "RISK_SUPERVISOR")
    review = store.apply_ops_action(tx.tx_id, "START_REVIEW", "RISK_ANALYST")
    assert review.status == "UNDER_REVIEW"
    pending = store.apply_ops_action(tx.tx_id, "PROPOSE_HARD_BLACKLIST", "RISK_ANALYST", "Liên hệ 0900000123.")
    assert pending.status == "PENDING_SUPERVISOR_APPROVAL"
    assert store.snapshot()[1] == []
    with pytest.raises(PermissionError):
        store.apply_ops_action(tx.tx_id, "APPROVE_HARD_BLACKLIST", "RISK_ANALYST")
    approved = store.apply_ops_action(tx.tx_id, "APPROVE_HARD_BLACKLIST", "RISK_SUPERVISOR")
    assert approved.status == "CONFIRMED_HARD_BLACKLIST"
    assert store.apply_ops_action(tx.tx_id, "APPROVE_HARD_BLACKLIST", "RISK_SUPERVISOR") == approved
    handed = store.create_dispute_handoff(tx.tx_id, "RISK_SUPERVISOR")
    assert handed.dispute_handoff_id.startswith("DISP-")
    assert store.create_dispute_handoff(tx.tx_id, "RISK_SUPERVISOR") == handed
    assert [entry.sequence for entry in handed.audit_log] == [1, 2, 3, 4, 5]
    assert "[PHONE]" in handed.audit_log[2].note
    followup = evaluate(engine, tx.model_copy(update={"tx_id": "FIN-FOLLOWUP"}))
    assert followup.ux_action == "HARD_BLOCK"
    assert reasons.RC_SUPERVISOR_HARD_BLOCK in followup.reason_codes
    with pytest.raises(CaseConflict):
        store.add_user_action(followup.case_id, "PROCEEDED_ANYWAY")
