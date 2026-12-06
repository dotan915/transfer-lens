"""Serve the hosted demo's second-tier assessment without storing case data."""

import asyncio
from http.server import BaseHTTPRequestHandler
import json
import os

from src.risk_engine.pii_masker import mask_pii
from src.risk_engine.tier2_llm import DEEPSEEK_MODEL, LLMSettings, evaluate_message


MAX_TEXT_LENGTH = 8_000
MAX_BODY_BYTES = 64_000


def settings() -> LLMSettings:
    deepseek_key = os.environ.get("LLM_DEEPSEEK_API_KEY", "")
    if deepseek_key:
        return LLMSettings(
            provider="deepseek", model=os.environ.get("LLM_DEEPSEEK_MODEL") or DEEPSEEK_MODEL,
            api_key=deepseek_key, timeout_seconds=9,
        )
    return LLMSettings(
        provider="groq", model="openai/gpt-oss-120b",
        api_key=os.environ.get("LLM_GROQ_API_KEY", ""), timeout_seconds=9,
    )


class handler(BaseHTTPRequestHandler):
    def _json(self, status, body):
        payload = json.dumps(body, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)

    def do_GET(self):
        configuration = settings()
        ready = bool(configuration.api_key)
        self._json(200 if ready else 503, {
            "status": "ok" if ready else "unavailable", "provider": configuration.provider, "prompt_version": "refined",
        })

    def do_POST(self):
        host = self.headers.get("Host", "")
        origin = self.headers.get("Origin")
        if origin and origin != f"https://{host}" and origin != f"http://{host}":
            self._json(403, {"error": "invalid_origin"})
            return
        if self.headers.get_content_type() != "application/json":
            self._json(415, {"error": "invalid_content_type"})
            return
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if length <= 0 or length > MAX_BODY_BYTES:
                raise ValueError
            body = json.loads(self.rfile.read(length))
            if not isinstance(body, dict) or not {"masked_text"} <= set(body) <= {"masked_text", "retrieved_patterns"}:
                raise ValueError
            text = body["masked_text"]
            if not isinstance(text, str) or len(text) > MAX_TEXT_LENGTH:
                raise ValueError
            patterns = body.get("retrieved_patterns", [])
            if not isinstance(patterns, list) or len(patterns) > 3:
                raise ValueError
            context = []
            for row in patterns:
                if not isinstance(row, dict) or set(row) != {"pattern_id", "scam_category", "description_vi"}:
                    raise ValueError
                if any(not isinstance(value, str) or len(value) > 360 for value in row.values()):
                    raise ValueError
                context.append({key: mask_pii(value).masked_text for key, value in row.items()})
        except (ValueError, RecursionError):
            self._json(400, {"error": "invalid_payload"})
            return

        masked = mask_pii(text)
        configuration = settings()
        assessment = asyncio.run(evaluate_message(masked, configuration, "refined", retrieved_patterns=tuple(context)))
        self._json(200, {
            "result": assessment.result.model_dump() if assessment.result else None,
            "request_sent": assessment.request_sent,
            "provider": configuration.provider,
        })
