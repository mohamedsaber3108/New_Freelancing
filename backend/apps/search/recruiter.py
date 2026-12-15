"""
Recruiter shortlist (Spec 04 req 6): a client asks for a shortlist, the system retrieves and ranks
providers, invites the best ones to confirm interest, and publishes up to 5 confirmed providers
at the SLA deadline (or sooner once enough confirm).

Everything here is deterministic. The optional "why" text written by the AI gateway (Spec 05) is
not wired: `why_text()` builds the line from the structured reasons and is the fallback that
stays when the gateway exists.

State machine on MatchRequest.status: searching -> collecting -> published.
"""

from __future__ import annotations

import logging
from datetime import timedelta

from django.conf import settings
from django.db import transaction
from django.db.models import Q
from django.utils import timezone

from apps.core import audit
from apps.core.events import emit
from apps.discovery import search as discovery_search
from apps.discovery.models import (
    CandidateMatch,
    InviteStatus,
    MatchInvite,
    MatchRequest,
    MatchStatus,
)
from apps.talent.models import Availability, Provider

from . import ranking

logger = logging.getLogger("usam")

SHORTLIST_SIZE = 5
RETRIEVE_TOP = 15
MIN_CONFIRMED = 3  # fewer than this at the deadline: publish what we have and say why
_SKIP_AVAILABILITY = (Availability.BOOKED, Availability.UNAVAILABLE)
MAX_SLA_HOURS = 72


class RequestClosed(Exception):
    """The match request is not collecting confirmations (not started, published or expired)."""


def sla_hours(requested=None) -> int:
    default = int(getattr(settings, "MATCH_SLA_HOURS", 6))
    if requested in (None, ""):
        return default
    return max(1, min(int(requested), MAX_SLA_HOURS))


def create_request(user, brief: dict, hours=None) -> MatchRequest:
    """Create the request and return at once; the engine does the work (call `enqueue` after)."""
    with transaction.atomic():
        mr = MatchRequest.objects.create(
            user=user,
            mode="talent",
            brief=brief,
            filters={"brief": brief},
            status=MatchStatus.SEARCHING,
            sla_deadline=timezone.now() + timedelta(hours=sla_hours(hours)),
        )
        emit(
            "match.requested", "match_request", str(mr.uuid), {"sla_deadline": str(mr.sla_deadline)}
        )
        audit.record("match.requested", resource_type="match_request", resource_id=str(mr.uuid))
    return mr


def enqueue_shortlist(mr: MatchRequest) -> None:
    """Queue `match.shortlist` for this request (sent after the surrounding transaction commits)."""
    from apps.engine import runner

    runner.enqueue("match.shortlist", {"request_uuid": str(mr.uuid)})


def _filters_from_brief(brief: dict) -> dict:
    raw = {"mode": "talent", "pageSize": 50}
    if brief.get("skills"):
        raw["skills"] = [str(s)[:100] for s in brief["skills"][:20]]
    if brief.get("industry"):
        raw["industries"] = [str(brief["industry"])[:100]]
    if brief.get("budgetMax"):
        raw["maxPrice"] = float(brief["budgetMax"])
    return discovery_search.parse_filters(raw)


def widen_suggestions(brief: dict) -> list[str]:
    out = []
    if brief.get("budgetMax"):
        out.append("raise_budget")
    if len(brief.get("skills") or []) > 1:
        out.append("fewer_required_skills")
    out.append("extend_deadline")
    return out


def why_text(reasons: list[dict]) -> str:
    """Two-line deterministic 'why': the first two structured reasons."""
    labels = [r["label"] for r in reasons[:2] if r.get("label")]
    return ". ".join(labels) if labels else "Relevant experience"


def run_shortlist(request_uuid: str) -> dict:
    """Engine body for `match.shortlist`. Safe to run twice: only a SEARCHING request is worked."""
    with transaction.atomic():
        mr = MatchRequest.objects.select_for_update().filter(uuid=request_uuid).first()
        if mr is None:
            return {"value": "not_found"}
        if mr.status != MatchStatus.SEARCHING:
            return {"value": f"skipped_{mr.status}"}
        brief = mr.brief or {}
        config = ranking.resolve(str(mr.user_id) if mr.user_id else None)
        result = discovery_search.search(
            _filters_from_brief(brief), paginate=False, subject=str(mr.user_id or "")
        )
        top = result["items"][:RETRIEVE_TOP]
        scores = {it["id"]: it for it in top}
        providers = Provider.objects.filter(uuid__in=scores).exclude(
            availability__in=_SKIP_AVAILABILITY
        )
        if mr.user_id:
            providers = providers.exclude(owner_user_id=mr.user_id)  # never invite the requester
        by_uuid = {str(p.uuid): p for p in providers}
        ordered = [it for it in top if it["id"] in by_uuid]

        CandidateMatch.objects.bulk_create(
            CandidateMatch(
                match_request=mr,
                kind="talent",
                target_uuid=it["id"],
                score=it["matchScore"],
                reasons=it["matchReasons"],
                rank=i,
                ranking_version=config.version,
            )
            for i, it in enumerate(top)
        )
        invited = ordered[: int(getattr(settings, "MATCH_INVITE_COUNT", 8))]
        invites = MatchInvite.objects.bulk_create(
            MatchInvite(
                match_request=mr,
                provider=by_uuid[it["id"]],
                rank=i,
                score=it["matchScore"],
                reasons=it["matchReasons"],
            )
            for i, it in enumerate(invited)
        )
        for inv in invites:
            emit(
                "match.invite",
                "provider",
                str(inv.provider.uuid),
                {"request_uuid": str(mr.uuid), "deadline": str(mr.sla_deadline)},
            )
        mr.ranking_version = config.version
        mr.status = MatchStatus.COLLECTING
        mr.save(update_fields=["ranking_version", "status", "updated_at"])
        if not invites:
            publish(mr)
    return {"invited": len(invites), "candidates": len(top)}


