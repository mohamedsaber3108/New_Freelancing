"""
AI surface APIs matching the frontend aiService: /ai/messages, /ai/suggestions, /ai/reply.
All authenticated + per-user scoped. Uses the deterministic provider by default (no key needed).
"""

from __future__ import annotations

from drf_spectacular.utils import OpenApiResponse, extend_schema, inline_serializer
from rest_framework import serializers as drf
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView

from . import engines


def _list(results):
    return {"count": len(results), "next": None, "previous": None, "results": results}


@extend_schema(tags=["ai"], responses={200: OpenApiResponse(description="AIMessage list")})
class AIMessagesView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        return Response(_list(engines.messages(request.user)))


@extend_schema(tags=["ai"], responses={200: OpenApiResponse(description="AISuggestion list")})
class AISuggestionsView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        return Response(_list(engines.suggestions(request.user)))


@extend_schema(
    tags=["ai"],
    request=inline_serializer(name="AIReplyRequest", fields={"prompt": drf.CharField()}),
    responses={200: OpenApiResponse(description="AIMessage")},
)
class AIReplyView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        prompt = (request.data or {}).get("prompt", "")
        return Response(engines.reply(request.user, prompt))


@extend_schema(
    tags=["ai"],
    request=inline_serializer(
        name="ProposalDraftRequest",
        fields={
            "project": drf.CharField(),
            "clientName": drf.CharField(required=False, allow_blank=True),
        },
    ),
    responses={200: OpenApiResponse(description="Requirements analysis, fit and proposal draft")},
)
class AIProposalDraftView(APIView):
    """Freelancer proposal assistant. Drafts only; the freelancer sends it themselves."""

    permission_classes = [IsAuthenticated]
    # The letter step may call an external LLM, so cap it well below the global user rate.
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "ai_proposal"

    def post(self, request):
        from .proposal import build_proposal

        data = request.data
        client_name = data.get("clientName", "") if isinstance(data, dict) else None
        project = data.get("project") if isinstance(data, dict) else None
        if not isinstance(project, str) or not isinstance(client_name or "", str):
            return Response(
                {"detail": "project and clientName must be text."},
                status=400,
            )
        project = project.strip()
        if len(project) < 10:
            return Response(
                {"detail": "Paste the client's project description (at least 10 characters)."},
                status=400,
            )
        return Response(
            build_proposal(request.user, project[:8000], (client_name or "")[:120])
        )
