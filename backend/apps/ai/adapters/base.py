"""Provider adapter contract. An adapter turns one prepared request into one answer."""

from __future__ import annotations

from dataclasses import dataclass, field


class AdapterError(Exception):
    """Transport or provider failure (no key, timeout, 5xx, unreadable answer)."""


@dataclass
class AdapterRequest:
    system: str  # stable part first: prompt, glossary. Cached by the provider where supported.
    user: str  # per-request part, redacted by the gateway
    schema: dict | None  # JSON schema for structured answers, None for plain text
    max_tokens: int
    model: str
    baseline: dict | str | None = None  # used only by the deterministic adapter


@dataclass
class AdapterResponse:
    data: dict | str
    model: str
    tokens_in: int = 0
    tokens_out: int = 0
    tokens_cached: int = 0
    meta: dict = field(default_factory=dict)


class Adapter:
    name = "base"
    supports_batch = False

    def available(self) -> bool:
        return False

    def call(self, req: AdapterRequest) -> AdapterResponse:  # pragma: no cover - interface
        raise NotImplementedError
