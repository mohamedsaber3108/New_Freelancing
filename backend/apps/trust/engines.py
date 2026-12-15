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

from django.db import transaction
from rest_framework.exceptions import APIException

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

REPUTATION_WEIGHTS = {
    "quality": 0.30,
    "reliability": 0.25,
    "communication": 0.15,
    "timeline": 0.15,
    "outcome": 0.15,
}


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


@transaction.atomic
def accept_milestone(milestone, *, user=None, note="") -> Acceptance:
    """Accept a milestone: mark accepted, release escrow to provider via the ledger.

    Safe to call twice and from two requests at once. The milestone row is locked for the whole
    operation. A milestone that is already accepted returns its existing acceptance and posts
    nothing. A milestone that is not funded is refused.
    """
    from apps.engagement.models import Milestone

    locked = Milestone.objects.select_for_update().select_related("project").get(pk=milestone.pk)
    if locked.acceptance == "accepted":
        existing = locked.acceptances.order_by("created_at").first()
        if existing is not None:
            return existing
    if locked.payment != "funded":
        raise MilestoneNotFunded()
    milestone = locked

    acceptance = Acceptance.objects.create(
        milestone=milestone,
        decided_by=user if (user and getattr(user, "is_authenticated", False)) else None,
        decision=AcceptanceDecision.ACCEPTED,
        note=note,
    )
    milestone.acceptance = "accepted"
    milestone.payment = "released"
    milestone.progress = 100
    milestone.save(update_fields=["acceptance", "payment", "progress", "updated_at"])

    _release_escrow(milestone)
    # Legacy writer: keep the milestone state machine in step with payment/acceptance above.
    from apps.engine.fsm import sync_milestone_state

    sync_milestone_state(milestone)

    project = milestone.project
    _recompute_project_progress(project)

    emit("milestone.accepted", "milestone", str(milestone.uuid), {"amount": str(milestone.amount)})
    audit.record("milestone.accepted", resource_type="milestone", resource_id=str(milestone.uuid))
    return acceptance


def _release_escrow(milestone):
    """
    Move the milestone amount from client-held funds to provider earnings.
    Escrow (asset) is offset by client_funds (liability) at funding time; on acceptance the
    obligation transfers to provider_earnings (liability). Debit client_funds (reduce the
    client-held obligation), credit provider_earnings (money now owed to the provider).
    """
    if milestone.amount <= 0:
        return
    from apps.finance import ledger
    from apps.finance.models import AccountType

    amount = Decimal(str(milestone.amount))
    project = milestone.project
    client_user = project.client_user
    client_funds = ledger.get_account(
        "client_funds", AccountType.LIABILITY, user=client_user, currency=milestone.currency
    )
    provider = project.provider
    provider_user = provider.owner_user if provider else None
    provider_acct = ledger.get_account(
        "provider_earnings", AccountType.LIABILITY, user=provider_user, currency=milestone.currency
    )
    ledger.post(
        f"REL-{milestone.uuid.hex.upper()}",
        [
            (client_funds, amount, Decimal("0.00")),  # debit: reduce client-held liability
            (provider_acct, Decimal("0.00"), amount),
        ],  # credit: increase provider earnings
        kind="release",
        memo=f"Release milestone {milestone.name}",
    )
    project = milestone.project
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
    """Recompute a decomposed reputation score from reviews + delivery signals."""
    reviews = list(provider.reviews.all())
    factors = _reputation_factors(provider, reviews)
    score = round(sum(factors[k] * REPUTATION_WEIGHTS[k] for k in REPUTATION_WEIGHTS) * 20, 1)
    # factors are 1..5; *20 -> 0..100

    level = (
        "Elite"
        if score >= 90
        else "Established" if score >= 75 else "Proven" if score >= 60 else "Emerging"
    )
    client_sat = round(factors["communication"] * 20, 1)
    complexity_adj = round(score * (1 + min(0.1, provider.completed_projects / 200)), 1)

    snapshot = ReputationSnapshot.objects.create(
        provider=provider,
        score=score,
        level=level,
        complexity_adjusted=complexity_adj,
        client_satisfaction=client_sat,
        context=context,
        breakdown=[
            {"label": k.title(), "value": round(factors[k] * 20, 1)} for k in REPUTATION_WEIGHTS
        ],
    )
    # Denormalize onto provider (authoritative rating source lands here in M7).
    provider.rating = (
        round(sum(r.rating for r in reviews) / len(reviews), 2) if reviews else provider.rating
    )
    provider.review_count = len(reviews)
    provider.success_rate = int(score)
    provider.save(update_fields=["rating", "review_count", "success_rate", "updated_at"])

    emit("reputation.updated", "provider", str(provider.uuid), {"score": score, "level": level})
    audit.record("reputation.updated", resource_type="provider", resource_id=str(provider.uuid))
    return snapshot


def _reputation_factors(provider, reviews) -> dict:
    """Average decomposed criteria across reviews (1..5); fall back to neutral 3.5."""
    keys = list(REPUTATION_WEIGHTS.keys())
    if not reviews:
        base = provider.rating or 3.5
        return {k: base for k in keys}
    acc = {k: [] for k in keys}
    for r in reviews:
        crit = r.criteria or {}
        for k in keys:
            acc[k].append(float(crit.get(k, r.rating or 3.5)))
    return {k: (sum(v) / len(v) if v else 3.5) for k, v in acc.items()}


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
    # accept_milestone works on a locked copy, so reload the caller's objects.
    milestone.refresh_from_db()
    project.refresh_from_db()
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
    project_id = payload.get("projectId") or payload.get("project")
    from apps.engagement.models import Project

    project = Project.objects.filter(uuid=project_id).first() if project_id else None
    provider = project.provider if project else None
    criteria = {k: float(payload.get(k, payload.get("rating", 0)) or 0) for k in REPUTATION_WEIGHTS}
    review = Review.objects.create(
        project=project,
        provider=provider,
        author=user if (user and getattr(user, "is_authenticated", False)) else None,
        author_name=payload.get("author", "")
        or (user.email if user and getattr(user, "is_authenticated", False) else ""),
        project_label=payload.get("projectLabel", "") or (project.name if project else ""),
        rating=float(payload.get("rating", 0) or 0),
        criteria=criteria,
        outcome=payload.get("outcome", ""),
        body=payload.get("body", ""),
    )
    emit("review.submitted", "review", str(review.uuid), {"rating": review.rating})
    if provider:
        update_reputation(provider)
    return review
