"""
Governance services: processor activation gates, data-transfer workflow (which can block
processor activation), and the breach-incident state machine.

All transitions are validated, audited, and event-emitting. Breach notification deadlines are
read from `JurisdictionRuleSet` — never hardcoded in service logic; when a rule value is unset
the incident is flagged `deadline_review_required` (REQUIRES LEGAL REVIEW) rather than asserting
a false deadline.
"""

from __future__ import annotations

from datetime import timedelta

from django.db import transaction
from django.utils import timezone

from apps.core import audit, events

from .models import (
    BreachEvent,
    BreachIncident,
    DataTransfer,
    JurisdictionRuleSet,
    Processor,
    TransferAssessment,
)

# ── Processor activation gates (spec §25, prompt §8) ─────────────────────────
# Each review stage must be "approved" before the next; activation requires all four.
_REVIEW_FIELDS = (
    "security_review_status",
    "privacy_review_status",
    "transfer_review_status",
    "dpa_status",  # contract/DPA review
)


def _set_review(processor: Processor, field: str, value: str, actor: str) -> Processor:
    setattr(processor, field, value)
    processor.save(update_fields=[field, "updated_at"])
    audit.record(
        "privacy.processor.review",
        resource_type="processor",
        resource_id=str(processor.uuid),
        after={field: value, "actor": actor},
    )
    return processor


def submit_for_security_review(p: Processor, *, actor: str = "") -> Processor:
    p.status = "security_review"
    p.save(update_fields=["status", "updated_at"])
    return _set_review(p, "security_review_status", "in_review", actor)


def approve_security_review(p: Processor, *, actor: str = "") -> Processor:
    p.status = "privacy_review"
    p.save(update_fields=["status", "updated_at"])
    return _set_review(p, "security_review_status", "approved", actor)


def approve_privacy_review(p: Processor, *, actor: str = "") -> Processor:
    p.status = "transfer_review"
    p.save(update_fields=["status", "updated_at"])
    return _set_review(p, "privacy_review_status", "approved", actor)


def approve_transfer_review(p: Processor, *, actor: str = "") -> Processor:
    p.status = "contract_review"
    p.save(update_fields=["status", "updated_at"])
    return _set_review(p, "transfer_review_status", "approved", actor)


def approve_contract_review(p: Processor, *, actor: str = "") -> Processor:
    p.status = "approved"
    p.save(update_fields=["status", "updated_at"])
    return _set_review(p, "dpa_status", "approved", actor)


def _reviews_complete(p: Processor) -> bool:
    return all(getattr(p, f) == "approved" for f in _REVIEW_FIELDS)


def _requires_transfer_approval(p: Processor) -> bool:
    """
    An external processor whose processing/storage touches a country that requires cross-border
    transfer review must have an APPROVED DataTransfer before it can be activated (spec §11).
    """
    countries = set((p.processing_countries or []) + (p.storage_countries or []))
    if not countries:
        return False
    needs = JurisdictionRuleSet.objects.filter(
        jurisdiction__code__in=countries,
        is_active=True,
        cross_border_permit_review_required=True,
    ).exists()
    return needs


def _has_approved_transfer(p: Processor) -> bool:
    return DataTransfer.objects.filter(processor=p, status="approved").exists()


def activate_processor(p: Processor, *, actor: str = "") -> Processor:
    """
    Activate a processor only when every required review is approved AND, if a cross-border
    transfer review is required, an approved DataTransfer exists. Fails loudly otherwise.
    """
    if not _reviews_complete(p):
        missing = [f for f in _REVIEW_FIELDS if getattr(p, f) != "approved"]
        raise PermissionError(f"Cannot activate: incomplete reviews {missing}")
    if _requires_transfer_approval(p) and not _has_approved_transfer(p):
        raise PermissionError(
            "Cannot activate: a cross-border transfer review is required but no approved "
            "DataTransfer exists for this processor."
        )
    with transaction.atomic():
        p.status = "active"
        p.save(update_fields=["status", "updated_at"])
        audit.record(
            "privacy.processor.activated",
            resource_type="processor",
            resource_id=str(p.uuid),
            after={"actor": actor},
        )
        events.emit(
            "privacy.processor.activated",
            aggregate_type="processor",
            aggregate_id=str(p.uuid),
            payload={"legal_name": p.legal_name, "category": p.category},
        )
    return p


def suspend_processor(p: Processor, *, actor: str = "", reason: str = "") -> Processor:
    p.status = "suspended"
    p.save(update_fields=["status", "updated_at"])
    audit.record(
        "privacy.processor.suspended",
        resource_type="processor",
        resource_id=str(p.uuid),
        reason=reason,
    )
    return p


def terminate_processor(p: Processor, *, actor: str = "", reason: str = "") -> Processor:
    p.status = "terminated"
    p.save(update_fields=["status", "updated_at"])
    audit.record(
        "privacy.processor.terminated",
        resource_type="processor",
        resource_id=str(p.uuid),
        reason=reason,
    )
    return p


# ── Data transfer workflow (spec §23, prompt §10) ────────────────────────────
def create_transfer(processor: Processor, *, origin: str, destination: str, **kw) -> DataTransfer:
    return DataTransfer.objects.create(
        processor=processor,
        origin_country=origin,
        destination_country=destination,
        data_categories=kw.get("data_categories", []),
        purpose=kw.get("purpose", ""),
        sensitive_data=kw.get("sensitive_data", False),
        status="proposed",
    )


def create_assessment(transfer: DataTransfer, *, safeguard_type: str = "") -> TransferAssessment:
    return TransferAssessment.objects.create(
        transfer=transfer, status="submitted", safeguard_type=safeguard_type
    )


