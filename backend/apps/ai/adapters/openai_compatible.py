"""
OpenAI-compatible chat-completions adapter (httpx). This is the transport that used to live in
`providers.LLMProvider._call_llm`; both now share `chat()`. `httpx` is imported inside the
function so tests (and a missing install) never touch the network at import time.
"""

from __future__ import annotations

import json

from django.conf import settings

from apps.engine.breaker import CircuitBreaker

from .base import Adapter, AdapterError, AdapterRequest, AdapterResponse


def chat(system: str, user: str, *, max_tokens: int, model: str = "", json_mode: bool = False):
    """One chat-completions call. Returns (text, usage dict). Raises on any failure."""
    import httpx

    key = getattr(settings, "AI_API_KEY", "") or ""
    base_url = (getattr(settings, "AI_BASE_URL", "") or "https://api.openai.com/v1").rstrip("/")
    body = {
        "model": model or getattr(settings, "AI_MODEL", "") or "gpt-4o-mini",
        "messages": [
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ],
        "temperature": 0.3,
        "max_tokens": max_tokens,
    }
    if json_mode:
        body["response_format"] = {"type": "json_object"}

    def send():
        resp = httpx.post(
            f"{base_url}/chat/completions",
            headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
            json=body,
            timeout=getattr(settings, "AI_TIMEOUT_SECONDS", 12),
        )
        resp.raise_for_status()
        return resp.json()

    # Open circuit raises CircuitOpen; callers already fall back to the deterministic answer.
    data = CircuitBreaker("llm").call(send)
    content = (data.get("choices") or [{}])[0].get("message", {}).get("content", "").strip()
    if not content:
        raise RuntimeError("Empty LLM response")
    return content, data.get("usage") or {}


class OpenAICompatibleAdapter(Adapter):
    name = "openai_compatible"

    def available(self) -> bool:
        return bool(getattr(settings, "AI_API_KEY", ""))

    def call(self, req: AdapterRequest) -> AdapterResponse:
        system = req.system
        if req.schema is not None:
            system += "\n\nAnswer with one JSON object matching this JSON schema:\n" + json.dumps(
                req.schema
            )
        try:
            text, usage = chat(
                system,
                req.user,
                max_tokens=req.max_tokens,
                model=req.model,
                json_mode=req.schema is not None,
            )
        except Exception as exc:  # noqa: BLE001 - mapped to one error type for the gateway
            raise AdapterError(f"{type(exc).__name__}: {exc}") from exc
        data = text
        if req.schema is not None:
            try:
                data = json.loads(text)
            except ValueError as exc:
                raise AdapterError("answer is not JSON") from exc
        details = usage.get("prompt_tokens_details") or {}
        return AdapterResponse(
            data=data,
            model=req.model,
            tokens_in=int(usage.get("prompt_tokens") or 0),
            tokens_out=int(usage.get("completion_tokens") or 0),
            tokens_cached=int(details.get("cached_tokens") or 0),
        )
