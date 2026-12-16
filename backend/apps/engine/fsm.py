"""
State-machine glue (django-fsm-2).

* Every transition on Milestone, Proposal, Dispute, RefundCase, Order and PaymentIntent writes an
  audit row and emits
  the outbox event `<entity>.<transition>` (for example `milestone.release`).
* `TransitionNotAllowed` becomes HTTP 409 in `apps.core.exceptions`.
* `sync_milestone_state` is the bridge for legacy code that still writes
  `Milestone.payment` / `Milestone.acceptance` directly.
"""

from __future__ import annotations

from django.apps import apps
from django_fsm import post_transition

from apps.core import audit
from apps.core.events import emit

# model label -> entity name used in audit actions and event types
ENTITIES = {
    "engagement.Milestone": "milestone",
    "engagement.Proposal": "proposal",
    "engagement.Dispute": "dispute",
    "finance.RefundCase": "refund_case",
    "finance.Order": "order",
    "finance.PaymentIntent": "payment_intent",
}


def _on_transition(sender, instance, name, source, target, **kwargs) -> None:
    entity = ENTITIES[sender._meta.label]
    before, after = {"state": str(source)}, {"state": str(target)}
    audit.record(
        f"{entity}.{name}", resource_type=entity, resource_id=str(instance.uuid),
        before=before, after=after,
    )  # fmt: skip
    emit(f"{entity}.{name}", entity, str(instance.uuid), {"from": str(source), "to": str(target)})


def connect_all() -> None:
    for label in ENTITIES:
        post_transition.connect(
            _on_transition,
            sender=apps.get_model(label),
            dispatch_uid=f"engine.fsm.{label}",
        )


def sync_milestone_state(milestone) -> bool:
    """Bring `state` in line with the legacy `payment` / `acceptance` fields.

    Legacy writers (apps.trust.engines.accept_milestone) skip states the machine would force,
    for example accepting a milestone that was never marked funded. This writes the state past
    the protected field and records an audit row, so the machine and the old fields agree.
    shortcut: remove once every writer uses the transition methods (Spec 05 funding flow).
    """
    from apps.engagement.models import milestone_state_from_legacy

    target = milestone_state_from_legacy(
        milestone.payment, milestone.acceptance, milestone.progress
    )
    current = str(milestone.state)
    if target == current:
        return False
    type(milestone).objects.filter(pk=milestone.pk).update(state=target)
    milestone.__dict__["state"] = target
    audit.record(
        "milestone.state_synced",
        resource_type="milestone",
        resource_id=str(milestone.uuid),
        before={"state": current},
        after={"state": target},
    )
    return True
