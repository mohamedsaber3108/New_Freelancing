"""
Existing background jobs, registered as engines (Spec 03 task 6).

The business logic stays where it was (`apps.billing.engine`, `apps.legal.enforcement`, ...).
The old `usam.*` Celery task names are kept (beat rows and callers use them) and now call these
engines through `tasks.run_scheduled`, so each run gets an EngineRun row, retries and
dead-lettering. Imports are lazy so this module loads before the domain apps are ready.

Scheduled engines use a fresh `run_key` per call, so two beat ticks are never mistaken for
duplicates. `privacy.process_export` dedupes on the request uuid.

`core.publish_outbox` is the outbox sweeper. Its task only creates an EngineRun when events are
due, so the 10 s beat does not add 8,640 empty rows a day.

shortcut: `budget` is recorded and shown, not enforced. Enforcement arrives with the AI gateway
budget scopes (Spec 04); none of these engines call a model.
"""

from __future__ import annotations

from .registry import register

_RUN_KEY = lambda p: p["run_key"]  # noqa: E731


@register(
    "billing.run_billing_cycle",
    queue="critical",
    timeout_s=900,
    max_retries=2,
    budget="none",
    idem_key_fn=_RUN_KEY,
)
def run_billing_cycle(payload: dict) -> dict:
    from apps.billing import engine

    return engine.run_billing_cycle()


@register(
    "billing.process_payouts",
    queue="critical",
    timeout_s=900,
    max_retries=2,
    budget="none",
    idem_key_fn=_RUN_KEY,
)
def process_payouts(payload: dict) -> dict:
    from apps.billing import engine

    batch = engine.process_all_payouts()
    return {
        "reference": batch.reference,
        "total": str(batch.total_amount),
        "count": batch.item_count,
    }


@register(
    "privacy.run_retention",
    queue="bulk",
    timeout_s=1800,
    max_retries=1,
    budget="none",
    idem_key_fn=_RUN_KEY,
)
def run_retention(payload: dict) -> dict:
    from apps.legal import enforcement

    return enforcement.run_retention()


@register(
    "privacy.process_export",
    queue="default",
    timeout_s=600,
    max_retries=3,
    budget="none",
    idem_key_fn=lambda p: p["request_uuid"],
)
def process_export(payload: dict) -> dict:
    from apps.legal import enforcement
    from apps.legal.models import DataExportRequest

    req = DataExportRequest.objects.filter(uuid=payload["request_uuid"]).first()
    if not req:
        return {"value": "not_found"}
    return {"value": str(enforcement.execute_export(req).uuid)}


@register(
    "privacy.expire_exports",
    queue="bulk",
    timeout_s=600,
    max_retries=1,
    budget="none",
    idem_key_fn=_RUN_KEY,
)
def expire_exports(payload: dict) -> dict:
    from apps.legal import enforcement

    return {"value": enforcement.expire_due_artifacts()}


@register(
    "privacy.process_due_deletions",
    queue="bulk",
    timeout_s=1800,
    max_retries=1,
    budget="none",
    idem_key_fn=_RUN_KEY,
)
def process_due_deletions(payload: dict) -> dict:
    from django.utils import timezone

    from apps.legal import enforcement
    from apps.legal.models import AccountDeletionRequest

    due = AccountDeletionRequest.objects.filter(
        status="grace_period", scheduled_purge_at__lte=timezone.now()
    )
    count = 0
    for req in due:
        enforcement.orchestrate_account_deletion(req)
        count += 1
    return {"value": count}


@register(
    "trust.recompute_reputation",
    queue="bulk",
    timeout_s=1800,
    max_retries=1,
    budget="none",
    idem_key_fn=_RUN_KEY,
)
def recompute_reputation(payload: dict) -> dict:
    from apps.talent.models import Provider
    from apps.trust import engines

    count = 0
    for provider in Provider.objects.all().iterator():
        engines.update_reputation(provider)
        count += 1
    return {"providers": count}


@register(
    "core.publish_outbox",
    queue="default",
    timeout_s=120,
    max_retries=2,
    budget="none",
    idem_key_fn=_RUN_KEY,
)
def publish_outbox_engine(payload: dict) -> dict:
    from apps.core.tasks import sweep_outbox

    return {"value": sweep_outbox(int(payload.get("min_age_s", 0)))}
