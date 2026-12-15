"""Endpoints for Freelancer Pro purchase, the custom profile URL and first-proposal review
(Spec 10 tasks 10 and 11). All need a signed-in user and act on that user's own data."""

from __future__ import annotations

from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import extend_schema
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView

from . import freelancer_mentor as mentor
from . import freelancer_pro as pro


class _Base(APIView):
    permission_classes = [IsAuthenticated]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "proposal_write"


@extend_schema(
    tags=["freelancer"], request=OpenApiTypes.OBJECT, responses={200: OpenApiTypes.OBJECT}
)
class ProSubscribeView(_Base):
    def post(self, request):
        return Response(pro.subscribe(request.user, str(request.data.get("interval") or "")))


@extend_schema(
    tags=["freelancer"], request=OpenApiTypes.OBJECT, responses={200: OpenApiTypes.OBJECT}
)
class ProCancelView(_Base):
    def post(self, request):
        return Response(pro.cancel(request.user))


@extend_schema(
    tags=["freelancer"], request=OpenApiTypes.OBJECT, responses={200: OpenApiTypes.OBJECT}
)
class ProProfileUrlView(_Base):
    def post(self, request):
        return Response(pro.set_profile_url(request.user, str(request.data.get("slug") or "")))


@extend_schema(
    tags=["freelancer"], request=OpenApiTypes.OBJECT, responses={200: OpenApiTypes.OBJECT}
)
class ReviewRequestView(_Base):
    def get(self, request):
        return Response({"state": mentor.state(request.user)})

    def post(self, request):
        return Response(
            mentor.request_review(request.user, request.data.get("proposalId")), status=201
        )


@extend_schema(tags=["freelancer"], responses={200: OpenApiTypes.OBJECT})
class ReviewQueueView(_Base):
    def get(self, request):
        return Response({"results": mentor.queue(request.user)})


@extend_schema(
    tags=["freelancer"], request=OpenApiTypes.OBJECT, responses={200: OpenApiTypes.OBJECT}
)
class ReviewAnswerView(_Base):
    def post(self, request, request_id):
        return Response(mentor.submit_review(request.user, request_id, request.data.get("comment")))
