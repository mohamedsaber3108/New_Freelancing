"""P2: real LLM transport (OpenAI-compatible via httpx), env-gated, deterministic fallback."""
import sys
import types

import pytest
from django.test import override_settings

from apps.ai import providers

pytestmark = pytest.mark.unit


def _fake_httpx(response_json=None, raise_exc=None):
    """Build a fake `httpx` module whose post() returns response_json or raises."""
    mod = types.ModuleType("httpx")

    class _Resp:
        def raise_for_status(self):
            return None

        def json(self):
            return response_json or {}

    def _post(*args, **kwargs):
        if raise_exc:
            raise raise_exc
        return _Resp()

    mod.post = _post
    return mod


@override_settings(AI_PROVIDER="llm", AI_API_KEY="sk-test")
def test_llm_selected_when_configured():
    assert providers.get_provider().name == "llm"


def test_llm_not_selected_without_key():
    # Default settings: AI_PROVIDER=deterministic -> deterministic provider.
    assert providers.get_provider().name == "deterministic"


@override_settings(AI_PROVIDER="llm", AI_API_KEY="sk-test")
def test_llm_returns_model_content(monkeypatch):
    fake = _fake_httpx({"choices": [{"message": {"content": "Refined answer from model."}}]})
    monkeypatch.setitem(sys.modules, "httpx", fake)

    out = providers.get_provider().complete("summarize", context={"goal": "ship"})
    assert out == "Refined answer from model."


@override_settings(AI_PROVIDER="llm", AI_API_KEY="sk-test")
def test_llm_falls_back_to_deterministic_on_error(monkeypatch):
    fake = _fake_httpx(raise_exc=RuntimeError("network down"))
    monkeypatch.setitem(sys.modules, "httpx", fake)

    # complete() must NOT raise — it falls back to deterministic text using the fallback/context.
    out = providers.get_provider().complete("build an app",
                                            context={"goal": "build an app"},
                                            fallback="DETERMINISTIC FALLBACK")
    assert out == "DETERMINISTIC FALLBACK"


@override_settings(AI_PROVIDER="llm", AI_API_KEY="sk-test")
def test_refine_uses_model_but_preserves_on_failure(monkeypatch):
    # Success path: refine returns the model output.
    ok = _fake_httpx({"choices": [{"message": {"content": "Model-improved prose."}}]})
    monkeypatch.setitem(sys.modules, "httpx", ok)
    assert providers.refine("deterministic base", prompt="improve") == "Model-improved prose."

    # Failure path: refine returns the deterministic base unchanged.
    bad = _fake_httpx(raise_exc=RuntimeError("timeout"))
    monkeypatch.setitem(sys.modules, "httpx", bad)
    assert providers.refine("deterministic base", prompt="improve") == "deterministic base"
