"""Engines of Spec 04, registered with the engine runtime (queues: bulk for index and metrics,
default for the recruiter)."""

from __future__ import annotations

from datetime import timedelta

from django.utils import timezone

from apps.engine import subscriptions
from apps.engine.registry import register

_RUN_KEY = lambda p: p["run_key"]  # noqa: E731

# outbox event -> engine. Added here (not in apps/engine) so the engine app stays untouched.
subscriptions.SUBSCRIPTIONS.setdefault("search.entity_changed", ["search.index_entity"])
subscriptions.SUBSCRIPTIONS.setdefault("match.invite", [])
if "match.notify_invite" not in subscriptions.SUBSCRIPTIONS["match.invite"]:
    subscriptions.SUBSCRIPTIONS["match.invite"].append("match.notify_invite")


@register(
    "search.index_entity",
    queue="bulk",
    timeout_s=120,
    max_retries=3,
    budget="none",
    idem_key_fn=lambda p: p.get("event_id") or p["run_key"],
)
def index_entity(payload: dict) -> dict:
    from . import indexer

    return {"value": indexer.index_entity(payload["aggregate_type"], payload["aggregate_id"])}


@register(
    "search.reindex",
    queue="bulk",
    timeout_s=3600,
    max_retries=1,
    budget="none",
    idem_key_fn=_RUN_KEY,
)
def reindex(payload: dict) -> dict:
    from . import indexer

    return indexer.reindex(payload.get("kind"))


@register(
    "search.embed_documents",
    queue="bulk",
    timeout_s=1800,
    max_retries=1,
    budget="none",
    idem_key_fn=_RUN_KEY,
)
def embed_documents(payload: dict) -> dict:
    from . import embeddings

    return embeddings.embed_pending(int(payload.get("limit", 1000)))


@register(
    "search.nightly_metrics",
    queue="bulk",
    timeout_s=900,
    max_retries=1,
    budget="none",
    idem_key_fn=_RUN_KEY,
)
def nightly_metrics(payload: dict) -> dict:
    from . import metrics

    day = timezone.localdate() - timedelta(days=1)
    return {"day": str(day), "versions": len(metrics.compute_day(day))}


@register(
    "match.shortlist",
    queue="default",
    timeout_s=300,
    max_retries=3,
    budget="none",
    idem_key_fn=lambda p: p["request_uuid"],
)
def shortlist(payload: dict) -> dict:
    from . import recruiter

    return recruiter.run_shortlist(payload["request_uuid"])


@register(
    "match.notify_invite",
    queue="default",
    timeout_s=120,
    max_retries=3,
    budget="none",
    idem_key_fn=lambda p: p["event_id"],
)
def notify_invite(payload: dict) -> dict:
    from . import recruiter

    return recruiter.notify_invite(payload)


@register(
    "match.check_deadlines",
    queue="default",
    timeout_s=300,
    max_retries=1,
    budget="none",
    idem_key_fn=_RUN_KEY,
)
def check_deadlines(payload: dict) -> dict:
    from . import recruiter

    return recruiter.check_deadlines()
