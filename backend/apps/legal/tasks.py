"""
Celery tasks for legal/privacy background work (spec §21, §38-39).

Registered names follow the house convention `usam.<domain>.<action>`. Runnable synchronously in
tests via the underlying service functions. Scheduling (Celery beat) is configured in settings;
these are safe to run repeatedly (idempotent).
"""

from __future__ import annotations

from celery import shared_task
from django.utils import timezone

from . import enforcement
from .models import AccountDeletionRequest, DataExportRequest


@shared_task(name="usam.privacy.run_retention")
def run_retention() -> dict:
    """Evaluate + dispatch all executable retention rules."""
    return enforcement.run_retention()


@shared_task(name="usam.privacy.process_export")
def process_export(request_uuid: str) -> str:
    """Generate the export artifact for a request."""
    req = DataExportRequest.objects.filter(uuid=request_uuid).first()
    if not req:
        return "not_found"
    artifact = enforcement.execute_export(req)
    return str(artifact.uuid)


@shared_task(name="usam.privacy.expire_exports")
def expire_exports() -> int:
    """Expire + purge export artifacts past their TTL."""
    return enforcement.expire_due_artifacts()


@shared_task(name="usam.privacy.process_due_deletions")
def process_due_deletions() -> int:
    """Run deletion orchestration for requests whose grace period has elapsed."""
    due = AccountDeletionRequest.objects.filter(
        status="grace_period", scheduled_purge_at__lte=timezone.now()
    )
    count = 0
    for req in due:
        enforcement.orchestrate_account_deletion(req)
        count += 1
    return count
