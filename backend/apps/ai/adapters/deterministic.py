"""Deterministic adapter: no model, no network. Returns the engine's own baseline answer."""

from __future__ import annotations

from .base import Adapter, AdapterRequest, AdapterResponse


class DeterministicAdapter(Adapter):
    name = "deterministic"

    def available(self) -> bool:
        return True

    def call(self, req: AdapterRequest) -> AdapterResponse:
        return AdapterResponse(data=req.baseline if req.baseline is not None else {}, model="")
