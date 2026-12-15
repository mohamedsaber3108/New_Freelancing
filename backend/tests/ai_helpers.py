"""Shared doubles for the AI tests: a scripted adapter and a helper that switches an engine on."""

from __future__ import annotations

from apps.ai import adapters
from apps.ai.adapters import AdapterRequest, AdapterResponse
from apps.ai.adapters.base import Adapter
from apps.ai.models import AIEngineConfig, AIPricing


class FakeAdapter(Adapter):
    """Scripted adapter: each call pops the next item (a dict answer or an exception)."""

    name = "fake"

    def __init__(self, script, tokens=(100, 20, 0), is_available=True):
        self.script, self.tokens, self.is_available = list(script), tokens, is_available
        self.requests: list[AdapterRequest] = []

    def available(self):
        return self.is_available

    def call(self, req):
        self.requests.append(req)
        item = self.script.pop(0)
        if isinstance(item, Exception):
            raise item
        tin, tout, cached = self.tokens
        return AdapterResponse(
            data=item, model=req.model, tokens_in=tin, tokens_out=tout, tokens_cached=cached
        )


def enable(engine: str, script, *, tokens=(100, 20, 0), adapter_name="fake", **cfg) -> FakeAdapter:
    """Turn `engine` on with a scripted adapter and a price for its model. No network."""
    fake = FakeAdapter(script, tokens=tokens)
    adapters.register(adapter_name, fake)
    AIEngineConfig.objects.update_or_create(
        engine=engine,
        defaults={"adapter": adapter_name, "model": "m-small", "enabled": True, **cfg},
    )
    AIPricing.objects.update_or_create(
        model="m-small",
        defaults={"input_per_mtok": 1, "output_per_mtok": 5, "cached_input_per_mtok": "0.1"},
    )
    return fake


def reset():
    adapters.register("fake", FakeAdapter([]))
