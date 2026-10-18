"""
Governance tests (prompt §8/§11/§12/§13): processor activation gates, transfer workflow +
transfer-blocks-processor-activation, breach state machine + jurisdiction-derived deadlines.
"""

import pytest

from apps.legal import governance
from apps.legal.models import BreachIncident, Jurisdiction, JurisdictionRuleSet, Processor

pytestmark = pytest.mark.django_db


def _processor(**kw):
    defaults = dict(legal_name="Acme Cloud", service_name="Hosting", category="hosting")
    defaults.update(kw)
    return Processor.objects.create(**defaults)


# ── Processor activation gates ────────────────────────────────────────────────
@pytest.mark.integration
def test_processor_cannot_activate_without_reviews():
    p = _processor()
    with pytest.raises(PermissionError):
        governance.activate_processor(p)


@pytest.mark.integration
def test_processor_activates_after_all_reviews():
    p = _processor(processing_countries=[])  # no transfer requirement
    governance.submit_for_security_review(p)
    governance.approve_security_review(p)
    governance.approve_privacy_review(p)
    governance.approve_transfer_review(p)
    governance.approve_contract_review(p)
    governance.activate_processor(p)
    p.refresh_from_db()
    assert p.status == "active"


# ── Transfer blocks processor activation ──────────────────────────────────────
@pytest.mark.security
def test_processor_requiring_transfer_blocked_without_approved_transfer():
    # A jurisdiction that requires cross-border transfer review.
    j = Jurisdiction.objects.create(code="EG", name="Egypt")
    JurisdictionRuleSet.objects.create(
        jurisdiction=j, rule_version="t", cross_border_permit_review_required=True
    )
    p = _processor(processing_countries=["EG"])
    governance.submit_for_security_review(p)
    governance.approve_security_review(p)
    governance.approve_privacy_review(p)
    governance.approve_transfer_review(p)
    governance.approve_contract_review(p)
    # Reviews complete, but no approved DataTransfer → activation must fail.
    with pytest.raises(PermissionError):
        governance.activate_processor(p)

    # Now approve a transfer and it should activate.
    transfer = governance.create_transfer(p, origin="SA", destination="EG")
    assessment = governance.create_assessment(transfer, safeguard_type="scc")
    governance.approve_assessment(assessment, actor="privacy_admin")
    governance.activate_processor(p)
    p.refresh_from_db()
    assert p.status == "active"


@pytest.mark.integration
def test_transfer_assessment_approval_marks_transfer_approved():
    p = _processor()
    transfer = governance.create_transfer(p, origin="SA", destination="EG")
    assessment = governance.create_assessment(transfer)
    governance.approve_assessment(assessment, actor="x")
    transfer.refresh_from_db()
    assert transfer.status == "approved"


# ── Breach workflow ───────────────────────────────────────────────────────────
@pytest.mark.integration
def test_breach_illegal_transition_rejected():
    inc = BreachIncident.objects.create(status="detected")
    with pytest.raises(ValueError):
        governance.transition_breach(inc, "closed")


@pytest.mark.integration
def test_breach_deadlines_from_jurisdiction_rule_set():
    from django.utils import timezone

    j = Jurisdiction.objects.create(code="EG", name="Egypt")
    JurisdictionRuleSet.objects.create(
        jurisdiction=j,
        rule_version="b",
        breach_authority_notification_hours=72,
        breach_subject_notification_days=3,
    )
    inc = BreachIncident.objects.create(
        status="detected", jurisdictions=["EG"], awareness_at=timezone.now()
    )
    governance.transition_breach(inc, "triage")
    governance.transition_breach(inc, "containment")
    governance.transition_breach(inc, "assessment")
    governance.transition_breach(inc, "jurisdiction_impact")  # triggers deadline calc
    inc.refresh_from_db()
    assert inc.regulator_notification_due_at is not None
    assert inc.subject_notification_due_at is not None
    assert inc.deadline_review_required is False


@pytest.mark.integration
def test_breach_deadline_review_required_when_rule_unset():
    j = Jurisdiction.objects.create(code="ZZ", name="Nowhere")
    JurisdictionRuleSet.objects.create(
        jurisdiction=j,
        rule_version="z",
        breach_authority_notification_hours=0,
        breach_subject_notification_days=0,
    )
    inc = BreachIncident.objects.create(status="jurisdiction_impact", jurisdictions=["ZZ"])
    governance.calculate_notification_deadlines(inc)
    inc.refresh_from_db()
    # No fabricated deadline; flagged for legal review instead.
    assert inc.regulator_notification_due_at is None
    assert inc.deadline_review_required is True


@pytest.mark.integration
def test_breach_full_lifecycle_to_closed():
    inc = BreachIncident.objects.create(status="detected")
    for nxt in [
        "triage",
        "containment",
        "assessment",
        "jurisdiction_impact",
        "regulator_decision",
        "subject_decision",
        "notification",
        "remediation",
        "postmortem",
        "closed",
    ]:
        governance.transition_breach(inc, nxt)
    inc.refresh_from_db()
    assert inc.status == "closed"
    assert inc.events.count() == 10
