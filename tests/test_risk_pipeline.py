import asyncio
import json

import pytest

from src.risk_engine.case_store import CaseConflict, CaseStore
from src.risk_engine.pipeline import RiskEngine
from src.risk_engine.schemas import FinalDecision, Tier2AIResult, TransactionInput
from src.risk_engine.tier2_llm import LLMSettings, ProviderResponse


@pytest.fixture
def store(tmp_path):
    (tmp_path / "watchlist.json").write_text(
        '[{"recipient_account": "000000000001", "source": "DEMO_SEED"}]', encoding="utf-8",
    )
    return CaseStore(tmp_path)


@pytest.fixture
def transaction():
    return TransactionInput(
        tx_id="TX-01", tx_type="PAYMENT", amount_vnd=25_000, hour=12,
        recipient_account="000000010101", is_new_recipient=False,
        recent_tx_count_1h=0, message_text="Trả tiền trà sữa", mode="TRANSFER_FLOW",
    )


def test_low_risk_skips_ai(store, transaction, monkeypatch):
    async def should_not_call(*_args):
        pytest.fail("Low-risk transfers must skip Tier 2")

    monkeypatch.setattr("src.risk_engine.pipeline.evaluate_message", should_not_call)
    decision = asyncio.run(RiskEngine(store, LLMSettings("mock")).evaluate(transaction))
    assert decision.final_risk_level == "LOW"
    assert decision.ux_action == "ALLOW"
    assert not decision.ai_attempted
    assert store.snapshot()[0][0].status == "LOGGED"


def test_watchlist_forces_high_even_when_mock_ai_reads_clean(store, transaction):
    transaction = transaction.model_copy(update={"recipient_account": "000000000001"})
    decision = asyncio.run(RiskEngine(store, LLMSettings("mock")).evaluate(transaction))
    assert decision.tier1.tier1_score == 100
    assert decision.tier1.is_watchlisted
    assert decision.tier2.risk_level == "LOW"
    assert decision.final_risk_level == "HIGH"
    assert decision.ux_action == "STEP_UP_HIGH_RISK"
    assert store.snapshot()[0][0].status == "OPEN"


def test_provider_timeout_uses_tier1_fallback(store, transaction, monkeypatch):
    async def delayed_response(*_args):
        await asyncio.sleep(10)
        pytest.fail("The provider should have been cancelled")

    monkeypatch.setattr("src.risk_engine.tier2_llm._gemini", delayed_response)
    transaction = transaction.model_copy(update={"recipient_account": "000000000001"})
    settings = LLMSettings("gemini", "test-model", "test-placeholder", timeout_seconds=0.01)
    decision = asyncio.run(RiskEngine(store, settings).evaluate(transaction))
    assert decision.fallback_triggered
    assert decision.tier2 is None
    assert decision.final_risk_level == "HIGH"
    assert decision.latency_ms < 2_000


def test_provider_only_receives_masked_content_and_unverified_quotes_fall_back(store, transaction, monkeypatch):
    async def reply(_settings, _prompt, payload):
        assert json.loads(payload) == {"masked_text": "Công an xác minh. Liên hệ [PHONE]."}
        output = Tier2AIResult(
            risk_level="HIGH", scam_category="IMPERSONATION_AUTHORITY", evidence_quotes=["Không có trong tin nhắn"],
            explanation_vi="Tin nhắn đáng ngờ.", recommended_action_vi="Kiểm tra người gửi.",
            ops_summary_vi="Nội dung đáng ngờ.\nChờ xác minh.", confidence=0.8,
        )
        return ProviderResponse(output.model_dump_json(), 42, 14)

    monkeypatch.setattr("src.risk_engine.tier2_llm._gemini", reply)
    transaction = transaction.model_copy(update={
        "message_text": "Công an xác minh. Liên hệ 0901234567.",
        "mode": "SCAM_CHECKER",
    })
    decision = asyncio.run(RiskEngine(store, LLMSettings("gemini", "test-model", "test-placeholder")).evaluate(transaction))
    assert decision.fallback_triggered and decision.usage_available
    assert decision.input_tokens == 42
    assert decision.final_risk_level == "UNCERTAIN"
    assert "0901234567" not in store.cases_path.read_text(encoding="utf-8")


def test_confirm_scam_updates_watchlist_and_retry_is_idempotent(store, transaction):
    suspicious = transaction.model_copy(update={
        "mode": "SCAM_CHECKER", "message_text": "Có dấu hiệu mạo danh công an để xác minh.",
    })
    engine = RiskEngine(store, LLMSettings("mock"))
    first = asyncio.run(engine.evaluate(suspicious))
    assert first.final_risk_level == "HIGH"
    assert FinalDecision.model_validate_json(first.model_dump_json()) == first
    confirmed = store.update_case_decision(first.case_id, "CONFIRMED_SCAM", "Trao đổi qua 0901234567.")
    assert confirmed.status == "CONFIRMED_SCAM"
    assert confirmed.history[-1].note == "Trao đổi qua [PHONE]."
    assert store.update_case_decision(first.case_id, "CONFIRMED_SCAM") == confirmed
    with pytest.raises(CaseConflict):
        store.update_case_decision(first.case_id, "FALSE_POSITIVE")
    assert asyncio.run(engine.evaluate(suspicious)) == first
    second = asyncio.run(engine.evaluate(transaction.model_copy(update={"tx_id": "TX-02"})))
    assert second.tier1.is_watchlisted and second.final_risk_level == "HIGH"


def test_false_positive_does_not_add_watchlist_entry(store, transaction):
    suspicious = transaction.model_copy(update={
        "mode": "SCAM_CHECKER", "message_text": "Có dấu hiệu mạo danh công an để xác minh.",
    })
    decision = asyncio.run(RiskEngine(store, LLMSettings("mock")).evaluate(suspicious))
    case = store.update_case_decision(decision.case_id, "FALSE_POSITIVE")
    assert case.status == "FALSE_POSITIVE"
    assert not any(row["recipient_account"] == transaction.recipient_account for row in store.snapshot()[1])
