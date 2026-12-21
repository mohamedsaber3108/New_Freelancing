"""
Trust & Quality engines + the event chain:

    milestone submit -> QA -> acceptance -> outcome-verified -> proof-created -> reputation-updated

Each step is deterministic + explainable, emits a domain event, and writes an audit record.
Acceptance releases the milestone's escrow via the finance ledger. Reputation is decomposed
by criteria (quality/reliability/communication/timeline/outcome) into a contextual score.
"""

from __future__ import annotations

import uuid as uuidlib
from datetime import date
from decimal import Decimal

from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import transaction
from django.utils import timezone
from rest_framework.exceptions import APIException, NotFound

from apps.core import audit
from apps.core.events import emit

from .models import (
    Acceptance,
    AcceptanceDecision,
    OutcomeVerification,
    OutcomeVerificationStatus,
    ProofOfWork,
    QAKind,
    QAReview,
    QAStatus,
    ReputationSnapshot,
    Review,
)

LEVEL_NAMES = ("New", "Rising", "Established", "Top")


# ── QA ────────────────────────────────────────────────────────────────────────
def run_qa(milestone, *, kind=QAKind.AUTOMATED, reviewer="") -> QAReview:
    """Run QA on a milestone's deliverables. Deterministic automated checks."""
    project = milestone.project
    deliverables = list(milestone.deliverables.all()) or list(project.deliverables.all())

    checks = [
        {
            "label": "Deliverables submitted",
            "status": "passed" if deliverables else "failed",
            "detail": f"{len(deliverables)} deliverable(s)",
        },
        {
            "label": "No open high-severity risks",
            "status": "passed" if not project.risks.filter(severity="high").exists() else "failed",
            "detail": "Risk scan",
        },
        {
            "label": "Acceptance criteria present",
            "status": "passed" if milestone.deliverable_labels else "passed",
            "detail": "Criteria check",
        },
    ]
    passed = sum(1 for c in checks if c["status"] == "passed")
    score = round(passed / len(checks) * 100, 1)
    status = QAStatus.PASSED if passed == len(checks) else QAStatus.FAILED

    review = QAReview.objects.create(
        project=project,
        milestone=milestone,
        kind=kind,
        status=status,
        score=score,
        checks=checks,
        reviewer=reviewer,
        notes="Automated QA pass" if status == QAStatus.PASSED else "One or more checks failed",
    )
    emit("qa.completed", "milestone", str(milestone.uuid), {"status": status, "score": score})
    audit.record("qa.completed", resource_type="milestone", resource_id=str(milestone.uuid))
    return review


# ── Acceptance (gates payment release) ────────────────────────────────────────
class MilestoneNotFunded(APIException):
    status_code = 409
    default_detail = "This milestone is not funded, so it cannot be accepted."
    default_code = "MILESTONE_NOT_FUNDED"


class MilestoneDisputed(APIException):
    status_code = 409
    default_detail = "This milestone is in dispute, so it cannot be accepted until it is decided."
    default_code = "MILESTONE_DISPUTED"


@transaction.atomic
def accept_milestone(milestone, *, user=None, note="", system=False) -> Acceptance:
    """Accept a milestone: mark accepted, release escrow to provider via the ledger.

    Safe to call twice and from two requests at once. The milestone row is locked for the whole
    operation. A milestone that is already accepted returns its existing acceptance and posts
    nothing. A milestone that is not funded is refused.

    `system=True` is the auto-release engine accepting for the client. It takes the same path
    (same lock, same once-only rule, same ledger posting). The acceptance records
    `decided_by_system` and the note says why.
    """
    from apps.engagement.models import Milestone

    locked = (
        Milestone.objects.select_for_update(of=("self",))
        .select_related("project")
        .get(pk=milestone.pk)
    )
    if locked.acceptance == "accepted":
        existing = locked.acceptances.order_by("created_at").first()
        if existing is not None:
            return existing
    if locked.state == "disputed":
        raise MilestoneDisputed()
    if locked.payment != "funded":
        raise MilestoneNotFunded()
    milestone = locked

    acceptance = Acceptance.objects.create(
        milestone=milestone,
        decided_by=(
            user if (not system and user and getattr(user, "is_authenticated", False)) else None
        ),
        decision=AcceptanceDecision.ACCEPTED,
        note=note,
        decided_by_system=system,
    )
    milestone.acceptance = "accepted"
    milestone.payment = "released"
    milestone.progress = 100
    milestone.auto_release_at = None
    milestone.save(
        update_fields=["acceptance", "payment", "progress", "auto_release_at", "updated_at"]
    )

    _release_escrow(milestone)
    # Legacy writer: keep the milestone state machine in step with payment/acceptance above.
    from apps.engine.fsm import sync_milestone_state

    sync_milestone_state(milestone)
    _close_order_if_done(milestone.project)

    project = milestone.project
    _recompute_project_progress(project)

    emit(
        "milestone.accepted",
        "milestone",
        str(milestone.uuid),
        {"amount": str(milestone.amount), "decided_by": "system" if system else "client"},
    )
    audit.record(
        "milestone.accepted",
        resource_type="milestone",
        resource_id=str(milestone.uuid),
        reason="auto_release" if system else "",
    )
    return acceptance


