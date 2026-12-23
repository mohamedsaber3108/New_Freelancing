"""Calls API (Spec 07 task 11). Thin views over `calls`. Members only, flag off by default."""

from __future__ import annotations

import json

from django.conf import settings
from drf_spectacular.utils import OpenApiResponse, extend_schema, inline_serializer
from rest_framework import serializers as drf
from rest_framework.exceptions import APIException, ValidationError
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView

from . import calls

_Body = inline_serializer(name="CallsJsonBody", fields={"payload": drf.DictField(required=False)})


class _CallApiError(APIException):
    def __init__(self, exc: calls.CallError):
        super().__init__(detail=exc.message)
        self.status_code = exc.status


def _guard(fn):
    def wrapper(*args, **kwargs):
        try:
            return fn(*args, **kwargs)
        except calls.CallError as exc:
            raise _CallApiError(exc) from exc

    return wrapper


class _CallView(APIView):
    permission_classes = [IsAuthenticated]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "calls"


@extend_schema(tags=["calls"], request=_Body, responses={201: OpenApiResponse(description="Room")})
class CallRoomsView(_CallView):
    @_guard
    def post(self, request):
        d = request.data if isinstance(request.data, dict) else {}
        room = calls.open_room(
            request.user,
            conversation_id=str(d.get("conversationId", "")),
            project_id=str(d.get("projectId", "")),
            consultation_ref=str(d.get("consultationRef", "")),
            interview_id=str(d.get("interviewId", "")),
        )
        return Response(calls.state(room), status=201)


@extend_schema(tags=["calls"], responses={200: OpenApiResponse(description="Room state")})
class CallRoomView(_CallView):
    @_guard
    def get(self, request, room_id):
        return Response(calls.state(calls.get_room_for(request.user, room_id)))


@extend_schema(tags=["calls"], request=None, responses={200: OpenApiResponse(description="Token")})
class CallTokenView(_CallView):
    @_guard
    def post(self, request, room_id):
        room = calls.get_room_for(request.user, room_id)
        return Response(calls.join_token(request.user, room))


@extend_schema(tags=["calls"], request=_Body, responses={200: OpenApiResponse(description="State")})
class CallConsentView(_CallView):
    @_guard
    def post(self, request, room_id):
        d = request.data if isinstance(request.data, dict) else {}
        if not isinstance(d.get("recording"), bool):
            raise ValidationError({"recording": "Send true or false."})
        room = calls.get_room_for(request.user, room_id)
        return Response(calls.set_consent(request.user, room, d["recording"]))


@extend_schema(tags=["calls"], request=None, responses={200: OpenApiResponse(description="State")})
class CallRecordingStartView(_CallView):
    @_guard
    def post(self, request, room_id):
        room = calls.get_room_for(request.user, room_id)
        return Response(calls.start_recording(request.user, room))


@extend_schema(tags=["calls"], request=None, responses={200: OpenApiResponse(description="State")})
class CallEndView(_CallView):
    @_guard
    def post(self, request, room_id):
        room = calls.get_room_for(request.user, room_id)
        calls.end_room(room, by=request.user)
        return Response(calls.state(room))


@extend_schema(
    tags=["calls"], request=None, responses={200: OpenApiResponse(description="Acknowledged")}
)
class LiveKitWebhookView(APIView):
    """LiveKit posts room and egress events here. The signed Authorization header is the
    credential (listed in PUBLIC_VIEWS)."""

    permission_classes = [AllowAny]
    authentication_classes: list = []
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "calls_webhook"

    def post(self, request):
        if not settings.CALLS_ENABLED:
            return Response(status=404)
        raw = request.body
        if not calls.verify_webhook(request.headers.get("Authorization", ""), raw):
            return Response({"detail": "Bad signature."}, status=401)
        try:
            event = json.loads(raw)
        except ValueError:
            return Response({"detail": "Bad body."}, status=400)
        if not isinstance(event, dict):
            return Response({"detail": "Bad body."}, status=400)
        return Response({"result": calls.handle_webhook(event)})
