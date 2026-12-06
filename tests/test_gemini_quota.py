import asyncio
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone

from src.risk_engine.pii_masker import mask_pii
from src.risk_engine.quota import GeminiQuota
from src.risk_engine.tier2_llm import LLMSettings, ProviderResponse, _mock, evaluate_message


def test_eval_leaves_reserved_slots_and_resets_at_pacific_midnight(tmp_path):
    quota = GeminiQuota(tmp_path / "quota.sqlite3", daily_limit=3, eval_reserve=1, min_interval=0)
    now = datetime(2026, 12, 4, 7, 59, tzinfo=timezone.utc)
    assert quota.reserve("eval", now) is None
    assert quota.reserve("eval", now) is None
    block = quota.reserve("eval", now)
    assert block.reason == "eval_reserve"
    assert block.retry_at == datetime(2026, 12, 4, 8, tzinfo=timezone.utc)
    assert quota.reserve("live", now) is None
    assert quota.reserve("live", now).reason == "daily_quota"
    assert quota.reserve("eval", block.retry_at) is None


def test_interval_is_shared_and_applies_across_the_day_boundary(tmp_path):
    quota = GeminiQuota(tmp_path / "quota.sqlite3", daily_limit=20, eval_reserve=4, min_interval=15)
    now = datetime(2026, 7, 4, 6, 59, 55, tzinfo=timezone.utc)
    assert quota.reserve("live", now) is None
    blocked = quota.reserve("eval", now + timedelta(seconds=10))
    assert blocked.reason == "throttled"
    assert blocked.retry_at == now + timedelta(seconds=15)
    assert quota.reserve("eval", blocked.retry_at) is None


def test_concurrent_process_connections_cannot_exceed_daily_limit(tmp_path):
    quota = GeminiQuota(tmp_path / "quota.sqlite3", daily_limit=3, eval_reserve=0, min_interval=0)
    with ThreadPoolExecutor(max_workers=8) as pool:
        results = list(pool.map(quota.reserve, ["live"] * 8))
    assert results.count(None) == 3
    assert all(result.reason == "daily_quota" for result in results if result is not None)


def test_live_cache_still_works_after_quota_but_benchmark_does_not_use_it(tmp_path, monkeypatch):
    attempts = []

    async def fake_provider(settings, prompt, payload):
        attempts.append(payload)
        mock_result = await _mock(settings, prompt, payload)
        return ProviderResponse(mock_result.text, 5, 4)

    monkeypatch.setattr("src.risk_engine.tier2_llm._gemini", fake_provider)
    settings = LLMSettings(
        "gemini", model="test", api_key="fixture-key", gemini_daily_limit=1,
        gemini_demo_reserve=0, gemini_min_interval=0,
    )
    path = tmp_path / "quota.sqlite3"
    masked = mask_pii("Trả tiền học phí")
    first = asyncio.run(evaluate_message(masked, settings, quota_path=path))
    cached = asyncio.run(evaluate_message(masked, settings, quota_path=path))
    benchmark = asyncio.run(evaluate_message(masked, settings, workload="eval", quota_path=path))
    assert first.request_sent and first.usage_available
    assert cached.cache_hit and cached.result == first.result
    assert not cached.request_sent and not cached.usage_available
    assert benchmark.failure == "daily_quota"
    assert len(attempts) == 1


def test_google_quota_response_stops_further_requests_until_reset(tmp_path, monkeypatch):
    class LimitError(Exception):
        code = 429

    async def exhausted(*_args):
        raise LimitError()

    monkeypatch.setattr("src.risk_engine.tier2_llm._gemini", exhausted)
    path = tmp_path / "quota.sqlite3"
    masked = mask_pii("Thanh toán đơn")
    settings = LLMSettings("gemini", model="test", api_key="fixture-key")
    first = asyncio.run(evaluate_message(masked, settings, quota_path=path))
    second = asyncio.run(evaluate_message(masked, settings, quota_path=path))
    assert first.request_sent and first.failure == "provider_quota"
    assert not second.request_sent and second.failure == "provider_quota"
    assert second.retry_at == first.retry_at
