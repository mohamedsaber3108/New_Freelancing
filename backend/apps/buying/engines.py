"""Spec 11 engines, registered in the engine registry (both hourly, seeded by migration 0002).

* buying.close_estimates: closes estimate requests past their deadline (price or "not enough").
* discovery.purge_anonymous: deletes unclaimed anonymous intake sessions past their retention.
"""

from __future__ import annotations

from apps.engine.registry import register


@register(
    "buying.close_estimates",
    queue="default",
    timeout_s=300,
    max_retries=2,
    budget="none",
    idem_key_fn=lambda p: p["run_key"],
)
def close_estimates(payload: dict) -> dict:
    from . import services

    return {"closed": services.close_due_requests()}


@register(
    "discovery.purge_anonymous",
    queue="bulk",
    timeout_s=600,
    max_retries=1,
    budget="none",
    idem_key_fn=lambda p: p["run_key"],
)
def purge_anonymous(payload: dict) -> dict:
    from apps.discovery.anon import purge_expired

    total = 0
    for _ in range(50):  # bounded: 50 x 200 rows per run
        n = purge_expired()
        total += n
        if n == 0:
            break
    return {"purged": total}
