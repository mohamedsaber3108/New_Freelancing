"""
Discovery / matching / engagement-journey APIs matching the frontend
discoveryService + engagementService. Search is visibility-filtered; discovery/match
requests are persisted (auditable, feed the learning loop).
"""

from __future__ import annotations

import uuid as uuidlib
from datetime import datetime
from datetime import timezone as dt_timezone

from drf_spectacular.utils import OpenApiResponse, extend_schema, inline_serializer
from rest_framework import serializers as drf
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.settings import api_settings
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView

from apps.ai.dalel import runtime as ai_runtime
from apps.ai.dalel.brief import CLARIFY as ai_clarify
from apps.core import audit
from apps.core.events import emit

from . import anon, extraction, router
from . import search as search_engine
from .blueprint import build_blueprint, matches_for
from .models import DiscoverySession, DiscoveryTurn, MatchFeedback, MatchRequest, Problem

# Search scans rows in Python per request: rate-limit it by scope name ("search").
# Keeps the global anon/user classes (empty in test settings) and adds the scoped one.
SEARCH_THROTTLES = [*api_settings.DEFAULT_THROTTLE_CLASSES, ScopedRateThrottle]


def _subject(request) -> str:
    """Stable id for picking a ranking version in an A/B test. Never stored."""
    if request.user and request.user.is_authenticated:
        return f"user:{request.user.pk}"
    return f"ip:{request.META.get('REMOTE_ADDR', '')}"


def _search_response(request, filters):
    trace: dict = {}
    result = search_engine.search(filters, subject=_subject(request), trace=trace)
    response = Response(result)
    if trace:  # headers, not body: the response shape is unchanged
        response["X-Search-Query-Id"] = trace["query_id"]
        response["X-Ranking-Version"] = trace["ranking_version"]
    return response


def _now_iso():
    return datetime.now(dt_timezone.utc).isoformat()


# ── discoveryService ─────────────────────────────────────────────────────────
@extend_schema(
    tags=["discovery"],
    request=inline_serializer(
        name="DiscoveryFilters",
        fields={"mode": drf.CharField(), "query": drf.CharField(required=False)},
    ),
    responses={200: OpenApiResponse(description="DiscoveryResponse")},
)
class DiscoverySearchView(APIView):
    permission_classes = [AllowAny]
    throttle_classes = SEARCH_THROTTLES
    throttle_scope = "search"

    def post(self, request):
        return _search_response(request, search_engine.parse_filters(request.data))


@extend_schema(tags=["discovery"], responses={200: OpenApiResponse(description="DiscoveryItem")})
class DiscoveryItemView(APIView):
    permission_classes = [AllowAny]
    throttle_classes = SEARCH_THROTTLES
    throttle_scope = "search"

    def get(self, request, item_id):
        from rest_framework.exceptions import NotFound

        # Resolve across corpora by uuid (talent first, then services/solutions/teams/experts).
        for mode in ("talent", "services", "solutions", "teams", "experts"):
            res = search_engine.search(search_engine.parse_filters({"mode": mode}), paginate=False)
            for it in res["items"]:
                if it["id"] == str(item_id):
                    return Response(it)
        raise NotFound("Discovery item not found.")


