"""Interview scheduling endpoints (Spec 11 task 8). See interviews.py for the rules."""

from __future__ import annotations

from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import extend_schema
from rest_framework.response import Response

from . import interviews
from .views_contracts import Base


@extend_schema(
    tags=["interviews"], request=OpenApiTypes.OBJECT, responses={200: OpenApiTypes.OBJECT}
)
class InterviewsView(Base):
    def get(self, request):
        return Response({"results": interviews.mine(request.user)})

    def post(self, request):
        d = request.data
        out = interviews.propose(
            request.user, d.get("providerId"), d.get("slots"), d.get("link", ""), d.get("note", "")
        )
        return Response(out, status=201)


@extend_schema(
    tags=["interviews"], request=OpenApiTypes.OBJECT, responses={200: OpenApiTypes.OBJECT}
)
class InterviewConfirmView(Base):
    def post(self, request, interview_id):
        return Response(
            interviews.confirm(
                request.user,
                interview_id,
                request.data.get("slotIndex"),
                request.data.get("link", ""),
            )
        )


@extend_schema(tags=["interviews"], request=None, responses={200: OpenApiTypes.OBJECT})
class InterviewDeclineView(Base):
    def post(self, request, interview_id):
        return Response(interviews.decline(request.user, interview_id))


@extend_schema(tags=["interviews"], request=None, responses={200: OpenApiTypes.OBJECT})
class InterviewCancelView(Base):
    def post(self, request, interview_id):
        return Response(interviews.cancel(request.user, interview_id))


@extend_schema(
    tags=["interviews"], request=OpenApiTypes.OBJECT, responses={200: OpenApiTypes.OBJECT}
)
class InterviewLinkView(Base):
    def post(self, request, interview_id):
        return Response(interviews.set_link(request.user, interview_id, request.data.get("link")))