def confirmed_target() -> int:
    return int(getattr(settings, "MATCH_CONFIRMED_TARGET", SHORTLIST_SIZE))


def publish(mr: MatchRequest) -> MatchRequest:
    """Publish up to 5 confirmed providers; expire the rest. Caller holds the row lock."""
    interested = list(
        mr.invites.filter(status=InviteStatus.INTERESTED)
        .select_related("provider")
        .order_by("-score", "rank")
    )[:SHORTLIST_SIZE]
    total = mr.invites.count()
    mr.shortlist = [
        {
            "providerId": str(inv.provider.uuid),
            "name": inv.provider.name,
            "score": inv.score,
            "reasons": inv.reasons,
            "why": why_text(inv.reasons),
            "note": inv.note,
            "earliestStart": inv.earliest_start.isoformat() if inv.earliest_start else None,
        }
        for inv in interested
    ]
    if len(interested) < MIN_CONFIRMED:
        mr.outcome_note = (
            f"{len(interested)} of {total} invited providers confirmed before the deadline."
            if total
            else "No available provider matched this brief."
        )
        mr.widen_suggestions = widen_suggestions(mr.brief or {})
    mr.invites.filter(status=InviteStatus.INVITED).update(status=InviteStatus.EXPIRED)
    mr.status = MatchStatus.PUBLISHED
    mr.published_at = timezone.now()
    mr.save()
    emit(
        "match.shortlist_published",
        "match_request",
        str(mr.uuid),
        {"count": len(mr.shortlist), "invited": total},
    )
    audit.record(
        "match.shortlist_published", resource_type="match_request", resource_id=str(mr.uuid)
    )
    return mr


def check_deadlines(now=None) -> dict:
    """Beat job (every 10 min): publish requests at their deadline or with enough confirmations."""
    now = now or timezone.now()
    published = 0
    for pk in MatchRequest.objects.filter(status=MatchStatus.COLLECTING).values_list(
        "pk", flat=True
    ):
        with transaction.atomic():
            mr = MatchRequest.objects.select_for_update().get(pk=pk)
            if mr.status != MatchStatus.COLLECTING:
                continue
            confirmed = mr.invites.filter(status=InviteStatus.INTERESTED).count()
            if (mr.sla_deadline and mr.sla_deadline <= now) or confirmed >= confirmed_target():
                publish(mr)
                published += 1
    return {"published": published}


def providers_of(user):
    """Providers this user may answer for: ones they own or are a member of."""
    return Provider.objects.filter(Q(owner_user=user) | Q(members__user=user)).distinct()


def invites_for(user):
    return (
        MatchInvite.objects.filter(provider__in=providers_of(user))
        .select_related("match_request", "provider")
        .order_by("-created_at")
    )


def respond(user, request_uuid, interested: bool, note: str = "", earliest_start=None):
    """Record a provider's answer. Returns the invite, or None when the caller has no invite."""
    with transaction.atomic():
        invite = (
            invites_for(user)
            .select_for_update(of=("self",))
            .filter(match_request__uuid=request_uuid)
            .first()
        )
        if invite is None:
            return None
        mr = invite.match_request
        if (
            mr.status != MatchStatus.COLLECTING
            or invite.status != InviteStatus.INVITED
            or (mr.sla_deadline and mr.sla_deadline <= timezone.now())
        ):
            raise RequestClosed()
        invite.status = InviteStatus.INTERESTED if interested else InviteStatus.DECLINED
        invite.note = note
        invite.earliest_start = earliest_start
        invite.responded_at = timezone.now()
        invite.save()
        emit(
            "match.invite_responded",
            "match_request",
            str(mr.uuid),
            {"provider": str(invite.provider.uuid), "interested": interested},
        )
        audit.record(
            "match.invite_responded",
            resource_type="match_invite",
            resource_id=str(invite.uuid),
            actor=user,
        )
    return invite
