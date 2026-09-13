"""
Trust & Quality APIs matching the frontend platformService (trust / reviews / review-submit)
and freelancerService (reputation), plus a milestone-acceptance endpoint that drives the full
trust chain (QA -> acceptance -> outcome -> proof -> reputation).
"""

from __future__ import annotations

from drf_spectacular.utils import OpenApiResponse, extend_schema, inline_serializer
from rest_framework import serializers as drf
from rest_framework.exceptions import NotFound, PermissionDenied
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from . import engines, projections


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
        from apps.engagement.models import Milestone

        data = request.data or {}
        milestone = (
            Milestone.objects.filter(uuid=data.get("milestoneId"))
            .select_related("project", "project__provider")
            .first()
        )
        if not milestone:
            raise NotFound("Milestone not found.")
        project = milestone.project
        # Only the project's client (or org member) may accept.
        if project.client_user_id and project.client_user_id != request.user.id:
            from apps.organizations.models import Membership

            if not (
                project.organization_id
                and Membership.objects.filter(
                    user=request.user, organization_id=project.organization_id, status="active"
                ).exists()
            ):
                raise PermissionDenied("Only the client can accept this milestone.")

        result = engines.complete_milestone_chain(
            milestone, user=request.user, measured=data.get("measured", "")
        )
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
