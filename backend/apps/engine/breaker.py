"""
Circuit breaker, one per external service. State lives in the Django cache, which is Redis in
production (config.settings.production) and in-process memory in dev and tests.

closed  -> `threshold` consecutive failures -> open for `open_seconds`
open    -> calls are refused (CircuitOpen) so the caller uses its documented fallback
expired -> half-open: one trial call goes through; success closes, failure re-opens at once

    breaker = CircuitBreaker("llm")
    try:
        return breaker.call(client.complete, prompt)
    except CircuitOpen:
        return deterministic_answer(prompt)
"""

from __future__ import annotations

import time

from django.core.cache import cache


class CircuitOpen(Exception):
    def __init__(self, service: str, retry_after: float):
        super().__init__(f"circuit open for {service}; retry in {retry_after:.0f}s")
        self.service = service
        self.retry_after = retry_after


class CircuitBreaker:
    def __init__(self, service: str, *, threshold: int = 5, open_seconds: int = 60):
        self.service = service
        self.threshold = threshold
        self.open_seconds = open_seconds
        self._fails = f"breaker:{service}:fails"
        self._until = f"breaker:{service}:open_until"

    def _now(self) -> float:
        return time.time()

    @property
    def state(self) -> str:
        until = cache.get(self._until)
        if until is None:
            return "closed"
        return "open" if self._now() < until else "half_open"

    def allow(self) -> bool:
        return self.state != "open"

    def record_success(self) -> None:
        cache.delete_many([self._fails, self._until])

    def record_failure(self) -> None:
        try:
            fails = cache.incr(self._fails)
        except ValueError:  # key missing
            cache.set(self._fails, 1, timeout=None)
            fails = 1
        if fails >= self.threshold:
            # Re-opens immediately when a half-open trial fails (the counter is still >= threshold).
            cache.set(self._until, self._now() + self.open_seconds, timeout=None)

    def call(self, fn, *args, **kwargs):
        until = cache.get(self._until)
        if until is not None and self._now() < until:
            raise CircuitOpen(self.service, until - self._now())
        try:
            result = fn(*args, **kwargs)
        except Exception:
            self.record_failure()
            raise
        self.record_success()
        return result


class _Guarded:
    """Wraps a client object: every method call goes through the service's circuit breaker."""

    def __init__(self, client, service: str):
        self._client = client
        self._breaker = CircuitBreaker(service)

    def __getattr__(self, name):
        attr = getattr(self._client, name)
        if not callable(attr):
            return attr
        return lambda *a, **kw: self._breaker.call(attr, *a, **kw)


def guarded(client, service: str):
    """Return `client` with every call behind the breaker named `service` (Spec 03 Req 7)."""
    return _Guarded(client, service)