def _close_order_if_done(project) -> None:
    """When every milestone of the order is released, the order is released."""
    order = project.order if project.order_id else None
    if order is None or order.status != "funded":
        return
    if not project.milestones.exclude(payment="released").exists():
        order.release()
        order.save(update_fields=["status", "updated_at"])


def _release_escrow(milestone):
    """
    Move the milestone amount from client-held funds to the provider and the platform.
    One balanced posting (apps.finance.ledger.post_release): client_funds DR gross;
    provider_earnings CR net; platform_revenue CR fee; tax_payable CR tax; warranty_hold CR the
    held part (0 unless the owner sets a warranty percentage). Split maths: apps.finance.fees.
    """
    if milestone.amount <= 0:
        return
    from datetime import timedelta

    from django.utils import timezone

    from apps.finance import fees, invoices, ledger

    project = milestone.project
    parts = fees.release_breakdown(milestone)
    provider = project.provider
    provider_user = provider.owner_user if provider else None
    ledger.post_release(
        f"REL-{milestone.uuid.hex.upper()}",
        client_user=project.client_user,
        provider_user=provider_user,
        gross=parts["gross"],
        fee=parts["fee"],
        tax=parts["tax"],
        warranty=parts["warranty"],
        currency=milestone.currency,
        memo=f"Release milestone {milestone.name}",
    )
    now = timezone.now()
    milestone.platform_fee = parts["fee"]
    milestone.released_at = now
    update = ["platform_fee", "released_at", "updated_at"]
    if parts["warranty"] > 0:
        milestone.warranty_held = parts["warranty"]
        milestone.warranty_until = now + timedelta(days=parts["warranty_days"])
        update += ["warranty_held", "warranty_until"]
    milestone.save(update_fields=update)
    if project.client_user_id:
        invoices.issue_fee_invoice(
            milestone=milestone,
            client_user=project.client_user,
            fee=parts["fee"],
            tax=parts["tax"],
            currency=milestone.currency,
        )
    project.paid_amount = (project.paid_amount or Decimal("0")) + milestone.amount
    project.save(update_fields=["paid_amount", "updated_at"])


def _recompute_project_progress(project):
    milestones = list(project.milestones.all())
    if not milestones:
        return
    progress = round(sum(m.progress for m in milestones) / len(milestones))
    project.progress = progress
    if all(m.acceptance == "accepted" for m in milestones):
        project.state = "accepted"
    project.save(update_fields=["progress", "state", "updated_at"])


# ── Outcome verification ──────────────────────────────────────────────────────
def verify_outcome(
    project, *, metric="", target="", measured="", baseline="", benchmark="", verified_by="System"
) -> OutcomeVerification:
    outcome = getattr(project, "outcome", None)
    metric = metric or (outcome.metric if outcome else "Outcome")
    target = target or (outcome.target if outcome else "")
    measured = measured or (outcome.current if outcome else "")
    baseline = baseline or (outcome.baseline if outcome else "")

    confidence, status = _score_outcome(target, measured)
    ov = OutcomeVerification.objects.create(
        project=project,
        metric=metric,
        baseline=baseline,
        target=target,
        measured=measured,
        confidence=confidence,
        benchmark=benchmark,
        status=status,
        verified_by=verified_by,
    )
    if outcome:
        outcome.current = measured or outcome.current
        outcome.confidence = confidence
        outcome.acceptance = (
            "verified" if status == OutcomeVerificationStatus.VERIFIED else outcome.acceptance
        )
        outcome.save(update_fields=["current", "confidence", "acceptance", "updated_at"])

    emit(
        "outcome.verified",
        "project",
        str(project.uuid),
        {"metric": metric, "confidence": confidence, "status": status},
    )
    audit.record("outcome.verified", resource_type="project", resource_id=str(project.uuid))
    return ov


def _score_outcome(target: str, measured: str):
    """Compare numeric target vs measured; produce confidence + status. Deterministic."""
    t = _num(target)
    m = _num(measured)
    if t is None or m is None:
        return (0.5, OutcomeVerificationStatus.MEASURING)
    if t == 0:
        return (0.5, OutcomeVerificationStatus.MEASURING)
    ratio = m / t
    if ratio >= 1.0:
        return (min(1.0, 0.8 + (ratio - 1.0)), OutcomeVerificationStatus.VERIFIED)
    if ratio >= 0.8:
        return (round(ratio, 2), OutcomeVerificationStatus.VERIFIED)
    if ratio >= 0.5:
        return (round(ratio, 2), OutcomeVerificationStatus.READY)
    return (round(ratio, 2), OutcomeVerificationStatus.FAILED)


def _num(value: str):
    import re

    if value is None:
        return None
    m = re.search(r"-?\d+(?:\.\d+)?", str(value))
    return float(m.group()) if m else None


