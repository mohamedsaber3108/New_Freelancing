"""
Celery tasks for legal/privacy background work (spec §21, §38-39).

Registered names follow the house convention `usam.<domain>.<action>`. The logic runs as
registered engines (apps/engine/builtin.py): every run has an EngineRun row, retries and
dead-lettering. Scheduling is in django-celery-beat. Safe to run repeatedly (idempotent).
"""

from __future__ import annotations

from celery import shared_task

from apps.engine.tasks import run_scheduled


@shared_task(bind=True, name="usam.privacy.run_retention")
def run_retention(self, run_uuid: str | None = None) -> dict:
    """Evaluate + dispatch all executable retention rules."""
    return run_scheduled(self, "privacy.run_retention", run_uuid=run_uuid)


@shared_task(bind=True, name="usam.privacy.process_export")
def process_export(self, request_uuid: str, run_uuid: str | None = None) -> str:
    """Generate the export artifact for a request."""
    return run_scheduled(
        self, "privacy.process_export", {"request_uuid": str(request_uuid)}, run_uuid=run_uuid
    )


@shared_task(bind=True, name="usam.privacy.expire_exports")
def expire_exports(self, run_uuid: str | None = None) -> int:
    """Expire + purge export artifacts past their TTL."""
    return run_scheduled(self, "privacy.expire_exports", run_uuid=run_uuid)


@shared_task(bind=True, name="usam.privacy.process_due_deletions")
def process_due_deletions(self, run_uuid: str | None = None) -> int:
    """Run deletion orchestration for requests whose grace period has elapsed."""
    return run_scheduled(self, "privacy.process_due_deletions", run_uuid=run_uuid)
