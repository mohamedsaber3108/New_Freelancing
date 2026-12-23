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

Public functions: `structured`, `complete`, `stream` (text in pieces), `embed` (vectors) and
`batch_submit`. `stream` and `embed` follow the same off / budget / redaction / log rules.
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
from .schema import Schema, SchemaError, to_json_schema, validate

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
    schema: Schema,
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
    The progress digest uses `batch_send` / `batch_fetch` below (poller: dalel/digest_batch.py).
    """
    return [run_one(item) for item in items]


def batch_supported(engine: str) -> bool:
    """True when the engine is live on an adapter that can take a provider batch."""
    cfg = routing.get_config(engine)
    if not routing.is_live(cfg):
        return False
    adapter = adapters.get(cfg.adapter)
    return bool(adapter.supports_batch and adapter.available())


def batch_send(spec: CallSpec, *, system: str, users: dict[str, str], schema: Schema, baselines):
    """Send one provider batch: custom_id -> redacted user message. Returns the batch id, or
    None when nothing was sent (not supported, no pricing, budget, provider error). The estimated
    batch cost is reserved and committed at once (shortcut: no true-up when the answer is read)."""
    if not users or not batch_supported(spec.engine):
        return None
    cfg = routing.get_config(spec.engine)
    adapter = adapters.get(cfg.adapter)
    clean = {k: (v if spec.allow_pii else redact(v)[0]) for k, v in users.items()}
    try:
        est = sum(
            (
                budget.cost_usd(
                    cfg.model, budget.estimate_tokens(system + u), cfg.max_output_tokens, 0, True
                )
                for u in clean.values()
            ),
            Decimal(0),
        )
    except budget.NoPricing:
        return None
    reservation = budget.reserve(budget.scopes(spec.actor, spec.org_ref, spec.engine), est)
    if reservation is None:
        return None
    json_schema = to_json_schema(schema)
    reqs = {
        k: AdapterRequest(system, u, json_schema, cfg.max_output_tokens, cfg.model, baselines[k])
        for k, u in clean.items()
    }
    try:
        batch_id = adapter.submit_batch(reqs)
    except AdapterError as exc:
        logger.warning("ai batch submit failed engine=%s: %s", spec.engine, exc)
        budget.release(reservation)
        return None
    budget.commit(reservation, est)
    return batch_id


def batch_fetch(engine: str, batch_id: str) -> dict | None:
    """custom_id -> AdapterResponse (None for a failed item); None while the batch is running
    or when the provider cannot be read."""
    adapter = adapters.get(routing.get_config(engine).adapter)
    if not adapter.supports_batch:
        return None
    try:
        return adapter.fetch_batch(batch_id)
    except AdapterError as exc:
        logger.warning("ai batch fetch failed engine=%s batch=%s: %s", engine, batch_id, exc)
        return None


def batch_usage_cost(resp) -> Decimal:
    """Batch price of one answer from its real token counts (0 when the model has no price)."""
    try:
        return budget.cost_usd(
            resp.model, resp.tokens_in, resp.tokens_out, resp.tokens_cached, batch=True
        )
    except budget.NoPricing:
        return Decimal(0)


def log_batch_item(spec: CallSpec, outcome: str, **kw) -> AICall:
    return _log(spec, routing.get_config(spec.engine), outcome, **kw)


def embed(spec: CallSpec, texts: list[str], *, baseline=None) -> Result:
    """Vectors for `texts` from the engine's configured adapter, or `baseline` (nothing is raised).

    Same rules as `structured`: engine off -> baseline; budget reserved first (embedding price is
    the model's input price); personal data redacted unless the call opts in; one AICall row.
    Used where an engine needs a hosted embedding model; the self-hosted search encoder
    (apps.search.embeddings) is a separate, local path and does not go through here.
    """
    try:
        return _embed(spec, texts, baseline)
    except Exception:  # noqa: BLE001 - a failed AI call must never break the non-AI path
        logger.exception("ai gateway embed failure engine=%s", spec.engine)
        return Result(baseline, "error")


def _embed(spec, texts, baseline) -> Result:
    cfg = routing.get_config(spec.engine)
    if not routing.is_live(cfg):
        return Result(baseline, "off")
    adapter = adapters.get(cfg.adapter)
    if not texts or not adapter.available() or not getattr(adapter, "supports_embed", False):
        return Result(baseline, "unavailable", call=_log(spec, cfg, "error"))
    clean = list(texts) if spec.allow_pii else [redact(t)[0] for t in texts]
    try:
        est = budget.cost_usd(cfg.model, budget.estimate_tokens(" ".join(clean)), 0, 0)
    except budget.NoPricing:
        return Result(baseline, "no_pricing", call=_log(spec, cfg, "error"))
    reservation = budget.reserve(budget.scopes(spec.actor, spec.org_ref, spec.engine), est)
    if reservation is None:
        return Result(baseline, "budget_exceeded", call=_log(spec, cfg, "budget_exceeded"))
    t0 = time.monotonic()
    status, vectors, tin, actual = "error", None, 0, Decimal(0)
    try:
        try:
            resp = adapter.embed(clean, cfg.model)
        except AdapterError as exc:
            logger.warning("ai embed failed engine=%s model=%s: %s", spec.engine, cfg.model, exc)
        else:
            tin = resp.tokens_in
            actual = budget.cost_usd(cfg.model, tin, 0, 0)
            vectors = resp.data
            ok = isinstance(vectors, list) and len(vectors) == len(clean)
            status = "ok" if ok else "invalid_output"
    finally:
        budget.commit(reservation, actual)
    call = _log(
        spec,
        cfg,
        status,
        tokens_in=tin,
        cost_usd=actual,
        latency_ms=int((time.monotonic() - t0) * 1000),
    )
    if status != "ok":
        return Result(baseline, status, call=call)
    return Result(vectors, "ok", True, call)


class TextStream:
    """Pieces of a streamed answer. Iterate it; `ai_status`, `from_ai` and `call` are final once
    the iteration ends (or is closed early). When the model cannot be used the stream yields the
    baseline text as one piece, so the reader never sees an empty or broken stream."""

    def __init__(self, spec: CallSpec, system: str, user: str, baseline: str):
        self.spec, self.system, self.user, self.baseline = spec, system, user, baseline
        self.ai_status, self.from_ai, self.call = "off", False, None

    def __iter__(self):
        try:
            yield from self._run()
        except Exception:  # noqa: BLE001 - a failed AI call must never break the non-AI path
            logger.exception("ai gateway stream failure engine=%s", self.spec.engine)
            if not self.from_ai:
                self.ai_status = "error"
                yield self.baseline

    def _fallback(self, status: str, call=None):
        self.ai_status, self.call = status, call
        yield self.baseline

    def _run(self):
        spec = self.spec
        cfg = routing.get_config(spec.engine)
        if not routing.is_live(cfg):
            yield from self._fallback("off")
            return
        adapter = adapters.get(cfg.adapter)
        if not adapter.available():
            yield from self._fallback("unavailable", _log(spec, cfg, "error"))
            return
        clean = self.user if spec.allow_pii else redact(self.user)[0]
        max_tokens = spec.max_output_tokens or cfg.max_output_tokens
        try:
            est = budget.cost_usd(
                cfg.model, budget.estimate_tokens(self.system + clean), max_tokens, 0
            )
        except budget.NoPricing:
            yield from self._fallback("no_pricing", _log(spec, cfg, "error"))
            return
        reservation = budget.reserve(budget.scopes(spec.actor, spec.org_ref, spec.engine), est)
        if reservation is None:
            yield from self._fallback("budget_exceeded", _log(spec, cfg, "budget_exceeded"))
            return
        req = AdapterRequest(self.system, clean, None, max_tokens, cfg.model, self.baseline)
        t0 = time.monotonic()
        sent, final, status = False, None, "error"
        actual = Decimal(0)
        pieces = adapter.stream(req)
        try:
            while True:
                try:
                    piece = next(pieces)
                except StopIteration as done:
                    final, status = done.value, "ok"
                    break
                except AdapterError as exc:
                    logger.warning("ai stream failed engine=%s: %s", spec.engine, exc)
                    break
                sent = True
                yield piece
        except GeneratorExit:  # the reader stopped early: settle what was used so far
            status = "cancelled"
            raise
        finally:
            if final is not None and cfg.adapter != "deterministic":
                actual = budget.cost_usd(
                    cfg.model, final.tokens_in, final.tokens_out, final.tokens_cached
                )
            budget.commit(reservation, actual)
            self.call = _log(
                spec,
                cfg,
                status,
                tokens_in=getattr(final, "tokens_in", 0),
                tokens_out=getattr(final, "tokens_out", 0),
                tokens_cached=getattr(final, "tokens_cached", 0),
                cost_usd=actual,
                latency_ms=int((time.monotonic() - t0) * 1000),
            )
            self.ai_status, self.from_ai = status, sent
        if not sent:
            yield self.baseline


def stream(spec: CallSpec, *, system: str, user: str, baseline: str) -> TextStream:
    """Plain-text answer in pieces (for the streaming endpoint served by the ASGI process).

    Nothing is requested until the result is iterated. A stream that fails before sending a
    piece yields the baseline; one that fails after sending pieces ends there (the reader already
    has partial text) and the AICall row records the error.
    """
    return TextStream(spec, system, user, baseline)
