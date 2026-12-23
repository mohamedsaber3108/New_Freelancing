"""
Trust & Quality APIs matching the frontend platformService (trust / reviews / review-submit)
and freelancerService (reputation), plus a milestone-acceptance endpoint that drives the full
trust chain (QA -> acceptance -> outcome -> proof -> reputation).
"""

from __future__ import annotations

from django.core.exceptions import ValidationError as DjangoValidationError
from drf_spectacular.utils import OpenApiResponse, extend_schema, inline_serializer
from rest_framework import serializers as drf
from rest_framework.exceptions import NotFound, PermissionDenied
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.core import audit
from apps.core.authz import can_accept_milestone, visible_projects

from . import engines, projections


def visible_projects_milestones(user):
    from apps.engagement.models import Milestone

    return Milestone.objects.filter(project__in=visible_projects(user))


def _list(results):
    return {"count": len(results), "next": None, "previous": None, "results": results}


@extend_schema(tags=["trust"], responses={200: OpenApiResponse(description="TrustProfile")})
class TrustProfileView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        return Response(projections.trust_profile(request.user))


@extend_schema(tags=["trust"], responses={200: OpenApiResponse(description="ReviewSubject list")})
class ReviewSubjectsView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        return Response(_list(projections.review_subjects(request.user)))


@extend_schema(
    tags=["trust"],
    request=inline_serializer(
        name="SubmitReviewRequest",
        fields={
            "projectId": drf.CharField(required=False),
            "rating": drf.FloatField(required=False),
            "body": drf.CharField(required=False),
        },
    ),
    responses={200: OpenApiResponse(description="Review receipt")},
)
class SubmitReviewView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        review = engines.submit_review(request.data or {}, user=request.user)
        return Response(
            {
                "id": str(review.uuid),
                "submittedAt": review.created_at.isoformat(),
                "status": review.status,
            }
        )


@extend_schema(tags=["trust"], responses={200: OpenApiResponse(description="Reputation")})
class ReputationView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        return Response(projections.reputation(request.user))


@extend_schema(
    tags=["trust"],
    request=inline_serializer(
        name="MilestoneAcceptRequest",
        fields={
            "milestoneId": drf.CharField(),
            "note": drf.CharField(required=False),
            "measured": drf.CharField(required=False),
        },
    ),
    responses={200: OpenApiResponse(description="Trust chain result")},
)
class MilestoneAcceptView(APIView):
    """Accept a milestone and drive QA -> acceptance -> outcome -> proof -> reputation."""

    permission_classes = [IsAuthenticated]

    def post(self, request):
        data = request.data or {}
        try:
            milestone = (
                visible_projects_milestones(request.user)
                .filter(uuid=data.get("milestoneId"))
                .select_related("project", "project__provider")
                .first()
            )
        except (ValueError, DjangoValidationError):
            milestone = None
        # Not visible to this user: 404, so ids cannot be probed.
        if not milestone:
            raise NotFound("Milestone not found.")
        project = milestone.project
        if not can_accept_milestone(request.user, project):
            audit.record(
                "milestone.accept_denied",
                resource_type="milestone",
                resource_id=str(milestone.uuid),
            )
            raise PermissionDenied("Only the client can accept this milestone.")

        if milestone.acceptance == "accepted":
            # Already accepted: say so, change nothing, post nothing.
            return Response(
                {
                    "milestoneId": str(milestone.uuid),
                    "qa": None,
                    "accepted": True,
                    "alreadyAccepted": True,
                    "projectState": project.state,
                    "outcome": None,
                    "proof": None,
                    "reputation": None,
                }
            )

        if milestone.payment != "funded":
            raise engines.MilestoneNotFunded()

        result = engines.complete_milestone_chain(
            milestone, user=request.user, measured=data.get("measured", "")
        )
        project.refresh_from_db()
        return Response(
            {
                "milestoneId": str(milestone.uuid),
                "qa": {"status": result["qa"].status, "score": result["qa"].score},
                "accepted": True,
                "projectState": project.state,
                "outcome": (
                    {
                        "metric": result["outcome"].metric,
                        "confidence": result["outcome"].confidence,
                        "status": result["outcome"].status,
                    }
                    if result["outcome"]
                    else None
                ),
                "proof": (result["proof"].verification_ref if result["proof"] else None),
                "reputation": (
                    {"score": result["reputation"].score, "level": result["reputation"].level}
                    if result["reputation"]
                    else None
                ),
            }
        )
