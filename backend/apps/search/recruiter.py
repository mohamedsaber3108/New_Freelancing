"""
Recruiter shortlist (Spec 04 req 6): a client asks for a shortlist, the system retrieves and ranks
providers, invites the best ones to confirm interest, and publishes up to 5 confirmed providers
at the SLA deadline (or sooner once enough confirm).

The ranking, the invites and the publishing are deterministic. The "why" line of each finalist is
worded by the AI gateway (engine `match.explain`, Spec 05) only when that engine is switched on;
`why_text()` builds the line from the structured reasons and stays the answer whenever the engine
is off, over budget, slow, or its answer is rejected (for example it names a number the reasons
do not contain).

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


def _finalists(mr: MatchRequest) -> list[MatchInvite]:
    return list(
        mr.invites.filter(status=InviteStatus.INTERESTED)
        .select_related("provider")
        .order_by("-score", "rank")
    )[:SHORTLIST_SIZE]


def ai_why_lines(mr: MatchRequest) -> dict[str, str]:
    """Provider uuid -> the gateway's wording of the 'why' line. Empty when the engine is off or
    fails, so every caller falls back to `why_text`. Runs in an engine job, never under a lock."""
    from apps.ai import routing
    from apps.ai.dalel import runtime
    from apps.ai.dalel.base import ENGINES

    try:
        if not routing.is_live(routing.get_config("match.explain")):
            return {}
        finalists = _finalists(mr)
        if not finalists:
            return {}
        candidates = [
            {
                "id": str(inv.provider.uuid),
                "name": inv.provider.name,
                "why": [r["label"] for r in inv.reasons[:2] if r.get("label")],
                "risk": {"level": "low", "note": ""},
            }
            for inv in finalists
        ]
        payload = {"brief": mr.brief or {}, "_candidates": candidates}
        defn = ENGINES["match.explain"]
        baseline = defn.baseline(payload, None)
        view, ai_status, *_ = runtime.refine(defn, payload, baseline, None)
        if ai_status not in ("ok", "cache"):
            return {}
        # A unit the model did not improve comes back as the engine's own baseline text; keep
        # only the lines it actually reworded, the rest use `why_text`.
        plain = {i["id"]: i["why"] for i in baseline["items"]}
        return {
            i["id"]: i["why"] for i in view["items"] if i.get("why") and i["why"] != plain[i["id"]]
        }
    except Exception:  # noqa: BLE001 - the shortlist must publish with the deterministic text
        logger.exception("match.why_lines_failed request=%s", mr.uuid)
        return {}


def publish(mr: MatchRequest, why: dict[str, str] | None = None) -> MatchRequest:
    """Publish up to 5 confirmed providers; expire the rest. Caller holds the row lock.

    `why` holds gateway-written lines by provider uuid; a provider without one gets `why_text`.
    """
    why = why or {}
    interested = _finalists(mr)
    total = mr.invites.count()
    mr.shortlist = [
        {
            "providerId": str(inv.provider.uuid),
            "name": inv.provider.name,
            "score": inv.score,
            "reasons": inv.reasons,
            "why": why.get(str(inv.provider.uuid)) or why_text(inv.reasons),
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
        # Look first without a lock: the model call for the 'why' lines must not hold one.
        peek = MatchRequest.objects.get(pk=pk)
        if not _due(peek, now):
            continue
        why = ai_why_lines(peek)
        with transaction.atomic():
            mr = MatchRequest.objects.select_for_update().get(pk=pk)
            if mr.status != MatchStatus.COLLECTING or not _due(mr, now):
                continue
            publish(mr, why)
            published += 1
    return {"published": published}


def _due(mr: MatchRequest, now) -> bool:
    if mr.status != MatchStatus.COLLECTING:
        return False
    confirmed = mr.invites.filter(status=InviteStatus.INTERESTED).count()
    return bool((mr.sla_deadline and mr.sla_deadline <= now) or confirmed >= confirmed_target())


_INVITE_TEXT = {
    "en": {
        "title": "A client wants to know if you are available",
        "body": "Confirm or decline before the deadline so the client can shortlist you.",
    },
    "ar": {
        "title": "عميل يسأل هل أنت متاح لمشروعه",
        "body": "أكّد أو اعتذر قبل الموعد النهائي ليتمكن العميل من إضافتك إلى القائمة المختصرة.",
    },
}
_INVITE_ROLES = ("owner", "admin", "manager")  # members who can answer for a team or agency


def invite_recipients(provider: Provider) -> list:
    """The owner, plus the team members who may answer for the provider (not every member)."""
    users = {provider.owner_user_id: provider.owner_user}
    for m in provider.members.filter(role__in=_INVITE_ROLES).select_related("user"):
        users.setdefault(m.user_id, m.user)
    return [u for u in users.values() if u is not None and u.is_active]


def notify_invite(event: dict) -> dict:
    """Engine body for `match.notify_invite` (outbox event `match.invite`): tell the provider.

    One in-app notification per recipient (category "matches"); the channels the person chose
    (push, email, digest) are applied by `notify.fan_out`. Nothing is sent for an invite that
    is already answered or whose request is no longer collecting. The notification carries the
    request id and the page that answers it (`/freelancer/opportunities`), and the answer itself
    is `POST /discovery/match-requests/<id>/respond`.
    """
    from apps.platform.notify import _lang, notify

    body = event.get("payload") or {}
    provider = (
        Provider.objects.filter(uuid=event.get("aggregate_id")).select_related("owner_user").first()
    )
    invite = (
        MatchInvite.objects.select_related("match_request")
        .filter(match_request__uuid=body.get("request_uuid"), provider=provider)
        .first()
        if provider
        else None
    )
    if invite is None:
        return {"value": "no_invite"}
    if invite.status != InviteStatus.INVITED or invite.match_request.status != (
        MatchStatus.COLLECTING
    ):
        return {"value": "closed"}
    sent = 0
    for user in invite_recipients(provider):
        text = _INVITE_TEXT[_lang(user)]
        made = notify(
            user,
            "match.invite",
            str(invite.match_request.uuid),
            {
                "category": "matches",
                "title": text["title"],
                "body": text["body"],
                "requestId": str(invite.match_request.uuid),
                "deadline": body.get("deadline", ""),
                "path": "/freelancer/opportunities",
            },
        )
        sent += made is not None
    return {"value": "notified", "recipients": sent}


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
