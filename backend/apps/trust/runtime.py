"""
Trust engines on the engine runtime (Spec 09). Importing this module registers them
(TrustConfig.ready). The Celery tasks that beat calls are in `tasks.py`.
"""

from __future__ import annotations

from apps.engine.registry import register

_RUN_KEY = lambda p: p["run_key"]  # noqa: E731


@register(
    "reviews.reveal",
    queue="default",
    timeout_s=300,
    max_retries=1,
    budget="none",
    idem_key_fn=_RUN_KEY,
)
def reveal_reviews(payload: dict) -> dict:
    from . import reviews

    return reviews.reveal_due()


@register(
    "trust.evaluate_levels",
    queue="bulk",
    timeout_s=1800,
    max_retries=1,
    budget="none",
    idem_key_fn=_RUN_KEY,
)
def evaluate_levels(payload: dict) -> dict:
    from apps.talent.models import Provider

    from . import levels

    n = 0
    for provider in Provider.objects.all().iterator():
        levels.evaluate_level(provider)
        levels.sync_badges(provider)
        n += 1
    return {"providers": n}


@register(
    "disputes.run_deadlines",
    queue="default",
    timeout_s=300,
    max_retries=1,
    budget="none",
    idem_key_fn=_RUN_KEY,
)
def run_dispute_deadlines(payload: dict) -> dict:
    from . import disputes

    return disputes.run_deadlines()


@register(
    "fraud.scan",
    queue="bulk",
    timeout_s=1800,
    max_retries=1,
    budget="none",
    idem_key_fn=_RUN_KEY,
)
def fraud_scan(payload: dict) -> dict:
    from . import fraud

    return fraud.run_scan()
