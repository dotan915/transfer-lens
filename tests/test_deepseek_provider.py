import asyncio
import json
from types import SimpleNamespace

from src.risk_engine.pii_masker import mask_pii
from src.risk_engine.tier2_llm import LLMSettings, _mock, evaluate_message


def test_deepseek_uses_its_key_and_sends_masked_json(monkeypatch):
    monkeypatch.setattr("src.risk_engine.tier2_llm.load_dotenv", lambda *_args: None)
    monkeypatch.setenv("LLM_PROVIDER", "deepseek")
    monkeypatch.setenv("LLM_DEEPSEEK_API_KEY", "deepseek-test-key")
    monkeypatch.setenv("LLM_OPENAI_BASE_URL", "https://stale-endpoint.invalid")
    monkeypatch.delenv("LLM_DEEPSEEK_MODEL", raising=False)
    settings = LLMSettings.from_environment()
    assert settings.model == "deepseek-flash"
    assert "deepseek-test-key" not in repr(settings)

    class Client:
        def __init__(self, **kwargs):
            assert kwargs["api_key"] == "deepseek-test-key"
            assert kwargs["base_url"] == "https://api.deepseek.com"
            self.chat = SimpleNamespace(completions=SimpleNamespace(create=self.create))

        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            return False

        async def create(self, *, response_format, messages, extra_body, **kwargs):
            assert response_format == {"type": "json_object"}
            assert extra_body == {"thinking": {"type": "disabled"}}
            assert json.loads(messages[1]["content"]) == {"masked_text": "Nhắn tin cho [PHONE] về học phí."}
            reply = await _mock(settings, messages[0]["content"], messages[1]["content"])
            return SimpleNamespace(
                choices=[SimpleNamespace(message=SimpleNamespace(content=reply.text))],
                usage=SimpleNamespace(prompt_tokens=20, completion_tokens=10),
            )

    monkeypatch.setattr("src.risk_engine.tier2_llm.AsyncOpenAI", Client)
    result = asyncio.run(evaluate_message(mask_pii("Nhắn tin cho 0901234567 về học phí."), settings))
    assert result.result.risk_level == "LOW"
    assert result.request_sent and result.usage_available
