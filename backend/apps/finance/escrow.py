"""
Escrow timers (spec 06 task 5 and the warranty part of task 6).

* `auto_release_scan`: reminders at T-3 and T-1 days, then system acceptance when the timer ends.
  System acceptance calls `apps.trust.engines.accept_milestone(system=True)`: the same lock, the
  same once-only rule, the same ledger posting as a client accept.
* `release_due_warranties`: moves a warranty hold to the provider's balance after its window.
* `release_warranty_now`: the client releases a hold early.

A milestone whose project has an open dispute is skipped. shortcut: Dispute has no milestone
link yet, so the freeze is per project. Spec 09 should link disputes to milestones.
"""

from __future__ import annotations

import logging
from datetime import timedelta

from django.db import transaction
from django.utils import timezone

from apps.core import audit
from apps.core.events import emit

from . import ledger

logger = logging.getLogger(__name__)

REMINDER_DAYS = (3, 1)


def _has_open_dispute(project) -> bool:
    from apps.engagement.models import Dispute

    return Dispute.objects.filter(project=project).exclude(status="resolved").exists()


def _send_reminders(now) -> int:
    from apps.engagement.models import Milestone

    sent = 0
    waiting = Milestone.objects.filter(acceptance="in_review", auto_release_at__gt=now)
    for ms_id in waiting.values_list("pk", flat=True):
        with transaction.atomic():
            ms = (
                Milestone.objects.select_for_update(of=("self",))
                .select_related("project")
                .get(pk=ms_id)
            )
            if ms.acceptance != "in_review" or ms.auto_release_at is None:
                continue
            left = ms.auto_release_at - now
            # The smallest offset not yet sent that is already inside the window.
            for days in sorted(REMINDER_DAYS):
                if left <= timedelta(days=days) and days not in ms.reminders_sent:
                    ms.reminders_sent = [*ms.reminders_sent, days]
                    ms.save(update_fields=["reminders_sent", "updated_at"])
                    emit(
                        "milestone.auto_release_reminder",
                        "milestone",
                        str(ms.uuid),
                        {"days_left": days, "auto_release_at": ms.auto_release_at.isoformat()},
                    )
                    sent += 1
                    break
    return sent


def _auto_release_one(ms_id) -> bool:
    from apps.engagement.models import Milestone
    from apps.trust import engines

    with transaction.atomic():
        ms = (
            Milestone.objects.select_for_update(of=("self",))
            .select_related("project")
            .get(pk=ms_id)
        )
        now = timezone.now()
        if (
            ms.acceptance != "in_review"
            or ms.payment != "funded"
            or ms.auto_release_at is None
            or ms.auto_release_at > now
            or _has_open_dispute(ms.project)
        ):
            return False
        engines.accept_milestone(ms, system=True, note="auto_release")
        return True


def auto_release_scan(now=None) -> dict:
    """Run hourly. One bad milestone never stops the others."""
    from apps.engagement.models import Milestone

    now = now or timezone.now()
    reminders = _send_reminders(now)
    released = failed = 0
    due = Milestone.objects.filter(acceptance="in_review", auto_release_at__lte=now)
    for ms_id in list(due.values_list("pk", flat=True)):
        try:
            released += int(_auto_release_one(ms_id))
        except Exception:  # noqa: BLE001
            logger.exception("auto-release failed for milestone pk=%s", ms_id)
            failed += 1
    return {"released": released, "reminders": reminders, "failed": failed}


@transaction.atomic
def _release_hold(ms_id, *, only_if_due: bool) -> bool:
    from apps.engagement.models import Milestone

    ms = (
        Milestone.objects.select_for_update(of=("self",))
        .select_related("project__provider")
        .get(pk=ms_id)
    )
    if ms.warranty_held <= 0:
        return False
    if only_if_due and (ms.warranty_until is None or ms.warranty_until > timezone.now()):
        return False
    provider = ms.project.provider
    ledger.post_warranty_release(
        f"WAR-{ms.uuid.hex.upper()}",
        provider_user=provider.owner_user if provider else None,
        amount=ms.warranty_held,
        currency=ms.currency,
    )
    amount = ms.warranty_held
    ms.warranty_held = 0
    ms.save(update_fields=["warranty_held", "updated_at"])
    emit("milestone.warranty_released", "milestone", str(ms.uuid), {"amount": str(amount)})
    audit.record("milestone.warranty_released", resource_type="milestone", resource_id=str(ms.uuid))
    return True


def release_warranty_now(milestone) -> bool:
    """Early release by the client. The caller checks the user may act for the client."""
    return _release_hold(milestone.pk, only_if_due=False)


def release_due_warranties() -> dict:
    from apps.engagement.models import Milestone

    due = Milestone.objects.filter(warranty_held__gt=0, warranty_until__lte=timezone.now())
    count = sum(int(_release_hold(pk, only_if_due=True)) for pk in due.values_list("pk", flat=True))
    return {"released": count}
