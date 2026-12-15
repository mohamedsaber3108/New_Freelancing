"""
Engine registry. Every automated feature registers here with its queue, timeout, retry cap,
budget scope and idempotency key builder (see steering conventions.md).

    @register("billing.process_payouts", queue="critical", timeout_s=600, max_retries=2,
              budget="none", idem_key_fn=lambda p: p["run_key"])
    def process_payouts(payload): ...
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Callable

QUEUES = ("critical", "default", "ai", "bulk")
# Engines whose name starts with one of these move money and may only run on `critical`.
MONEY_PREFIXES = ("billing.", "finance.", "payment.", "escrow.", "payout.")


class UnknownEngine(KeyError):
    pass


@dataclass(frozen=True)
class EngineSpec:
    name: str
    queue: str
    timeout_s: int
    max_retries: int
    budget: str
    idem_key_fn: Callable[[dict], str]
    fn: Callable[[dict], dict | None]


_REGISTRY: dict[str, EngineSpec] = {}


def register(
    name: str,
    *,
    queue: str,
    timeout_s: int,
    max_retries: int,
    budget: str,
    idem_key_fn: Callable[[dict], str],
):
    """Decorator: register `fn(payload) -> dict | None` as engine `name`."""
    if queue not in QUEUES:
        raise ValueError(f"unknown queue {queue!r}; use one of {QUEUES}")
    if name.startswith(MONEY_PREFIXES) and queue != "critical":
        raise ValueError(f"payment/escrow engine {name!r} must run on the 'critical' queue")
    if timeout_s <= 0 or max_retries < 0:
        raise ValueError("timeout_s must be > 0 and max_retries >= 0")

    def wrap(fn):
        if name in _REGISTRY and _REGISTRY[name].fn.__qualname__ != fn.__qualname__:
            raise ValueError(f"engine {name!r} is already registered")
        _REGISTRY[name] = EngineSpec(name, queue, timeout_s, max_retries, budget, idem_key_fn, fn)
        return fn

    return wrap


def get(name: str) -> EngineSpec:
    try:
        return _REGISTRY[name]
    except KeyError:
        raise UnknownEngine(name) from None


def all_engines() -> list[EngineSpec]:
    return sorted(_REGISTRY.values(), key=lambda s: s.name)


def unregister(name: str) -> None:
    """Test helper."""
    _REGISTRY.pop(name, None)
