"""HTTP side of real time: what a reconnecting client missed (Spec 07 requirement 1.3)."""

from __future__ import annotations

import uuid as uuid_lib

from django.utils.dateparse import parse_datetime
from drf_spectacular.utils import OpenApiParameter, OpenApiResponse, extend_schema
from rest_framework.exceptions import NotFound, ValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.platform import messaging
from apps.platform.models import Conversation


@extend_schema(
    tags=["realtime"],
    parameters=[
        OpenApiParameter("conversation", str, required=True),
        OpenApiParameter("after_seq", int, required=False),
        OpenApiParameter("since", str, required=False),
    ],
    responses={200: OpenApiResponse(description="Missed messages")},
)
class MissedEventsView(APIView):
    """Messages with `seq` after the last one the client saw, plus older messages that were
    edited or deleted since `since` (an ISO time from a previous answer's `serverTime`)."""

    permission_classes = [IsAuthenticated]

    def get(self, request):
        q = request.query_params
        try:
            conv_id = uuid_lib.UUID(q.get("conversation", ""))
            after = int(q.get("after_seq", 0))
        except ValueError:
            raise ValidationError({"detail": "conversation must be a uuid and after_seq a number."})
        since = parse_datetime(q["since"]) if q.get("since") else None
        if q.get("since") and since is None:
            raise ValidationError({"since": "Send an ISO date and time."})
        c = Conversation.objects.filter(uuid=conv_id, members=request.user).first()
        if c is None:
            raise NotFound("Conversation not found.")
        return Response(messaging.missed(c, request.user, max(after, 0), since))
