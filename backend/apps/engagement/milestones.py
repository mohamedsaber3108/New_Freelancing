"""
Milestone steps around escrow: provider submits, client asks for changes.

Submitting starts the auto-release timer (FeeSchedule.auto_release_days, default 7). Asking for
changes stops it. Accepting is `apps.trust.engines.accept_milestone`, for the client and for the
auto-release engine alike.
"""

from __future__ import annotations

from django.db import transaction
from django.utils import timezone
from rest_framework.exceptions import APIException

from apps.core.authz import can_accept_milestone
from apps.finance import fees

from .models import Milestone, MilestoneState


class MilestoneStepRefused(APIException):
    status_code = 409
    default_code = "MILESTONE_STEP_REFUSED"


def _lock(milestone) -> Milestone:
    return (
        Milestone.objects.select_for_update(of=("self",))
        .select_related("project")
        .get(pk=milestone.pk)
    )


def can_deliver(user, project) -> bool:
    provider = project.provider
    return bool(provider and provider.owner_user_id == getattr(user, "id", None))


@transaction.atomic
def submit_milestone(milestone, user) -> Milestone:
    """Provider hands the milestone in. The client then has `auto_release_days` to answer."""
    ms = _lock(milestone)
    if ms.payment != "funded":
        raise MilestoneStepRefused("Only a funded milestone can be submitted.")
    if ms.acceptance in ("in_review", "accepted"):
        raise MilestoneStepRefused("This milestone was already submitted.")
    if ms.state == MilestoneState.FUNDED:
        ms.start()
    elif ms.state == MilestoneState.REVISION_REQUESTED:
        ms.resume()
    if ms.state != MilestoneState.IN_PROGRESS:
        raise MilestoneStepRefused(f"A milestone in state {ms.state} cannot be submitted.")
    ms.submit()
    now = timezone.now()
    ms.submitted_at = now
    ms.auto_release_at = fees.auto_release_deadline(now)
    ms.reminders_sent = []
    ms.save()
    return ms


@transaction.atomic
def request_changes(milestone, user) -> Milestone:
    """Client sends the work back. The auto-release timer stops until the next submission."""
    ms = _lock(milestone)
    if not can_accept_milestone(user, ms.project):
        raise MilestoneStepRefused("Only the client can ask for changes.")
    if ms.state != MilestoneState.SUBMITTED:
        raise MilestoneStepRefused("Only a submitted milestone can be sent back.")
    ms.request_revision()
    ms.auto_release_at = None
    ms.revisions_used += 1  # Spec 08: every request for changes uses one included revision
    ms.save()
    return ms
