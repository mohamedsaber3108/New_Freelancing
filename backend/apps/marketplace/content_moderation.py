"""
Staff moderation of reviews, chat messages and profiles (Spec 12 task 2, Req 2.1).

It sits beside `moderation.py` (services) and uses the same pieces: the `moderation.manage`
permission, the `@sensitive` guard, the rule screen `apps.ai.dalel.moderation.screen_text`, and an
append-only decision row. Content is never deleted. A decision moves a status or a flag, and the
row keeps who decided and why. The screen is advice: a person decides.

  review : held -> submitted (approve) | held -> rejected (reject, reason)
           submitted -> hidden (hide, reason) | hidden -> submitted (restore)
  message: flagged -> dismissed flag (dismiss) | flagged -> removed (remove, reason)
           removed -> back, unflagged (restore)
  profile: flagged by the rules -> no change (dismiss) | live -> private (hide, reason)
           hidden by staff -> its old visibility (restore)

Queues: `GET /staff/moderation/content?kind=review|message|profile&status=...`.
Decision: `POST /staff/moderation/content/<kind>/<uuid>/decision {action, reason}`.

shortcut: the profile queue screens the 300 most recently changed profiles with the text rules on
every request (no stored flag). Move the result to a stored column when profiles grow past that.
"""

from __future__ import annotations

from django.utils import timezone
from drf_spectacular.utils import extend_schema, inline_serializer
from rest_framework import serializers as drf
from rest_framework import status as http
from rest_framework.exceptions import NotFound
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.ai.dalel import moderation as rules
from apps.core.staff_actions import sensitive
from apps.platform.models import Message
from apps.talent.models import ProfileVisibility, Provider
from apps.trust.models import Review

from .models import ContentModerationDecision
from .moderation import CanModerate

MAX_REASON = 2000
KINDS = ("review", "message", "profile")
PROFILE_SCAN = 300
EXCERPT = 500

# kind -> action -> (needs_status, to_status, reason required). Status words are the queue names.
RULES = {
    "review": {
        "approve": ("held", "submitted", False),
        "reject": ("held", "rejected", True),
        "hide": ("submitted", "hidden", True),
        "restore": ("hidden", "submitted", False),
    },
    "message": {
        "dismiss": ("flagged", "visible", False),
        "remove": ("flagged", "removed", True),
        "restore": ("removed", "visible", False),
    },
    "profile": {
        "dismiss": ("flagged", "flagged", False),
        "hide": (("live", "flagged"), "hidden", True),
        "restore": ("hidden", "live", False),
    },
}
QUEUE_STATUSES = {
    "review": ("held", "submitted", "hidden", "rejected"),
    "message": ("flagged", "removed"),
    "profile": ("flagged", "hidden"),
}
DEFAULT_STATUS = {"review": "held", "message": "flagged", "profile": "flagged"}


def _last(kind: str, subject_uuid) -> ContentModerationDecision | None:
    return ContentModerationDecision.objects.filter(kind=kind, subject_uuid=subject_uuid).first()


def _decision_json(d: ContentModerationDecision | None) -> dict | None:
    if d is None:
        return None
    return {
        "action": d.action,
        "reason": d.reason,
        "at": d.created_at.isoformat(),
        "toStatus": d.to_status,
    }


def _screen(text: str) -> dict:
    return {**rules.screen_text(text or ""), "source": "rules"}


# ── review ───────────────────────────────────────────────────────────────────────────
def _review_status(r: Review) -> str:
    return r.status  # held | submitted | rejected | hidden


def _review_card(r: Review, last=...) -> dict:
    if last is ...:
        last = _last("review", r.uuid)
    return {
        "kind": "review",
        "id": str(r.uuid),
        "status": _review_status(r),
        "title": r.project_label or r.author_name,
        "author": r.author_name,
        "excerpt": (r.body or "")[:EXCERPT],
        "rating": r.rating,
        "side": r.side,
        "createdAt": r.created_at.isoformat(),
        "screen": r.moderation or _screen(r.body),
        "lastDecision": _decision_json(last),
    }


