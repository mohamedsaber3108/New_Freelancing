"""Adapter registry. Which adapter an engine uses is configuration (AIEngineConfig.adapter)."""

from __future__ import annotations

from .anthropic_adapter import AnthropicAdapter
from .base import Adapter, AdapterError, AdapterRequest, AdapterResponse
from .deterministic import DeterministicAdapter
from .openai_compatible import OpenAICompatibleAdapter

_ADAPTERS: dict[str, Adapter] = {
    "deterministic": DeterministicAdapter(),
    "openai_compatible": OpenAICompatibleAdapter(),
    "anthropic": AnthropicAdapter(),
}


def get(name: str) -> Adapter:
    """Unknown names fall back to the deterministic adapter (safe default)."""
    return _ADAPTERS.get(name, _ADAPTERS["deterministic"])


def register(name: str, adapter: Adapter) -> None:
    """Test helper and extension point."""
    _ADAPTERS[name] = adapter


__all__ = ["Adapter", "AdapterError", "AdapterRequest", "AdapterResponse", "get", "register"]
