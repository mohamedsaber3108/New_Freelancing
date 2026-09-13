"""
AI surface APIs matching the frontend aiService: /ai/messages, /ai/suggestions, /ai/reply.
All authenticated + per-user scoped. Uses the deterministic provider by default (no key needed).
"""

from __future__ import annotations

from drf_spectacular.utils import OpenApiResponse, extend_schema, inline_serializer
from rest_framework import serializers as drf
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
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