def _review_queue(status: str) -> list[dict]:
    qs = list(Review.objects.filter(status=status).order_by("created_at")[:200])
    latest = {}  # ordered newest first, so the first row per subject is the latest decision
    for d in ContentModerationDecision.objects.filter(
        kind="review", subject_uuid__in=[r.uuid for r in qs]
    ):
        latest.setdefault(d.subject_uuid, d)
    return [_review_card(r, latest.get(r.uuid)) for r in qs]


# ── message ──────────────────────────────────────────────────────────────────────────
def _message_status(m: Message) -> str:
    if m.deleted_at is not None:
        return "removed"
    return "flagged" if m.flagged else "visible"


def _message_card(m: Message) -> dict:
    return {
        "kind": "message",
        "id": str(m.uuid),
        "status": _message_status(m),
        "title": m.conversation.title,
        "author": m.author or (m.sender.email if m.sender_id else ""),
        "excerpt": (m.body or "")[:EXCERPT],
        "createdAt": m.created_at.isoformat(),
        "screen": _screen(m.body),
        "lastDecision": _decision_json(_last("message", m.uuid)),
    }


def _message_queue(status: str) -> list[dict]:
    qs = Message.objects.select_related("conversation", "sender")
    if status == "flagged":
        qs = qs.filter(flagged=True, deleted_at__isnull=True)
    else:
        # Removed by staff: a decision row says so. Messages the sender deleted are not queued.
        ids = ContentModerationDecision.objects.filter(kind="message", to_status="removed")
        qs = qs.filter(uuid__in=ids.values("subject_uuid"), deleted_at__isnull=False)
    return [_message_card(m) for m in qs.order_by("created_at")[:200]]


# ── profile ──────────────────────────────────────────────────────────────────────────
def _profile_text(p: Provider) -> str:
    return " ".join([p.name, p.headline, p.headline_ar, p.title, p.about])


def _profile_status(p: Provider, last: ContentModerationDecision | None) -> str:
    if last and last.action == "hide" and p.visibility == ProfileVisibility.PRIVATE:
        return "hidden"
    if p.visibility in (ProfileVisibility.PUBLIC, ProfileVisibility.MARKETPLACE):
        screen = _screen(_profile_text(p))
        dismissed = last and last.action == "dismiss" and last.created_at >= p.updated_at
        if screen["decision"] != "allow" and not dismissed:
            return "flagged"
        return "live"
    return "other"


def _profile_card(p: Provider, last, status: str) -> dict:
    return {
        "kind": "profile",
        "id": str(p.uuid),
        "status": status,
        "title": p.name,
        "author": p.slug,
        "excerpt": (p.headline or p.about or "")[:EXCERPT],
        "createdAt": p.updated_at.isoformat(),
        "screen": _screen(_profile_text(p)),
        "lastDecision": _decision_json(last),
    }


def _profile_queue(status: str) -> list[dict]:
    out = []
    if status == "hidden":
        hidden = ContentModerationDecision.objects.filter(
            kind="profile", action="hide"
        ).values_list("subject_uuid", flat=True)
        for p in Provider.objects.filter(
            uuid__in=list(hidden), visibility=ProfileVisibility.PRIVATE
        ):
            last = _last("profile", p.uuid)
            if _profile_status(p, last) == "hidden":
                out.append(_profile_card(p, last, "hidden"))
        return out
    for p in Provider.objects.filter(
        is_active=True,
        visibility__in=(ProfileVisibility.PUBLIC, ProfileVisibility.MARKETPLACE),
    ).order_by("-updated_at")[:PROFILE_SCAN]:
        last = _last("profile", p.uuid)
        if _profile_status(p, last) == "flagged":
            out.append(_profile_card(p, last, "flagged"))
    return out


QUEUES = {"review": _review_queue, "message": _message_queue, "profile": _profile_queue}


@extend_schema(tags=["moderation"])
class ContentQueueView(APIView):
    permission_classes = [IsAuthenticated, CanModerate]

    def get(self, request):
        kind = request.query_params.get("kind", "review")
        if kind not in KINDS:
            return Response({"kind": ["Use review, message or profile."]}, status=400)
        wanted = request.query_params.get("status", DEFAULT_STATUS[kind])
        if wanted not in QUEUE_STATUSES[kind]:
            return Response(
                {"status": [f"Use one of {', '.join(QUEUE_STATUSES[kind])}."]}, status=400
            )
        rows = QUEUES[kind](wanted)
        return Response({"count": len(rows), "next": None, "previous": None, "results": rows})


