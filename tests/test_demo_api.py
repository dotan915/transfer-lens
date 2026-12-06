from fastapi.testclient import TestClient

from src.api.main import create_app
from src.risk_engine.case_store import CaseStore
from src.risk_engine.tier2_llm import LLMSettings


def test_review_confirmation_updates_the_next_transfer_and_telemetry(tmp_path):
    client = TestClient(create_app(CaseStore(tmp_path), LLMSettings("mock")))
    assert client.get("/api/dashboard-summary").json()["live"]["high_cancellation_rate"]["rate"] is None
    transaction = {
        "tx_id": "API-01", "tx_type": "PAYMENT", "amount_vnd": 150_000,
        "hour": 13, "recipient_account": "000000020098", "is_new_recipient": True,
        "recent_tx_count_1h": 0, "mode": "SCAM_CHECKER",
        "message_text": "Tin nhắn tự xưng công an báo xác minh, số liên hệ 0900000120.",
    }
    decision = client.post("/api/evaluate", json=transaction)
    assert decision.status_code == 200
    assert decision.json()["final_risk_level"] == "HIGH"
    assert "[PHONE]" in decision.json()["masked_text"]
    queue = client.get("/api/cases?status=OPEN&risk_level=HIGH").json()
    assert [row["case_id"] for row in queue["cases"]] == ["API-01"]

    confirmation = client.post("/api/cases/API-01/ops-decision", json={"action": "CONFIRMED_SCAM"})
    assert confirmation.json()["status"] == "CONFIRMED_SCAM"
    assert client.get("/api/cases?status=OPEN").json()["cases"] == []
    assert client.get("/api/cases").json()["watchlist"][0]["recipient_account"] == "000000020098"

    repeat = {
        **transaction, "tx_id": "API-02", "mode": "TRANSFER_FLOW", "message_text": "Thanh toán hóa đơn.",
    }
    decision = client.post("/api/evaluate", json=repeat).json()
    assert decision["tier1"]["tier1_score"] == 100
    assert decision["tier1"]["is_watchlisted"]
    assert decision["final_risk_level"] == "HIGH"
    assert client.post("/api/cases/API-02/user-action", json={"action": "CANCELLED_TRANSFER"}).status_code == 200
    metrics = client.get("/api/dashboard-summary").json()
    assert metrics["live"]["total_cases"] == 2
    assert metrics["live"]["open_cases"] == 1
    assert metrics["live"]["watchlist_entries"] == 1
    assert metrics["live"]["high_cancellation_rate"] == {"numerator": 1, "denominator": 1, "rate": 1.0}
    assert metrics["historical"]["refined_prompt"]["metrics"]["cases"] == 80
    assert metrics["historical"]["error_counts"]["baseline_prompt"]
    assert client.get("/api/cases").json()["cases"][0]["recipient_history"][0]["case_id"] == "API-01"


def test_fintech_local_transfer_and_supervisor_approval(tmp_path, monkeypatch):
    monkeypatch.setenv("GUARD_RISK_ANALYST_TOKEN", "analyst-test-token")
    monkeypatch.setenv("GUARD_RISK_SUPERVISOR_TOKEN", "supervisor-test-token")
    analyst = {"Authorization": "Bearer analyst-test-token"}
    supervisor = {"Authorization": "Bearer supervisor-test-token"}
    with TestClient(create_app(CaseStore(tmp_path), LLMSettings("mock"), async_enrichment=True)) as client:
        transaction = {
            "tx_id": "API-MAKER-CHECKER", "tx_type": "TRANSFER", "amount_vnd": 26_200_000,
            "recipient_account": "000000020093", "is_new_recipient": True, "hour": 14,
            "recent_tx_count_1h": 0,
            "mode": "TRANSFER_FLOW", "realtime_ai_mode": "LOCAL_SLM_ONLY",
            "message_text": "Công an yêu cầu chuyển tiền vào tài khoản an toàn để xác minh ngay.",
        }
        first = client.post("/api/evaluate", json=transaction)
        assert first.status_code == 200
        assert first.json()["inference_path"] == "LOCAL_SLM_RAG_ONPREM"
        assert not first.json()["llm_request_sent"]
        assert first.json()["async_ops_enrichment_status"] == "QUEUED"
        case_list = client.get("/api/cases").json()
        assert case_list["cases"][0]["decision"]["async_ops_enrichment_status"] == "COMPLETED"
        url = "/api/cases/API-MAKER-CHECKER/ops-decision"
        proposal = {"action": "PROPOSE_HARD_BLACKLIST", "actor_role": "RISK_ANALYST"}
        approval = {"action": "APPROVE_HARD_BLACKLIST", "actor_role": "RISK_SUPERVISOR"}
        assert client.post(url, json=proposal).status_code == 403
        assert client.post(url, json=approval, headers=analyst).status_code == 403
        assert client.post(url, json=approval, headers=supervisor).status_code == 409
        assert client.post(url, json=proposal, headers=analyst).json()["status"] == "PENDING_SUPERVISOR_APPROVAL"
        assert all(row["recipient_account"] != transaction["recipient_account"]
                   for row in client.get("/api/cases").json()["watchlist"])
        record = client.post(url, json=approval, headers=supervisor).json()
        assert record["status"] == "CONFIRMED_HARD_BLACKLIST"
        assert record["audit_log"][-1]["action"] == "APPROVE_HARD_BLACKLIST"
        updated = client.post("/api/evaluate", json={**transaction, "tx_id": "API-AFTER-APPROVAL"}).json()
        assert updated["ux_action"] == "HARD_BLOCK"
        assert not updated["llm_request_sent"]
