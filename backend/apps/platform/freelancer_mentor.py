"""
Peer review of a first proposal (Spec 10 task 11, Req 6.1, optional).

A provider who has never delivered a project may ask for a review of their FIRST proposal (the one
proposal they have written). Any other provider who has delivered at least one project may read
the cover letter and leave a comment. It is free and one-off: one request per proposal, one
reviewer, one comment. The reviewer sees only the cover letter: no client, no request title, no
price. The requester is told when the comment arrives.

shortcut: there is no mentor roster or rating of reviewers. Anyone eligible can answer; add a
roster if the queue needs curating.
"""

from __future__ import annotations

from django.db import transaction
from django.utils import timezone
from rest_framework.exceptions import NotFound, PermissionDenied, ValidationError

from apps.core import audit

MIN_COMMENT = 20
MAX_COMMENT = 2000
MIN_LETTER = 40  # nothing to review below this


def _provider(user):
    from apps.talent.models import Provider

    return Provider.objects.filter(owner_user=user).order_by("created_at").first()


def is_new(user) -> bool:
    p = _provider(user)
    return p is None or p.completed_projects == 0


def can_review(user) -> bool:
    p = _provider(user)
    return bool(p and p.completed_projects >= 1)


def _view(r, *, with_letter=False) -> dict:
    out = {
        "id": str(r.uuid),
        "status": r.status,
        "comment": r.comment if r.status == "done" else "",
        "createdAt": r.created_at.isoformat(),
        "reviewedAt": r.reviewed_at.isoformat() if r.reviewed_at else None,
    }
    if with_letter:
        out["coverLetter"] = r.proposal.cover_letter
    return out


def mine(user) -> dict | None:
    from apps.platform.models import ProposalReviewRequest

    r = (
        ProposalReviewRequest.objects.filter(requester=user)
        .exclude(status="cancelled")
        .order_by("-created_at")
        .first()
    )
    return _view(r) if r else None


def state(user) -> dict:
    """What the launchpad shows: my request, whether I may ask, and whether I may review."""
    from apps.engagement.models import Proposal

    rows = list(Proposal.objects.filter(freelancer=user).values_list("uuid", flat=True)[:2])
    request = mine(user)
    can_ask = is_new(user) and len(rows) == 1 and request is None
    return {
        "request": request,
        "canRequest": can_ask,
        "proposalId": str(rows[0]) if can_ask else None,
        "canReview": can_review(user),
    }


@transaction.atomic
def request_review(user, proposal_uuid) -> dict:
    from apps.engagement.models import Proposal
    from apps.platform.models import ProposalReviewRequest

    if not is_new(user):
        raise PermissionDenied("Reviews are for your first proposal, before your first delivery.")
    proposals = list(Proposal.objects.filter(freelancer=user).order_by("created_at")[:2])
    prop = next((p for p in proposals if str(p.uuid) == str(proposal_uuid)), None)
    if prop is None:
        raise NotFound("Proposal not found.")
    if len(proposals) != 1:
        raise PermissionDenied("Reviews are for your first proposal only.")
    if len((prop.cover_letter or "").strip()) < MIN_LETTER:
        raise ValidationError(
            {"proposalId": "Write the cover letter first (at least 40 characters)."}
        )
    if ProposalReviewRequest.objects.filter(proposal=prop).exists():
        raise ValidationError({"proposalId": "You already asked for a review of this proposal."})
    r = ProposalReviewRequest.objects.create(proposal=prop, requester=user)
    audit.record(
        "proposal_review.requested", resource_type="proposal_review", resource_id=str(r.uuid),
        actor=user,
    )  # fmt: skip
    return _view(r)


def queue(user) -> list[dict]:
    from apps.platform.models import ProposalReviewRequest

    if not can_review(user):
        raise PermissionDenied("Only providers who have delivered a project can review.")
    rows = (
        ProposalReviewRequest.objects.filter(status="open")
        .exclude(requester=user)
        .select_related("proposal")
        .order_by("created_at")[:20]
    )
    return [_view(r, with_letter=True) for r in rows]


@transaction.atomic
def submit_review(user, request_uuid, comment: str) -> dict:
    from apps.platform.models import ProposalReviewRequest
    from apps.platform.notify import notify

    if not can_review(user):
        raise PermissionDenied("Only providers who have delivered a project can review.")
    comment = (comment or "").strip()
    if not MIN_COMMENT <= len(comment) <= MAX_COMMENT:
        raise ValidationError(
            {"comment": f"Write between {MIN_COMMENT} and {MAX_COMMENT} characters."}
        )
    r = (
        ProposalReviewRequest.objects.select_for_update(of=("self",))
        .select_related("proposal")
        .filter(uuid=request_uuid, status="open")
        .exclude(requester=user)
        .first()
    )
    if r is None:
        raise NotFound("This request is not open.")
    r.reviewer, r.comment, r.status, r.reviewed_at = user, comment, "done", timezone.now()
    r.save()
    notify(
        r.requester, "proposal_review.done", str(r.uuid),
        {
            "title": "Your first proposal was reviewed",
            "body": "A provider left a comment on your cover letter.",
            "titleAr": "تمت مراجعة عرضك الأول",
            "bodyAr": "ترك أحد مقدّمي الخدمة تعليقًا على خطابك التعريفي.",
            "category": "projects",
        },
    )  # fmt: skip
    audit.record(
        "proposal_review.done", resource_type="proposal_review", resource_id=str(r.uuid), actor=user
    )
    return _view(r, with_letter=True)