def _apply(kind: str, uuid, action: str) -> tuple[str, str, dict, str]:
    """Change the subject. Returns (from_status, to_status, card, memo). `memo` is what the
    decision row remembers in `from_status`: the visibility a hidden profile had, else the old
    status. Raises NotFound or _Conflict."""
    needs, to, _ = RULES[kind][action]
    needs = (needs,) if isinstance(needs, str) else needs
    if kind == "review":
        r = Review.objects.select_for_update().filter(uuid=uuid).first()
        if r is None:
            raise NotFound("Review not found.")
        before = _review_status(r)
        if before not in needs:
            raise _Conflict(f"Cannot {action} a review that is {before}.")
        r.status = to
        r.save(update_fields=["status", "updated_at"])
        return before, to, _review_card(r), before
    if kind == "message":
        m = (
            Message.objects.select_for_update(of=("self",))
            .select_related("conversation", "sender")
            .filter(uuid=uuid)
            .first()
        )
        if m is None:
            raise NotFound("Message not found.")
        before = _message_status(m)
        if before not in needs:
            raise _Conflict(f"Cannot {action} a message that is {before}.")
        if action == "remove":
            m.deleted_at = timezone.now()
            m.save(update_fields=["deleted_at", "updated_at"])
        else:  # dismiss or restore: visible again, the flag is cleared
            m.flagged, m.deleted_at = False, None
            m.save(update_fields=["flagged", "deleted_at", "updated_at"])
        return before, to, _message_card(m), before
    p = Provider.objects.select_for_update().filter(uuid=uuid).first()
    if p is None:
        raise NotFound("Profile not found.")
    last = _last("profile", p.uuid)
    before = _profile_status(p, last)
    if before not in needs:
        raise _Conflict(f"Cannot {action} a profile that is {before}.")
    memo = before
    if action == "hide":
        memo = p.visibility
        p.visibility = ProfileVisibility.PRIVATE
        p.save(update_fields=["visibility", "updated_at"])
    elif action == "restore":
        prior = (last.from_status if last else "") or ProfileVisibility.MARKETPLACE
        p.visibility = prior if prior in ProfileVisibility.values else ProfileVisibility.MARKETPLACE
        p.save(update_fields=["visibility", "updated_at"])
    return before, to, _profile_card(p, last, to), memo


class _Conflict(Exception):
    pass


@extend_schema(
    tags=["moderation"],
    request=inline_serializer(
        name="ContentModerationDecisionIn",
        fields={
            "action": drf.CharField(),
            "reason": drf.CharField(required=False, max_length=MAX_REASON, allow_blank=True),
        },
    ),
)
class ContentDecisionView(APIView):
    permission_classes = [IsAuthenticated, CanModerate]

    @sensitive(
        "moderation.manage",
        action=lambda view, request: f"content.moderation.{request.data.get('action')}",
        resource_type="content",
        reason_required=False,
        step_up=False,
    )
    def post(self, request, kind, uuid):
        if kind not in KINDS:
            raise NotFound("Unknown content kind.")
        action = request.data.get("action")
        reason = str(request.data.get("reason") or "").strip()
        if action not in RULES[kind]:
            return Response({"action": [f"Use one of {', '.join(RULES[kind])}."]}, status=400)
        if len(reason) > MAX_REASON:
            return Response({"reason": ["Too long."]}, status=400)
        if RULES[kind][action][2] and not reason:
            return Response({"reason": ["A reason is required."]}, status=400)
        try:
            before, to, card, remembered = _apply(kind, uuid, action)
        except _Conflict as exc:
            return Response({"detail": str(exc)}, status=http.HTTP_409_CONFLICT)
        ContentModerationDecision.objects.create(
            kind=kind,
            subject_uuid=uuid,
            reviewer=request.user,
            action=action,
            from_status=remembered,
            to_status=to,
            reason=reason,
        )
        request.staff_action.change(
            resource_type=kind,
            resource_id=uuid,
            before={"status": before},
            after={"status": to},
        )
        card["lastDecision"] = {"action": action, "reason": reason, "toStatus": to}
        return Response(card)
