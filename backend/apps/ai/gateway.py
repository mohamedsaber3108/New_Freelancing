"""
The one place a model is called (steering ai-engines.md).

Resolution order for `structured()` / `complete()`:
  1. engine off (no enabled, non-deterministic config)  -> the deterministic baseline, no log row
  2. baseline is confident (engine says no model needed) -> the baseline
  3. cache hit                                           -> cached answer, cost 0
  4. budget reserve fails                                -> baseline, ai_status "budget_exceeded"
  5. configured model, then `fallback_model`; an invalid answer is retried once per model
  6. everything failed                                   -> baseline

The caller always passes the baseline it already computed, so a failed AI call can never break
the non-AI path: nothing here raises to the caller for a provider problem.

Personal data (phones, e-mails, IDs, IBANs, cards) is redacted from `user` before it leaves,
unless the call sets `allow_pii=True` (the user's own private drafting, opted in).
"""

from __future__ import annotations

import logging
import time
import uuid
from dataclasses import dataclass
from decimal import Decimal

from . import adapters, budget, cache, routing, tracing
from .adapters import AdapterError, AdapterRequest
from .models import AICall
from .redact import redact
from .schema import Field, SchemaError, to_json_schema, validate

logger = logging.getLogger("usam")


@dataclass
class CallSpec:
    engine: str
    purpose: str
    actor: object | None = None
    org_ref: str = ""
    input_schema_version: str = "1"
    max_output_tokens: int | None = None
    allow_pii: bool = False


@dataclass
class Result:
    data: object  # validated dict (structured) or text (complete); the baseline when not AI
    ai_status: str  # off | confident | cache | ok | budget_exceeded | no_pricing | unavailable |
    #                 invalid_output | error
    from_ai: bool = False
    call: AICall | None = None


def _log(spec: CallSpec, cfg, outcome: str, **kw) -> AICall:
    call = AICall.objects.create(
        engine=spec.engine,
        purpose=spec.purpose[:64],
        actor=spec.actor if getattr(spec.actor, "pk", None) else None,
        org_ref=spec.org_ref[:64],
        adapter=cfg.adapter,
        model=kw.pop("model", cfg.model),
        prompt_version=cfg.prompt_version,
        outcome=outcome,
        trace_id=uuid.uuid4().hex,
        **kw,
    )
    tracing.trace(call)
    return call


def _run(spec, **kw):
    try:
        return _run_inner(spec, **kw)
    except Exception:  # noqa: BLE001 - a failed AI call must never break the non-AI path
        logger.exception("ai gateway failure engine=%s", spec.engine)
        return Result(kw["baseline"], "error")


def _run_inner(spec, *, system, user, schema, baseline, payload_key, confident, check):
    cfg = routing.get_config(spec.engine)
    if not routing.is_live(cfg):
        return Result(baseline, "off")
    if confident:
        return Result(baseline, "confident", call=_log(spec, cfg, "confident"))

    ckey = cache.key(spec.engine, cfg.prompt_version, cfg.model, payload_key)
    hit = cache.get(ckey)
    if hit is not None:
        return Result(hit, "cache", True, _log(spec, cfg, "cache", cache_hit=True))

    adapter = adapters.get(cfg.adapter)
    if not adapter.available():
        return Result(baseline, "unavailable", call=_log(spec, cfg, "error"))

    clean_user = user if spec.allow_pii else redact(user)[0]
    max_tokens = spec.max_output_tokens or cfg.max_output_tokens
    models = [m for m in (cfg.model, cfg.fallback_model) if m]
    try:
        est = budget.cost_usd(cfg.model, budget.estimate_tokens(system + clean_user), max_tokens, 0)
        for m in models[1:]:
            budget.price_row(m)
    except budget.NoPricing:
        return Result(baseline, "no_pricing", call=_log(spec, cfg, "error"))
    reservation = budget.reserve(budget.scopes(spec.actor, spec.org_ref, spec.engine), est)
    if reservation is None:
        return Result(baseline, "budget_exceeded", call=_log(spec, cfg, "budget_exceeded"))

    json_schema = to_json_schema(schema) if schema is not None else None
    t0 = time.monotonic()
    tin = tout = tcached = 0
    actual = Decimal(0)
    status, answer, used_model = "error", None, cfg.model
    try:
        for model in models:
            req = AdapterRequest(system, clean_user, json_schema, max_tokens, model, baseline)
            for _attempt in range(2):  # an invalid answer is retried once per model
                try:
                    resp = adapter.call(req)
                except AdapterError as exc:
                    logger.warning("ai call failed engine=%s model=%s: %s", spec.engine, model, exc)
                    status = "error"
                    break  # transport trouble: next model, not a blind retry
                tin, tout, tcached = (
                    tin + resp.tokens_in,
                    tout + resp.tokens_out,
                    tcached + resp.tokens_cached,
                )
                if cfg.adapter != "deterministic":
                    actual += budget.cost_usd(
                        model, resp.tokens_in, resp.tokens_out, resp.tokens_cached
                    )
                try:
                    answer = validate(schema, resp.data) if schema is not None else _text(resp.data)
                    if check is not None:
                        check(answer)
                    status, used_model = "ok", model
                    break
                except (SchemaError, ValueError) as exc:
                    logger.warning("ai invalid output engine=%s: %s", spec.engine, exc)
                    status, answer = "invalid_output", None
            if status == "ok":
                break
    finally:
        budget.commit(reservation, actual)

    call = _log(
        spec,
        cfg,
        "ok" if status == "ok" else status,
        model=used_model,
        tokens_in=tin,
        tokens_out=tout,
        tokens_cached=tcached,
        cost_usd=actual,
        latency_ms=int((time.monotonic() - t0) * 1000),
    )
    if status != "ok":
        return Result(baseline, status, call=call)
    cache.set(ckey, answer, cfg.cache_ttl_s)
    return Result(answer, "ok", True, call)


def _text(data) -> str:
    if not isinstance(data, str) or not data.strip():
        raise SchemaError("empty text answer")
    return data.strip()


def structured(
    spec: CallSpec,
    *,
    system: str,
    user: str,
    schema: Field,
    baseline: dict,
    cache_input=None,
    confident: bool = False,
    check=None,
) -> Result:
    """Model answer validated against `schema`, or `baseline`. `check(answer)` may raise
    ValueError to reject a well-formed but unacceptable answer (counts as invalid output)."""
    key = cache.normalise(cache_input if cache_input is not None else user)
    return _run(
        spec,
        system=system,
        user=user,
        schema=schema,
        baseline=baseline,
        payload_key=key,
        confident=confident,
        check=check,
    )


def complete(
    spec: CallSpec, *, system: str, user: str, baseline: str, cache_input=None, check=None
) -> Result:
    """Plain-text answer, or `baseline`."""
    key = cache.normalise(cache_input if cache_input is not None else user)
    return _run(
        spec,
        system=system,
        user=user,
        schema=None,
        baseline=baseline,
        payload_key=key,
        confident=False,
        check=check,
    )


def batch_submit(spec: CallSpec, items: list[dict], run_one) -> list[Result]:
    """Non-interactive work (digests, shortlist explanations).

    `run_one(item) -> Result` is the engine's single-item call. When the configured adapter
    supports provider batches the items go through `Adapter.submit_batch` from the engine's
    batch task; the synchronous path used here runs them one by one, so it is correct on every
    adapter and the batch API is only a cost optimisation.
    shortcut: no batch polling job yet. Add one when a provider is enabled for a batch engine.
    """
    return [run_one(item) for item in items]
