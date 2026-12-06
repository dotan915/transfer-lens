import asyncio
import json

from src.eval.run_eval import run
from src.risk_engine.case_store import CaseStore
from src.risk_engine.tier2_llm import LLMSettings, ProviderResponse, _mock


def settings(limit):
    return LLMSettings(
        "gemini", model="test", api_key="fixture-key", gemini_daily_limit=limit,
        gemini_demo_reserve=0, gemini_min_interval=0,
    )


def test_resume_uses_saved_cases_and_pauses_at_daily_limit(tmp_path, monkeypatch):
    requests = []

    async def provider(config, prompt, payload):
        requests.append(json.loads(payload)["masked_text"])
        response = await _mock(config, prompt, payload)
        return ProviderResponse(response.text, 10, 5)

    monkeypatch.setattr("src.risk_engine.tier2_llm._gemini", provider)
    monkeypatch.setattr("src.eval.run_eval.default_store", lambda: CaseStore(tmp_path / "data"))
    report_dir = tmp_path / "reports"
    first = asyncio.run(run(settings(2), "baseline", 1, report_dir))
    second = asyncio.run(run(settings(2), "baseline", 20, report_dir))
    assert first["completed_cases"] == 1
    assert first["paused_reason"] == "run_budget"
    assert second["completed_cases"] == 2
    assert second["paused_reason"] == "daily_quota"
    assert second["retry_at_utc"]
    assert len(requests) == len(set(requests)) == 2
    assert not (report_dir / "baseline_prompt_report.json").exists()


def test_eval_records_503_and_stops_after_two_consecutive_provider_failures(tmp_path, monkeypatch):
    class Unavailable(Exception):
        code = 503

    async def provider(*_args):
        raise Unavailable()

    monkeypatch.setattr("src.risk_engine.tier2_llm._gemini", provider)
    monkeypatch.setattr("src.eval.run_eval.default_store", lambda: CaseStore(tmp_path / "data"))
    report = asyncio.run(run(settings(5), "baseline", 20, tmp_path / "reports"))
    assert report["completed_cases"] == 2
    assert report["provider_requests_saved"] == 2
    assert report["paused_reason"] == "provider_error"
    assert report["provider_http_status"] == 503
