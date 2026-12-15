"""
Double-blind reviews (Spec 09 task 1).

* One review per side (client, provider) per contract, only after the contract is completed.
* Neither side sees the other's review until both have submitted, or 14 days have passed since the
  first one (`reveal_due`, run by the engine `reviews.reveal`).
* Five criteria, 1 to 5 each: quality, communication, timeliness, value, would-rehire.
* Review text goes through the moderation.screen rules (apps.ai.dalel.moderation.screen_text, a
  deterministic baseline, no network). "block" refuses the review, "review" holds it for staff,
  "allow" publishes it on the reveal rules above.
* The provider may post one public response to a client review, once it is public.

A project is the contract. A legacy review (side "") is always visible and is left alone.
"""

from __future__ import annotations

from datetime import timedelta
from decimal import Decimal

from django.db import IntegrityError, transaction
from django.db.models import Q
from django.utils import timezone
from rest_framework.exceptions import APIException, NotFound, ValidationError

from apps.core import audit
from apps.core.events import emit

from .models import Review

CRITERIA = ("quality", "communication", "timeliness", "value", "would_rehire")
REVEAL_AFTER = timedelta(days=14)
MAX_TEXT = 4000
FINAL_MILESTONE_STATES = ("released", "refunded", "split")


class ReviewRefused(APIException):
    status_code = 409
    default_code = "REVIEW_REFUSED"


def side_of(user, project) -> str | None:
    if project.client_user_id and project.client_user_id == user.pk:
        return "client"
    provider = project.provider
    if provider is not None and provider.owner_user_id == user.pk:
        return "provider"
    return None


def is_completed(project) -> bool:
    """Accepted, or every milestone has settled (released, refunded or split)."""
    if project.state == "accepted":
        return True
    states = list(project.milestones.values_list("state", flat=True))
    return bool(states) and all(s in FINAL_MILESTONE_STATES for s in states)


def visible_review_projects(user):
    from apps.core.authz import visible_projects

    return visible_projects(user)


def public_reviews(provider):
    """Reviews the public may read about a provider: legacy rows and revealed client reviews."""
    now = timezone.now()
    return provider.reviews.filter(
        Q(side="", status="submitted")
        | Q(side="client", status="submitted", visible_at__lte=now)
    )


def _moderate(text: str) -> dict:
    from apps.ai.dalel import moderation

    return {**moderation.screen_text(text), "source": "rules"}


def _criteria(data: dict) -> dict:
    raw = data.get("criteria")
    if not isinstance(raw, dict):
        raw = {k: data.get(k) for k in CRITERIA}
    out, errors = {}, {}
    for key in CRITERIA:
        try:
            value = int(raw.get(key))
        except (TypeError, ValueError):
            value = 0
        if not 1 <= value <= 5:
            errors[key] = "Give a whole number from 1 to 5."
        out[key] = value
    if errors:
        raise ValidationError({"criteria": errors})
    return out


def _text(data: dict, key: str) -> str:
    value = data.get(key) or ""
    if not isinstance(value, str):
        raise ValidationError({key: "Text only."})
    value = value.strip()
    if len(value) > MAX_TEXT:
        raise ValidationError({key: f"At most {MAX_TEXT} characters."})
    return value


def submit(user, project, data: dict) -> Review:
    """Write the user's review of this contract. Raises ReviewRefused / ValidationError."""
    side = side_of(user, project)
    if side is None:
        raise NotFound("Contract not found.")
    if not is_completed(project):
        raise ReviewRefused("You can review a contract once it is completed.")
    criteria = _criteria(data)
    body = _text(data, "body")
    private = _text(data, "privateFeedback")
    screen = _moderate(body) if body else {"decision": "allow", "reasons": []}
    if screen["decision"] == "block":
        raise ValidationError({"body": "This text breaks the review rules. Edit it and try again."})
    held = screen["decision"] == "review"
    rating = round(sum(criteria.values()) / len(criteria), 2)
    provider = project.provider
    try:
        with transaction.atomic():
            review = Review.objects.create(
                project=project,
                provider=provider,
                author=user,
                author_name=user.email,
                project_label=project.name,
                side=side,
                rating=rating,
                criteria=criteria,
                body=body,
                private_feedback=private,
                outcome=str(data.get("outcome") or "")[:255],
                status="held" if held else "submitted",
                moderation=screen,
            )
    except IntegrityError:
        raise ReviewRefused("You have already reviewed this contract.") from None
    emit("review.submitted", "review", str(review.uuid), {"rating": rating, "side": side})
    audit.record(
        "review.submitted",
        resource_type="review",
        resource_id=str(review.uuid),
        after={"side": side, "held": held},
    )
    reveal_project(project)
    return review