# ── engagementService (problem → journey) ────────────────────────────────────
@extend_schema(
    tags=["engagement"],
    request=inline_serializer(
        name="AnalyzeRequest",
        fields={"text": drf.CharField(), "attachments": drf.IntegerField(required=False)},
    ),
    responses={200: OpenApiResponse(description="{brief, turn}")},
)
class AnalyzeView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        text = (request.data or {}).get("text", "")
        brief = extraction.build_brief(text)
        intent = brief.pop("_intent", None)

        # Persist the problem + session when authenticated (feeds learning loop / audit).
        if request.user and request.user.is_authenticated:
            problem = Problem.objects.create(
                user=request.user,
                raw_input=text,
                goal=brief["goal"],
                scope=brief["scope"],
                intent=intent or "unknown",
                industry=brief["industry"],
                skills=brief["skills"],
                budget_min=brief["budgetMin"] or None,
                budget_max=brief["budgetMax"] or None,
                timeline=brief["timeline"],
                priority=brief["priority"],
                confidence=brief["confidence"],
                clarifications=brief["clarifications"],
            )
            session = DiscoverySession.objects.create(user=request.user, problem=problem)
            DiscoveryTurn.objects.create(session=session, role="user", content=text, position=0)
            emit("discovery.requested", "problem", str(problem.uuid), {"intent": intent})
            audit.record(
                "discovery.analyzed", resource_type="problem", resource_id=str(problem.uuid)
            )

        # Anonymous visitors get a real session too (Spec 11): stored without a user, expiring,
        # claimed after they register. The browser keeps `session.claimKey`.
        session_info = None
        if not (request.user and request.user.is_authenticated) and str(text).strip():
            problem = Problem.objects.create(
                user=None,
                raw_input=str(text)[:4000],
                goal=brief["goal"],
                scope=brief["scope"],
                intent=intent or "unknown",
                industry=brief["industry"],
                skills=brief["skills"],
                budget_min=brief["budgetMin"] or None,
                budget_max=brief["budgetMax"] or None,
                timeline=brief["timeline"],
                priority=brief["priority"],
                confidence=brief["confidence"],
                clarifications=brief["clarifications"],
            )
            anon_session, claim_key = anon.start_anonymous(problem)
            DiscoveryTurn.objects.create(
                session=anon_session, role="user", content=str(text)[:4000], position=0
            )
            session_info = {
                "id": str(anon_session.uuid),
                "claimKey": claim_key,
                "expiresAt": anon_session.expires_at.isoformat(),
            }

        turn = {
            "id": uuidlib.uuid4().hex,
            "role": "assistant",
            "content": _assistant_summary(brief),
            "at": _now_iso(),
            "suggestions": brief["clarifications"][:3],
        }
        # _intent is kept internal; the frontend brief shape has no intent field.
        # The brief above is the deterministic reading. `ai` says whether a model refinement
        # was queued (Spec 05): poll GET /ai/runs/{runId}. No model runs in this request.
        ai = ai_runtime.submit("brief.extract", {"text": text}, actor=request.user, baseline=brief)
        body = {"brief": brief, "turn": turn, "ai": ai}
        if session_info:
            body["session"] = session_info
        return Response(body)


@extend_schema(
    tags=["engagement"],
    request=inline_serializer(name="ClaimSessionRequest", fields={"claimKey": drf.CharField()}),
    responses={200: OpenApiResponse(description="{claimed, brief}")},
)
class ClaimSessionView(APIView):
    """After register or login: attach the anonymous intake session to this account."""

    permission_classes = [IsAuthenticated]

    def post(self, request):
        key = str((request.data or {}).get("claimKey", ""))
        try:
            session = anon.claim_discovery_session(request.user, key)
        except anon.ClaimError:
            # One answer for bad, expired and taken keys: nothing is revealed about the session.
            from rest_framework.exceptions import NotFound

            raise NotFound("This intake session is no longer available.")
        p = session.problem
        audit.record(
            "discovery.session.claimed", resource_type="problem", resource_id=str(p.uuid)
        )
        return Response(
            {
                "claimed": True,
                "sessionId": str(session.uuid),
                "brief": {
                    "goal": p.goal,
                    "scope": p.scope,
                    "industry": p.industry,
                    "skills": p.skills,
                    "timeline": p.timeline,
                    "budgetMin": float(p.budget_min or 0),
                    "budgetMax": float(p.budget_max or 0),
                    "priority": p.priority,
                    "confidence": p.confidence,
                    "clarifications": p.clarifications,
                },
            }
        )


@extend_schema(
    tags=["engagement"],
    request=inline_serializer(
        name="ReplyRequest",
        fields={"text": drf.CharField(), "turnIndex": drf.IntegerField(required=False)},
    ),
    responses={200: OpenApiResponse(description="DiscoveryTurn")},
)
class ReplyView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        turn = {
            "id": uuidlib.uuid4().hex,
            "role": "assistant",
            "content": "Thanks — I've refined your brief. Ready to see recommended paths?",
            "at": _now_iso(),
            "suggestions": ["Show me options", "Find matches", "Adjust budget"],
        }
        # With the current brief and the answer, also return the re-read brief (deterministic)
        # and queue the model refinement (brief.clarify). Without a brief the reply is unchanged.
        data = request.data or {}
        brief = data.get("brief")
        if isinstance(brief, dict) and isinstance(data.get("text"), str):
            payload = {
                "brief": brief,
                "answers": [
                    {"question": str(data.get("question", ""))[:300], "answer": data["text"][:4000]}
                ],
            }
            updated = ai_clarify.baseline(payload, request.user)
            turn["brief"] = updated
            turn["ai"] = ai_runtime.submit(
                "brief.clarify", payload, actor=request.user, baseline=updated
            )
        return Response(turn)


