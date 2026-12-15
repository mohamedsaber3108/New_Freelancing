"""
Anthropic adapter (official `anthropic` SDK, Messages API).

- Structured answers use `output_config.format` (json_schema).
- The system prompt is sent as a block with `cache_control: ephemeral`, so the stable prefix is
  cached by the provider; cached-token counts are read from `usage`.
- Message Batches: `submit_batch` / `fetch_batch` (50% cheaper, up to 24 h).

The SDK is imported inside `_client()` and the key is read from `ANTHROPIC_API_KEY` (settings).
No key is stored in code or tests; tests inject a fake client.
"""

from __future__ import annotations

import json

from django.conf import settings

from .base import Adapter, AdapterError, AdapterRequest, AdapterResponse


def _params(req: AdapterRequest) -> dict:
    params = {
        "model": req.model,
        "max_tokens": req.max_tokens,
        "system": [
            {"type": "text", "text": req.system, "cache_control": {"type": "ephemeral"}},
        ],
        "messages": [{"role": "user", "content": req.user}],
    }
    if req.schema is not None:
        params["output_config"] = {"format": {"type": "json_schema", "schema": req.schema}}
    return params


def _text(message) -> str:
    return "".join(
        getattr(b, "text", "") for b in (message.content or []) if getattr(b, "type", "") == "text"
    ).strip()


def _usage(message) -> tuple[int, int, int]:
    u = getattr(message, "usage", None)
    cached = int(getattr(u, "cache_read_input_tokens", 0) or 0)
    created = int(getattr(u, "cache_creation_input_tokens", 0) or 0)
    # Input tokens billed at the normal rate are `input_tokens`; cache reads are reported apart.
    return (
        int(getattr(u, "input_tokens", 0) or 0) + cached + created,
        int(getattr(u, "output_tokens", 0) or 0),
        cached,
    )


class AnthropicAdapter(Adapter):
    name = "anthropic"
    supports_batch = True

    def __init__(self, client=None):
        self._injected = client

    def available(self) -> bool:
        return self._injected is not None or bool(getattr(settings, "ANTHROPIC_API_KEY", ""))

    def _client(self):
        if self._injected is not None:
            return self._injected
        import anthropic

        return anthropic.Anthropic(
            api_key=settings.ANTHROPIC_API_KEY,
            timeout=getattr(settings, "AI_TIMEOUT_SECONDS", 12),
            max_retries=0,  # the gateway owns retries and fallbacks
        )

    def call(self, req: AdapterRequest) -> AdapterResponse:
        try:
            message = self._client().messages.create(**_params(req))
            text = _text(message)
            tin, tout, cached = _usage(message)
            data = json.loads(text) if req.schema is not None else text
        except Exception as exc:  # noqa: BLE001 - one error type for the gateway
            raise AdapterError(f"{type(exc).__name__}: {exc}") from exc
        return AdapterResponse(
            data=data, model=req.model, tokens_in=tin, tokens_out=tout, tokens_cached=cached
        )

    def stream(self, req: AdapterRequest):
        """Text answers streamed with the SDK's `messages.stream`; usage from the final message."""
        try:
            with self._client().messages.stream(**_params(req)) as stream:
                parts = []
                for piece in stream.text_stream:
                    parts.append(piece)
                    yield piece
                message = stream.get_final_message()
            tin, tout, cached = _usage(message)
        except Exception as exc:  # noqa: BLE001
            raise AdapterError(f"{type(exc).__name__}: {exc}") from exc
        return AdapterResponse(
            data="".join(parts),
            model=req.model,
            tokens_in=tin,
            tokens_out=tout,
            tokens_cached=cached,
        )

    def submit_batch(self, requests: dict[str, AdapterRequest]) -> str:
        """requests: custom_id -> request. Returns the provider batch id."""
        try:
            batch = self._client().messages.batches.create(
                requests=[{"custom_id": cid, "params": _params(r)} for cid, r in requests.items()]
            )
        except Exception as exc:  # noqa: BLE001
            raise AdapterError(f"{type(exc).__name__}: {exc}") from exc
        return batch.id

    def fetch_batch(self, batch_id: str, schema_aware: bool = True) -> dict | None:
        """custom_id -> AdapterResponse (or None for a failed item). None while still running."""
        client = self._client()
        try:
            batch = client.messages.batches.retrieve(batch_id)
            if getattr(batch, "processing_status", "") != "ended":
                return None
            out = {}
            for item in client.messages.batches.results(batch_id):
                result = item.result
                if getattr(result, "type", "") != "succeeded":
                    out[item.custom_id] = None
                    continue
                tin, tout, cached = _usage(result.message)
                text = _text(result.message)
                try:
                    data = json.loads(text) if schema_aware else text
                except ValueError:
                    out[item.custom_id] = None
                    continue
                out[item.custom_id] = AdapterResponse(
                    data=data,
                    model=result.message.model,
                    tokens_in=tin,
                    tokens_out=tout,
                    tokens_cached=cached,
                    meta={"batch": True},
                )
            return out
        except Exception as exc:  # noqa: BLE001
            raise AdapterError(f"{type(exc).__name__}: {exc}") from exc