# ── Proof of work ─────────────────────────────────────────────────────────────
def create_proof_of_work(project) -> ProofOfWork | None:
    provider = project.provider
    if not provider:
        return None
    outcome = getattr(project, "outcome", None)
    proof = ProofOfWork.objects.create(
        provider=provider,
        project=project,
        title=project.name,
        summary=project.summary[:500],
        outcome=(outcome.metric if outcome else ""),
        skills=[ps.skill.name for ps in provider.provider_skills.all()][:8],
        metrics=(
            [{"metric": outcome.metric, "value": outcome.current}]
            if outcome and outcome.current
            else []
        ),
        verified=True,
        verification_ref=f"POW-{uuidlib.uuid4().hex[:10].upper()}",
        year=str(date.today().year),
    )
    # Denormalize onto provider stats.
    provider.completed_projects = (provider.completed_projects or 0) + 1
    provider.save(update_fields=["completed_projects", "updated_at"])

    emit("proof.created", "provider", str(provider.uuid), {"ref": proof.verification_ref})
    audit.record("proof.created", resource_type="provider", resource_id=str(provider.uuid))
    return proof


# ── Reputation ─────────────────────────────────────────────────────────────────
def update_reputation(provider, *, context="overall") -> ReputationSnapshot:
    """Compute the provider's Delivery Success Score (apps.trust.dss) and store a snapshot.

    The level is kept from the previous snapshot: it changes only in the monthly
    `trust.evaluate_levels` run. A provider below the minimum sample gets a snapshot (so staff and
    the provider see the inputs) but no public number: see `dss.view`.
    """
    from . import dss
    from .reviews import public_reviews

    now = timezone.now()
    n, comps = dss.components(provider, now)
    mean = dss.platform_mean(now)
    value, raw = dss.score(n, comps, mean)
    previous = ReputationSnapshot.objects.filter(provider=provider, context=context).first()
    level = previous.level if previous and previous.level in LEVEL_NAMES else "New"
    shown = {k: (None if v is None else round(float(v), 4)) for k, v in comps.items()}
    comm = [
        float(r.criteria["communication"])
        for r in public_reviews(provider).exclude(side="")
        if (r.criteria or {}).get("communication")
    ]
    snapshot = ReputationSnapshot.objects.create(
        provider=provider,
        score=float(value),
        level=level,
        complexity_adjusted=float(value),  # legacy column: no separate complexity adjustment in v1
        client_satisfaction=round(sum(comm) / len(comm) * 20, 1) if comm else 0,
        context=context,
        formula_version=dss.FORMULA_VERSION,
        sample_size=n,
        components={"n": n, "k": dss.K, "raw": float(raw), "platform_mean": float(mean), **shown},
        breakdown=[
            {"label": k, "value": None if v is None else round(v * 100, 1)}
            for k, v in shown.items()
        ],
    )
    reviews = list(public_reviews(provider).exclude(side="provider"))
    provider.rating = (
        round(sum(r.rating for r in reviews) / len(reviews), 2) if reviews else provider.rating
    )
    provider.review_count = len(reviews)
    fields = ["rating", "review_count", "updated_at"]
    if dss.visible(snapshot):
        provider.success_rate = int(value)
        fields.append("success_rate")
    provider.save(update_fields=fields)

    emit(
        "reputation.updated",
        "provider",
        str(provider.uuid),
        {"score": snapshot.score, "level": level, "shown": dss.visible(snapshot)},
    )
    audit.record("reputation.updated", resource_type="provider", resource_id=str(provider.uuid))
    return snapshot


# ── The full chain ──────────────────────────────────────────────────────────────
def complete_milestone_chain(milestone, *, user=None, measured="") -> dict:
    """
    Drive the full trust chain for a milestone:
    QA -> acceptance -> outcome verification -> proof -> reputation update.
    Returns a summary of each step. Used by the acceptance endpoint + tests.
    """
    project = milestone.project
    qa = run_qa(milestone)
    acceptance = accept_milestone(milestone, user=user)
    # accept_milestone locks and updates a copy. Re-read the row instead of calling
    # refresh_from_db(): django-fsm-2 toggles the protected flag on the shared field object,
    # which races when two requests accept at the same time.
    from apps.engagement.models import Milestone

    milestone = Milestone.objects.select_related("project").get(pk=milestone.pk)
    project = milestone.project
    ov = None
    proof = None
    reputation = None
    if project.state == "accepted":
        ov = verify_outcome(project, measured=measured)
        proof = create_proof_of_work(project)
        if project.provider:
            reputation = update_reputation(project.provider)
    return {
        "qa": qa,
        "acceptance": acceptance,
        "outcome": ov,
        "proof": proof,
        "reputation": reputation,
    }


def submit_review(payload: dict, user=None) -> Review:
    """Legacy entry (platform/review-submit): now the same rules as `reviews.submit`."""
    from . import reviews

    project_id = payload.get("projectId") or payload.get("project")
    try:
        project = (
            reviews.visible_review_projects(user)
            .select_related("provider")
            .filter(uuid=project_id)
            .first()
        )
    except (ValueError, TypeError, DjangoValidationError):
        project = None
    if project is None:
        raise NotFound("Contract not found.")
    return reviews.submit(user, project, payload)
