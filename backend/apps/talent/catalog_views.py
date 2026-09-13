"""
Catalog read endpoints (frontend catalogService): skills (real, from ontology now),
and services/solutions/teams (list shells returning real empty pages until the
Service & Solution domain lands in M3 — never fabricated data).
Also reviews / proof-of-work list endpoints used by talentService.
"""

from __future__ import annotations

from drf_spectacular.utils import OpenApiResponse, extend_schema
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.skills.models import Skill

from .models import ProfileVisibility, ProofOfWork
from .serializers import ProofOfWorkSerializer

_PAGE = OpenApiResponse(description="Paginated envelope {count,next,previous,results}")


def _page(results):
    return {"count": len(results), "next": None, "previous": None, "results": results}


@extend_schema(tags=["catalog"], responses={200: _PAGE})
class SkillsCatalogView(APIView):
    """frontend catalogService.skills → /skills (string[] of skill names)."""

    permission_classes = [AllowAny]

    def get(self, request):
        q = (request.query_params.get("search") or "").strip()
        qs = Skill.objects.all()
        if q:
            qs = qs.filter(name__icontains=q)
        names = list(qs.order_by("name").values_list("name", flat=True)[:200])
        return Response(_page(names))


@extend_schema(tags=["catalog"], responses={200: _PAGE})
class ServicesCatalogView(APIView):
    """frontend catalogService.services → /services. Real data lands in M3."""

    permission_classes = [AllowAny]

    def get(self, request):
        return Response(_page([]))


@extend_schema(tags=["catalog"], responses={200: _PAGE})
class SolutionsCatalogView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        return Response(_page([]))


@extend_schema(tags=["catalog"], responses={200: _PAGE})
class TeamsCatalogView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        return Response(_page([]))


@extend_schema(tags=["catalog"], responses={200: _PAGE})
class ReviewsListView(APIView):
    """frontend talentService.reviews → /reviews. Real data lands in M7 (Trust)."""

    permission_classes = [AllowAny]

    def get(self, request):
        return Response(_page([]))


@extend_schema(tags=["catalog"], responses={200: ProofOfWorkSerializer(many=True)})
class ProofOfWorkListView(APIView):
    """frontend talentService.proofOfWork → /proof-of-work (public proof)."""

    permission_classes = [AllowAny]

    def get(self, request):
        items = ProofOfWork.objects.filter(
            visibility="public",
            verified=True,
            provider__visibility__in=[ProfileVisibility.PUBLIC, ProfileVisibility.MARKETPLACE],
        ).select_related("provider")[:100]
        data = ProofOfWorkSerializer(items, many=True).data
        return Response(_page(data))