def reveal_project(project, now=None) -> int:
    """Reveal both reviews of a contract when both are in. Returns how many rows changed."""
    now = now or timezone.now()
    rows = list(Review.objects.filter(project=project, status="submitted").exclude(side=""))
    sides = {r.side for r in rows}
    if sides != {"client", "provider"}:
        return 0
    return _reveal([r for r in rows if r.visible_at is None], now)


def _reveal(rows, now) -> int:
    n = 0
    for review in rows:
        review.visible_at = now
        review.save(update_fields=["visible_at", "updated_at"])
        emit("review.revealed", "review", str(review.uuid), {"side": review.side})
        if review.provider_id and review.side == "client":
            from . import engines

            engines.update_reputation(review.provider)
        n += 1
    return n


def reveal_due(now=None) -> dict:
    """Engine body: reveal reviews whose contract has both sides, or whose window is over."""
    now = now or timezone.now()
    pending = Review.objects.filter(status="submitted", visible_at__isnull=True).exclude(side="")
    both = 0
    for project_id in set(pending.values_list("project_id", flat=True)):
        if project_id is None:
            continue
        project = pending.filter(project_id=project_id).first().project
        both += reveal_project(project, now)
    expired = _reveal(list(pending.filter(created_at__lte=now - REVEAL_AFTER)), now)
    return {"both_submitted": both, "window_over": expired}


def respond(user, review_uuid, text: str) -> Review:
    """The provider's one public response to a revealed client review."""
    text = (text or "").strip() if isinstance(text, str) else ""
    if not text or len(text) > 1500:
        raise ValidationError({"text": "Write a response of up to 1500 characters."})
    try:
        review = Review.objects.select_related("provider").filter(uuid=review_uuid).first()
    except (ValueError, TypeError):
        review = None
    if (
        review is None
        or review.side != "client"
        or review.provider is None
        or review.provider.owner_user_id != user.pk
    ):
        raise NotFound("Review not found.")
    if not review.is_public:
        raise ReviewRefused("You can respond once the review is public.")
    if _moderate(text)["decision"] != "allow":
        raise ValidationError({"text": "This text breaks the review rules. Edit it and try again."})
    updated = Review.objects.filter(pk=review.pk, response_at__isnull=True).update(
        response_text=text, response_at=timezone.now(), updated_at=timezone.now()
    )
    if not updated:
        raise ReviewRefused("You have already responded to this review.")
    review.refresh_from_db()
    audit.record("review.responded", resource_type="review", resource_id=str(review.uuid))
    return review


def status_for(user, project) -> dict:
    """What this user may see about the contract's reviews right now."""
    side = side_of(user, project)
    if side is None:
        raise NotFound("Contract not found.")
    rows = {r.side: r for r in Review.objects.filter(project=project).exclude(side="")}
    mine, theirs = rows.get(side), rows.get("provider" if side == "client" else "client")
    reveal_at = None
    if mine and mine.visible_at is None and mine.status == "submitted":
        reveal_at = mine.created_at + REVEAL_AFTER
    return {
        "side": side,
        "canReview": mine is None and is_completed(project),
        "mine": _shape(mine, own=True) if mine else None,
        "theirs": _shape(theirs, own=False) if theirs and theirs.is_public else None,
        "theirsSubmitted": bool(theirs),  # a fact, not the content
        "revealAt": reveal_at.isoformat() if reveal_at else None,
    }


def _shape(r: Review, *, own: bool) -> dict:
    out = {
        "id": str(r.uuid),
        "side": r.side,
        "rating": r.rating,
        "criteria": r.criteria,
        "body": r.body,
        "status": r.status,
        "visible": r.is_public,
        "response": r.response_text or None,
    }
    if own:
        out["privateFeedback"] = r.private_feedback
    return out


def avg_criteria(reviews) -> Decimal | None:
    """Mean of the five criteria over reviews, on a 0..1 scale ((x - 1) / 4). None if no data."""
    vals = []
    for r in reviews:
        crit = r.criteria or {}
        for key in CRITERIA:
            if key in crit:
                vals.append((float(crit[key]) - 1) / 4)
    return Decimal(str(sum(vals) / len(vals))) if vals else None
