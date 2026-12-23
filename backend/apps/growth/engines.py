"""
Growth engines (Spec 15), registered in the engine registry and fed by outbox events.

* growth.capture_funnel_event: milestone/order/proposal/discovery events -> AnalyticsEvent,
  only for users with analytics consent.
* growth.referral_milestone: `milestone.accepted` -> referral rewards (pending until then).
* growth.lifecycle_scan: hourly beat; creates messages only for rules staff have enabled.
"""

from __future__ import annotations

import uuid as uuidlib

from django.contrib.auth import get_user_model

from apps.engine import subscriptions
from apps.engine.registry import register

from . import analytics, lifecycle, referrals

SUBSCRIBED = {
    **{event: ["growth.capture_funnel_event"] for event in analytics.SOURCE_EVENTS},
}
SUBSCRIBED["milestone.accepted"] = [
    *SUBSCRIBED.get("milestone.accepted", []),
    "growth.referral_milestone",
]


def connect_subscriptions() -> None:
    """Add this app's subscribers to the shared map without editing apps.engine."""
    for event_type, names in SUBSCRIBED.items():
        current = subscriptions.SUBSCRIPTIONS.setdefault(event_type, [])
        for name in names:
            if name not in current:
                current.append(name)


def _resolve_user(event_type: str, aggregate_id: str, body: dict):
    """The user an outbox event is about, or None. Events carry no reliable actor for JWT calls,
    so each event type names the row that does."""
    User = get_user_model()
    if event_type == "discovery.requested":
        from apps.discovery.models import Problem

        problem = Problem.objects.filter(uuid=_uuid(aggregate_id)).select_related("user").first()
        return problem.user if problem else None
    if event_type == "proposal.sent":
        return (
            User.objects.filter(pk=body.get("freelancerId")).first()
            if body.get("freelancerId")
            else None
        )
    if event_type == "contract.signed":
        from apps.engagement.models import Signature

        sig = (
            Signature.objects.filter(contract__uuid=_uuid(aggregate_id), role=body.get("role"))
            .select_related("user")
            .first()
        )
        return sig.user if sig else None
    if event_type == "order.funded":
        from apps.finance.models import PaymentIntent

        intent = PaymentIntent.objects.filter(reference=aggregate_id).select_related("user").first()
        return intent.user if intent else None
    if event_type == "milestone.accepted":
        from apps.engagement.models import Milestone

        ms = Milestone.objects.filter(uuid=_uuid(aggregate_id)).select_related("project").first()
        return ms.project.client_user if ms else None
    return None


def _uuid(value):
    try:
        return uuidlib.UUID(str(value))
    except ValueError:
        return uuidlib.UUID(int=0)


@register(
    "growth.capture_funnel_event",
    queue="default",
    timeout_s=60,
    max_retries=3,
    budget="none",
    idem_key_fn=lambda p: p["event_id"],
)
def capture_funnel_event(payload: dict) -> dict:
    name = analytics.SOURCE_EVENTS.get(payload["event_type"])
    if name is None:
        return {"value": "ignored"}
    user = _resolve_user(
        payload["event_type"], payload["aggregate_id"], payload.get("payload") or {}
    )
    if user is None:
        return {"value": "no_user"}
    event = analytics.record_event(user, name, {}, source="server")
    return {"value": "stored" if event else "no_consent"}


@register(
    "growth.referral_milestone",
    queue="default",
    timeout_s=120,
    max_retries=3,
    budget="none",
    idem_key_fn=lambda p: p["event_id"],
)
def referral_milestone(payload: dict) -> dict:
    from apps.engagement.models import Milestone

    milestone = (
        Milestone.objects.filter(uuid=_uuid(payload["aggregate_id"]))
        .select_related("project__client_user", "project__provider__owner_user")
        .first()
    )
    if milestone is None:
        return {"value": "milestone_missing"}
    done = referrals.qualify_for_milestone(milestone)
    return {"value": "ok", "rewarded": len(done)}


@register(
    "growth.lifecycle_scan",
    queue="bulk",
    timeout_s=900,
    max_retries=1,
    budget="none",
    idem_key_fn=lambda p: p["run_key"],
)
def lifecycle_scan(payload: dict) -> dict:
    return lifecycle.scan()
