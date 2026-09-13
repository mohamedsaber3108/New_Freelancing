"""
AI provider abstraction (same pattern as the payment gateway).

Design principle (locked decision): **AI enhances, it is never the sole source of truth.**
- `DeterministicProvider` is the DEFAULT. It needs no external API key, so the platform is
  fully correct and testable offline. Its "generation" is rule-based text over real context.
- `LLMProvider` is selected only when `AI_PROVIDER=llm` AND an API key is configured. Any error
  (missing key, network, timeout) falls back to the deterministic result — callers always get a
  valid answer.

Engines call `refine(deterministic_value, prompt, context)`: the provider may improve the text,
but the structured deterministic value is preserved as the source of truth.
"""

from __future__ import annotations

import logging

from django.conf import settings

logger = logging.getLogger(__name__)


class AIProvider:
    name = "base"

    def complete(
        self, prompt: str, *, context: dict | None = None, fallback: str = ""
    ) -> str:  # pragma: no cover - interface
        raise NotImplementedError

    def available(self) -> bool:
        return False


class DeterministicProvider(AIProvider):
    """Rule-based, offline, always-available. Produces grounded text from context."""

    name = "deterministic"

    def available(self) -> bool:
        return True

    def complete(self, prompt: str, *, context: dict | None = None, fallback: str = "") -> str:
        if fallback:
            return fallback
        ctx = context or {}
        goal = ctx.get("goal") or prompt.strip()
        bits = []
        if ctx.get("skills"):
            bits.append("skills in " + ", ".join(ctx["skills"][:4]))
        if ctx.get("budget"):
            bits.append(f"a budget around {ctx['budget']}")
        if ctx.get("timeline"):
            bits.append(f"a {ctx['timeline']} timeline")
        detail = ("; noting " + "; ".join(bits)) if bits else ""
        return f'Here\'s my read on "{goal[:120]}"{detail}. I can help you take the next step.'


class LLMProvider(AIProvider):
    """
    Env-gated real LLM provider. Only used when configured; otherwise we never reach here.
    Falls back to the deterministic result on ANY failure so callers always get a valid answer.
    """

    name = "llm"

    def __init__(self):
        self._deterministic = DeterministicProvider()

    @property
    def _key(self) -> str:
        # Read at call time so env/override_settings is always respected.
        return getattr(settings, "AI_API_KEY", "") or ""

    def available(self) -> bool:
        return bool(self._key)

    def complete(self, prompt: str, *, context: dict | None = None, fallback: str = "") -> str:
        if not self.available():
            return self._deterministic.complete(prompt, context=context, fallback=fallback)
        try:
            # Real LLM call would go here (OpenAI/Anthropic/etc.), guarded by the key.
            # Kept as a safe stub: no network dependency is introduced into the default build.
            return self._call_llm(prompt, context)
        except Exception as exc:  # noqa: BLE001 - deliberate: never fail the request
            logger.warning("LLM provider failed, falling back to deterministic: %s", exc)
            return self._deterministic.complete(prompt, context=context, fallback=fallback)

    def _call_llm(self, prompt: str, context: dict | None) -> str:
        """
        OpenAI-compatible chat-completion call via httpx. Works with OpenAI, Azure OpenAI, and
        any compatible endpoint (set AI_BASE_URL). Short timeout; the caller wraps this in a
        try/except that falls back to deterministic output on any failure.
        """
        import httpx

        base_url = (getattr(settings, "AI_BASE_URL", "") or "https://api.openai.com/v1").rstrip("/")
        model = getattr(settings, "AI_MODEL", "") or "gpt-4o-mini"
        system = (
            "You are USAM's assistant. Enhance and clarify; be concise and grounded. "
            "Never invent facts, prices, or commitments."
        )
        ctx = context or {}
        user_content = prompt if not ctx else f"{prompt}\n\nContext: {ctx}"

        resp = httpx.post(
            f"{base_url}/chat/completions",
            headers={"Authorization": f"Bearer {self._key}", "Content-Type": "application/json"},
            json={
                "model": model,
                "messages": [
                    {"role": "system", "content": system},
                    {"role": "user", "content": user_content},
                ],
                "temperature": 0.3,
                "max_tokens": 400,
            },
            timeout=getattr(settings, "AI_TIMEOUT_SECONDS", 12),
        )
        resp.raise_for_status()
        data = resp.json()
        content = (data.get("choices") or [{}])[0].get("message", {}).get("content", "").strip()
        if not content:
            raise RuntimeError("Empty LLM response")
        return content


_PROVIDERS = {"deterministic": DeterministicProvider(), "llm": LLMProvider()}


def get_provider() -> AIProvider:
    """Select the configured provider; deterministic is the safe default."""
    name = getattr(settings, "AI_PROVIDER", "deterministic") or "deterministic"
    provider = _PROVIDERS.get(name, _PROVIDERS["deterministic"])
    return provider if provider.available() else _PROVIDERS["deterministic"]


def refine(deterministic_value: str, prompt: str = "", context: dict | None = None) -> str:
    """
    Enhance a deterministic string with the AI provider, preserving it as the fallback.
    The structured/deterministic result remains the source of truth; this only improves prose.
    """
    provider = get_provider()
    try:
        result = provider.complete(
            prompt or deterministic_value, context=context, fallback=deterministic_value
        )
        return result or deterministic_value
    except Exception:  # noqa: BLE001
        return deterministic_value
