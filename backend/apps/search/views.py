"""Recruiter shortlist endpoints (Spec 04 req 6). All authenticated; every read is scoped to the
caller (own requests, own providers' invites), and another user's id returns 404."""

from __future__ import annotations

from datetime import date

from drf_spectacular.utils import OpenApiResponse, extend_schema, inline_serializer
from rest_framework import serializers as drf
from rest_framework import status
from rest_framework.exceptions import NotFound, ValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.settings import api_settings
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView

from apps.discovery.models import InviteStatus, MatchRequest, MatchStatus

from . import recruiter

THROTTLES = [*api_settings.DEFAULT_THROTTLE_CLASSES, ScopedRateThrottle]
_BRIEF_TEXT = ("goal", "scope", "industry", "timeline")


def clean_brief(raw) -> dict:
    """Keep only the brief fields the shortlist uses, with size limits (untrusted input)."""
    if not isinstance(raw, dict):
        raise ValidationError({"brief": "Expected an object."})
    out: dict = {}
    skills = raw.get("skills") or []
    if (
        not isinstance(skills, list)
        or len(skills) > 20
        or not all(isinstance(s, str) and 0 < len(s) <= 100 for s in skills)
    ):
        raise ValidationError({"skills": "Must be a list of at most 20 short strings."})
    out["skills"] = skills
    for key in _BRIEF_TEXT:
        val = raw.get(key, "")
        if not isinstance(val, str) or len(val) > 2000:
            raise ValidationError({key: "Must be text of at most 2000 characters."})
        out[key] = val
    budget = raw.get("budgetMax") or 0
    if isinstance(budget, bool) or not isinstance(budget, (int, float)) or not 0 <= budget < 1e9:
        raise ValidationError({"budgetMax": "Must be a number of 0 or more."})
    out["budgetMax"] = budget
    return out


def request_json(mr: MatchRequest) -> dict:
    invites = mr.invites.all()
    invited = len(invites)
    confirmed = sum(1 for i in invites if i.status == InviteStatus.INTERESTED)
    return {
        "id": str(mr.uuid),
        "status": mr.status,
        "slaDeadline": mr.sla_deadline.isoformat() if mr.sla_deadline else None,
        "publishedAt": mr.published_at.isoformat() if mr.published_at else None,
        "invited": invited,
        "confirmed": confirmed,
        "shortlist": mr.shortlist if mr.status == MatchStatus.PUBLISHED else [],
        "note": mr.outcome_note,
        "widenSuggestions": mr.widen_suggestions,
    }


@extend_schema(
    tags=["discovery"],
    request=inline_serializer(
        name="ShortlistRequest",
        fields={"brief": drf.DictField(), "slaHours": drf.IntegerField(required=False)},
    ),
    responses={202: OpenApiResponse(description="MatchRequest")},
)
class MatchRequestCreateView(APIView):
    permission_classes = [IsAuthenticated]
    throttle_classes = THROTTLES
    throttle_scope = "search"

    @extend_schema(responses={200: OpenApiResponse(description="MatchRequest[]")})
    def get(self, request):
        """The caller's own recruiter requests, newest first (at most 10)."""
        rows = (
            MatchRequest.objects.filter(user=request.user)
            .exclude(status=MatchStatus.DONE)
            .prefetch_related("invites")
            .order_by("-created_at")[:10]
        )
        results = [request_json(mr) for mr in rows]
        return Response({"count": len(results), "next": None, "previous": None, "results": results})

    def post(self, request):
        data = request.data if isinstance(request.data, dict) else {}
        brief = clean_brief(data.get("brief"))
        hours = data.get("slaHours")
        if hours not in (None, "") and (isinstance(hours, bool) or not isinstance(hours, int)):
            raise ValidationError({"slaHours": "Must be a whole number of hours."})
        mr = recruiter.create_request(request.user, brief, hours)
        recruiter.enqueue_shortlist(mr)
        mr = MatchRequest.objects.prefetch_related("invites").get(pk=mr.pk)
        return Response(request_json(mr), status=status.HTTP_202_ACCEPTED)


@extend_schema(tags=["discovery"], responses={200: OpenApiResponse(description="MatchRequest")})
class MatchRequestDetailView(APIView):
    permission_classes = [IsAuthenticated]
    throttle_classes = THROTTLES
    throttle_scope = "search"

    def get(self, request, request_id):
        mr = (
            MatchRequest.objects.filter(uuid=request_id, user=request.user)
            .prefetch_related("invites")
            .first()
        )
        if mr is None:
            raise NotFound("Match request not found.")
        return Response(request_json(mr))


@extend_schema(tags=["discovery"], responses={200: OpenApiResponse(description="MatchInvite[]")})
class MatchInviteListView(APIView):
    permission_classes = [IsAuthenticated]
    throttle_classes = THROTTLES
    throttle_scope = "search"

    def get(self, request):
        rows = []
        for inv in recruiter.invites_for(request.user)[:50]:
            mr = inv.match_request
            brief = mr.brief or {}
            rows.append(
                {
                    "requestId": str(mr.uuid),
                    "providerId": str(inv.provider.uuid),
                    "providerName": inv.provider.name,
                    "status": inv.status,
                    "requestStatus": mr.status,
                    "slaDeadline": mr.sla_deadline.isoformat() if mr.sla_deadline else None,
                    "skills": brief.get("skills", []),
                    "industry": brief.get("industry", ""),
                    "timeline": brief.get("timeline", ""),
                    "invitedAt": inv.created_at.isoformat(),
                }
            )
        return Response({"count": len(rows), "next": None, "previous": None, "results": rows})


@extend_schema(
    tags=["discovery"],
    request=inline_serializer(
        name="MatchRespondRequest",
        fields={
            "interested": drf.BooleanField(),
            "note": drf.CharField(required=False),
            "earliest_start": drf.DateField(required=False),
        },
    ),
    responses={200: OpenApiResponse(description="MatchInvite")},
)
class MatchRespondView(APIView):
    permission_classes = [IsAuthenticated]
    throttle_classes = THROTTLES
    throttle_scope = "search"

    def post(self, request, request_id):
        data = request.data if isinstance(request.data, dict) else {}
        interested = data.get("interested")
        if not isinstance(interested, bool):
            raise ValidationError({"interested": "Must be true or false."})
        note = data.get("note") or ""
        if not isinstance(note, str) or len(note) > 500:
            raise ValidationError({"note": "Must be text of at most 500 characters."})
        start = data.get("earliest_start")
        if start in (None, ""):
            start = None
        else:
            try:
                start = date.fromisoformat(str(start))
            except ValueError:
                raise ValidationError({"earliest_start": "Use YYYY-MM-DD."}) from None
        try:
            invite = recruiter.respond(request.user, request_id, interested, note, start)
        except recruiter.RequestClosed:
            return Response(
                {"detail": "This request is no longer collecting answers."},
                status=status.HTTP_409_CONFLICT,
            )
        if invite is None:
            raise NotFound("Invite not found.")
        return Response({"requestId": str(request_id), "status": invite.status})
