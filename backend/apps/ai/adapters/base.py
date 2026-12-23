"""Provider adapter contract. An adapter turns one prepared request into one answer."""

from __future__ import annotations

from collections.abc import Iterator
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
    supports_embed = False

    def available(self) -> bool:
        return False

    def call(self, req: AdapterRequest) -> AdapterResponse:  # pragma: no cover - interface
        raise NotImplementedError

    def stream(self, req: AdapterRequest) -> Iterator[str]:
        """Yield the answer in pieces; the generator RETURNS the final AdapterResponse (full
        text and usage). The default asks for the whole answer at once, so every adapter works
        with `gateway.stream`; adapters with a real streaming API override it."""
        resp = self.call(req)
        yield resp.data if isinstance(resp.data, str) else str(resp.data)
        return resp

    def embed(self, texts: list[str], model: str) -> AdapterResponse:
        """Vectors for `texts` in `data` (list of list of float). Only if `supports_embed`."""
        raise AdapterError(f"adapter {self.name} has no embeddings endpoint")
