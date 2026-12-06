import asyncio
import json
from types import SimpleNamespace

from src.risk_engine.pii_masker import mask_pii
from src.risk_engine.tier2_llm import LLMSettings, _mock, evaluate_message


def test_groq_uses_its_own_key(monkeypatch):
    monkeypatch.setattr("src.risk_engine.tier2_llm.load_dotenv", lambda *_args: None)
    monkeypatch.setenv("LLM_PROVIDER", "groq")
    monkeypatch.setenv("LLM_API_KEY", "gemini-test-key")
    monkeypatch.setenv("LLM_GROQ_API_KEY", "groq-test-key")
    monkeypatch.delenv("LLM_GROQ_MODEL", raising=False)
    settings = LLMSettings.from_environment()
    assert settings.provider == "groq"
    assert settings.model == "openai/gpt-oss-120b"
    assert settings.api_key == "groq-test-key"
    assert "groq-test-key" not in repr(settings)


def test_groq_sends_only_masked_text_to_its_official_endpoint(monkeypatch):
    settings = LLMSettings("groq", model="openai/gpt-oss-120b", api_key="groq-test-key")
    calls = []

    class Client:
        def __init__(self, **kwargs):
            assert kwargs["api_key"] == "groq-test-key"
            assert kwargs["base_url"] == "https://api.groq.com/openai/v1"
            assert kwargs["max_retries"] == 0
            self.chat = SimpleNamespace(completions=SimpleNamespace(create=self.create))

        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            return False

        async def create(self, *, model, response_format, messages, **kwargs):
            assert model == settings.model
            assert response_format["json_schema"]["strict"]
            assert response_format["json_schema"]["schema"]["additionalProperties"] is False
            payload = messages[1]["content"]
            assert json.loads(payload) == {"masked_text": "Nhắn tin cho [PHONE] về học phí."}
            calls.append(payload)
            reply = await _mock(settings, messages[0]["content"], payload)
            return SimpleNamespace(
                choices=[SimpleNamespace(message=SimpleNamespace(content=reply.text))],
                usage=SimpleNamespace(prompt_tokens=20, completion_tokens=10),
            )

    monkeypatch.setattr("src.risk_engine.tier2_llm.AsyncOpenAI", Client)
    result = asyncio.run(evaluate_message(mask_pii("Nhắn tin cho 0901234567 về học phí."), settings))
    assert len(calls) == 1
    assert result.result.risk_level == "LOW"
    assert result.request_sent and result.usage_available
    assert (result.input_tokens, result.output_tokens) == (20, 10)