@extend_schema(
    tags=["engagement"],
    request=inline_serializer(name="RouteRequest", fields={"brief": drf.DictField()}),
    responses={200: OpenApiResponse(description="RoutingOption[]")},
)
class RouteView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        brief = (request.data or {}).get("brief", {})
        # Re-derive intent if the frontend didn't carry it.
        if "_intent" not in brief:
            brief["_intent"] = extraction.classify_intent(
                brief.get("goal", "") or brief.get("scope", "")
            )
        options = router.route(brief)
        return Response({"count": len(options), "next": None, "previous": None, "results": options})


@extend_schema(
    tags=["engagement"],
    request=inline_serializer(
        name="BlueprintRequest", fields={"brief": drf.DictField(), "path": drf.CharField()}
    ),
    responses={200: OpenApiResponse(description="SolutionBlueprint")},
)
class BlueprintView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        data = request.data or {}
        return Response(build_blueprint(data.get("brief", {}), data.get("path", "team")))


@extend_schema(
    tags=["engagement"],
    request=inline_serializer(
        name="MatchesRequest", fields={"brief": drf.DictField(), "path": drf.CharField()}
    ),
    responses={200: OpenApiResponse(description="MatchCandidate[]")},
)
class MatchesView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        data = request.data or {}
        brief = data.get("brief", {})
        path = data.get("path", "talent")
        from apps.search import ranking

        subject = str(request.user.pk) if request.user.is_authenticated else None
        config = ranking.resolve(subject)
        candidates = matches_for(brief, path, config)

        # Persist the match request + candidates when authenticated.
        if request.user and request.user.is_authenticated:
            mr = MatchRequest.objects.create(
                user=request.user,
                mode=path,
                filters={"brief": brief},
                ranking_version=config.version,
            )
            from .models import CandidateMatch

            for i, c in enumerate(candidates):
                CandidateMatch.objects.create(
                    match_request=mr,
                    kind=c["kind"],
                    target_uuid=c["id"],
                    score=c["score"],
                    reasons=[{"type": "match", "label": w} for w in c["why"]],
                    rank=i,
                    risk_level=c["risk"]["level"],
                    risk_note=c["risk"]["note"],
                    ranking_version=config.version,
                )
            emit("match.generated", "match_request", str(mr.uuid), {"count": len(candidates)})
        return Response(
            {"count": len(candidates), "next": None, "previous": None, "results": candidates}
        )


# ── unified search + recommendations + feedback ──────────────────────────────
@extend_schema(
    tags=["discovery"], responses={200: OpenApiResponse(description="DiscoveryResponse")}
)
class UnifiedSearchView(APIView):
    permission_classes = [AllowAny]
    throttle_classes = SEARCH_THROTTLES
    throttle_scope = "search"

    def get(self, request):
        params = request.query_params
        raw = {
            "mode": params.get("type", "talent"),
            "query": params.get("q", ""),
            "sort": params.get("sort", "match"),
        }
        for key in ("page", "pageSize", "minRating", "maxPrice"):
            if key in params:
                raw[key] = params[key]
        return _search_response(request, search_engine.parse_filters(raw))


@extend_schema(
    tags=["discovery"],
    request=inline_serializer(
        name="MatchFeedbackRequest",
        fields={
            "candidateId": drf.CharField(),
            "kind": drf.CharField(),
            "reason": drf.CharField(required=False),
        },
    ),
    responses={200: OpenApiResponse(description="Recorded")},
)
class MatchFeedbackView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        data = request.data or {}
        MatchFeedback.objects.create(
            candidate_uuid=data.get("candidateId", ""),
            kind=data.get("kind", "click"),
            reason=data.get("reason", ""),
        )
        from apps.search import service

        service.record_feedback(
            data.get("queryId"),
            data.get("candidateId", ""),
            data.get("kind", "click"),
            request.user,
        )
        return Response({"recorded": True})


def _assistant_summary(brief) -> str:
    bits = []
    if brief["skills"]:
        bits.append(f"skills in {', '.join(brief['skills'][:3])}")
    if brief["industry"]:
        bits.append(f"the {brief['industry']} space")
    if brief["timeline"]:
        bits.append(f"a {brief['timeline']} timeline")
    tail = (" I've noted " + "; ".join(bits) + ".") if bits else ""
    q = (" To refine: " + brief["clarifications"][0]) if brief["clarifications"] else ""
    return f"I understand your goal.{tail}{q}"