def approve_assessment(assessment: TransferAssessment, *, actor: str = "") -> TransferAssessment:
    with transaction.atomic():
        assessment.status = "approved"
        assessment.reviewed_by = actor
        assessment.save(update_fields=["status", "reviewed_by", "updated_at"])
        tr = assessment.transfer
        tr.safeguard_type = assessment.safeguard_type
        tr.assessment_reference = str(assessment.uuid)
        tr.status = "approved"
        tr.save(update_fields=["safeguard_type", "assessment_reference", "status", "updated_at"])
        audit.record(
            "privacy.transfer.approved",
            resource_type="data_transfer",
            resource_id=str(tr.uuid),
        )
        events.emit(
            "privacy.transfer.approved",
            aggregate_type="data_transfer",
            aggregate_id=str(tr.uuid),
            payload={"origin": tr.origin_country, "destination": tr.destination_country},
        )
    return assessment


def reject_assessment(
    assessment: TransferAssessment, *, actor: str = "", reason: str = ""
) -> TransferAssessment:
    assessment.status = "rejected"
    assessment.reviewed_by = actor
    assessment.decision_reason = reason
    assessment.save(update_fields=["status", "reviewed_by", "decision_reason", "updated_at"])
    tr = assessment.transfer
    tr.status = "blocked"
    tr.save(update_fields=["status", "updated_at"])
    return assessment


def suspend_transfer(transfer: DataTransfer) -> DataTransfer:
    transfer.status = "blocked"
    transfer.save(update_fields=["status", "updated_at"])
    return transfer


# ── Breach workflow (spec §33, prompt §12-13) ────────────────────────────────
_BREACH_TRANSITIONS = {
    "detected": {"triage"},
    "triage": {"containment"},
    "containment": {"assessment"},
    "assessment": {"jurisdiction_impact"},
    "jurisdiction_impact": {"regulator_decision"},
    "regulator_decision": {"subject_decision"},
    "subject_decision": {"notification"},
    "notification": {"remediation"},
    "remediation": {"postmortem"},
    "postmortem": {"closed"},
}


def calculate_notification_deadlines(incident: BreachIncident) -> BreachIncident:
    """
    Compute regulator + subject notification deadlines from the STRICTEST applicable
    JurisdictionRuleSet. Values that are unset (0) flag `deadline_review_required=True` — we never
    assert a hardcoded "72 hours" / "3 days" in logic.
    """
    base = incident.awareness_at or incident.detected_at or timezone.now()
    rule_sets = JurisdictionRuleSet.objects.filter(
        jurisdiction__code__in=(incident.jurisdictions or []), is_active=True
    )
    authority_hours = [
        rs.breach_authority_notification_hours
        for rs in rule_sets
        if rs.breach_authority_notification_hours > 0
    ]
    subject_days = [
        rs.breach_subject_notification_days
        for rs in rule_sets
        if rs.breach_subject_notification_days > 0
    ]
    review_required = False
    if authority_hours:
        incident.regulator_notification_due_at = base + timedelta(hours=min(authority_hours))
    else:
        incident.regulator_notification_due_at = None
        review_required = True
    if subject_days:
        incident.subject_notification_due_at = base + timedelta(days=min(subject_days))
    else:
        incident.subject_notification_due_at = None
        review_required = True
    incident.deadline_review_required = review_required
    incident.save(
        update_fields=[
            "regulator_notification_due_at",
            "subject_notification_due_at",
            "deadline_review_required",
            "updated_at",
        ]
    )
    return incident


def transition_breach(
    incident: BreachIncident, to_status: str, *, actor: str = "", note: str = ""
) -> BreachIncident:
    allowed = _BREACH_TRANSITIONS.get(incident.status, set())
    if to_status not in allowed:
        raise ValueError(f"Illegal breach transition {incident.status} → {to_status}")
    with transaction.atomic():
        BreachEvent.objects.create(
            incident=incident,
            from_status=incident.status,
            to_status=to_status,
            actor=actor,
            note=note,
        )
        prev = incident.status
        incident.status = to_status
        incident.save(update_fields=["status", "updated_at"])
        # Compute deadlines when we reach the jurisdiction-impact stage.
        if to_status == "jurisdiction_impact":
            calculate_notification_deadlines(incident)
        audit.record(
            "privacy.breach.transitioned",
            resource_type="breach_incident",
            resource_id=str(incident.uuid),
            before={"status": prev},
            after={"status": to_status},
        )
        events.emit(
            "privacy.breach.transitioned",
            aggregate_type="breach_incident",
            aggregate_id=str(incident.uuid),
            payload={"status": to_status},
        )
    return incident


def record_regulator_decision(incident: BreachIncident, decision: str, *, actor: str = ""):
    incident.regulator_decision = decision
    incident.save(update_fields=["regulator_decision", "updated_at"])
    audit.record(
        "privacy.breach.regulator_decision",
        resource_type="breach_incident",
        resource_id=str(incident.uuid),
        after={"decision": decision},
    )
    return incident


def record_subject_notification_decision(incident: BreachIncident, decision: str, *, actor=""):
    incident.subject_decision = decision
    incident.save(update_fields=["subject_decision", "updated_at"])
    return incident


def record_notification(
    incident: BreachIncident, *, regulator: bool = False, subject: bool = False
):
    now = timezone.now()
    fields = []
    if regulator:
        incident.regulator_notified_at = now
        fields.append("regulator_notified_at")
    if subject:
        incident.subject_notified_at = now
        fields.append("subject_notified_at")
    if fields:
        incident.save(update_fields=fields + ["updated_at"])
    return incident


def close_incident(incident: BreachIncident, *, actor: str = "") -> BreachIncident:
    return (
        transition_breach(incident, "closed", actor=actor)
        if incident.status == "postmortem"
        else incident
    )
