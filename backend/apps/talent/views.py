"""
Talent APIs: public provider discovery, talent profile detail, and the freelancer
skills/portfolio/case-studies/availability/capacity surfaces. Public discovery is
visibility-filtered (only publicly discoverable providers). Writes route through policy.
"""

from __future__ import annotations

from django_filters.rest_framework import DjangoFilterBackend
from drf_spectacular.utils import OpenApiResponse, extend_schema, inline_serializer
from rest_framework import filters as drf_filters
from rest_framework import serializers as drf
from rest_framework import status
from rest_framework.generics import ListAPIView
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.models import AccountStatus
from apps.core import audit
from apps.core.catalog_cache import CachedCatalogListMixin
from apps.core.events import emit

from . import capacity as cap
from . import scoring
from .models import (
    AvailabilityPlan,
    CaseStudy,
    PortfolioItem,
    ProfileVisibility,
    Provider,
    ProviderSkill,
)
from .serializers import (
    AvailabilityPlanSerializer,
    CaseStudyFreelancerSerializer,
    PortfolioItemSerializer,
    ProviderCardSerializer,
    SkillRecordSerializer,
    TalentProfileSerializer,
)


def _discoverable():
    # A suspended owner's listing is hidden (FRL-ADM-04); unsuspending brings it back.
    return (
        Provider.objects.filter(
            is_active=True,
            visibility__in=[ProfileVisibility.PUBLIC, ProfileVisibility.MARKETPLACE],
        )
        .exclude(owner_user__status=AccountStatus.SUSPENDED)
        .prefetch_related("provider_skills__skill")
    )


@extend_schema(tags=["talent"], responses={200: ProviderCardSerializer(many=True)})
class ProviderListView(CachedCatalogListMixin, ListAPIView):
    """Public talent discovery (frontend talentService.list → /providers)."""

    serializer_class = ProviderCardSerializer
    permission_classes = [AllowAny]
    filter_backends = [DjangoFilterBackend, drf_filters.SearchFilter, drf_filters.OrderingFilter]
    filterset_fields = ["provider_type", "availability", "verification_level"]
    search_fields = ["name", "headline", "provider_skills__skill__name"]
    ordering_fields = ["rating", "completed_projects", "success_rate"]
    ordering = ["-rating"]
    queryset = Provider.objects.none()

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):
            return Provider.objects.none()
        qs = _discoverable()
        ptype = self.request.query_params.get("type")
        if ptype:
            qs = qs.filter(provider_type=ptype)
        return qs.distinct()


@extend_schema(tags=["talent"], responses={200: ProviderCardSerializer})
class ProviderDetailView(APIView):
    """frontend talentService.detail → /providers/{id}."""

    permission_classes = [AllowAny]

    def get(self, request, provider_id):
        from rest_framework.exceptions import NotFound

        provider = _discoverable().filter(uuid=provider_id).first()
        if provider is None:
            raise NotFound("Provider not found.")
        return Response(ProviderCardSerializer(provider, context={"request": request}).data)


@extend_schema(tags=["talent"], responses={200: TalentProfileSerializer})
class TalentProfileView(APIView):
    """frontend offeringService.talent(slug) → /offerings/talent/{slug}."""

    permission_classes = [AllowAny]

    def get(self, request, slug):
        from rest_framework.exceptions import NotFound

        provider = (
            _discoverable()
            .filter(slug=slug)
            .prefetch_related("case_studies", "portfolio", "work_history", "availability_plan")
            .first()
        )
        if provider is None:
            raise NotFound("Talent profile not found.")
        return Response(TalentProfileSerializer(provider, context={"request": request}).data)


# ── Freelancer OS surfaces (the caller's own provider) ───────────────────────
def _caller_provider(user):
    """The individual provider owned by the caller (created on demand for freelancers)."""
    provider = Provider.objects.filter(owner_user=user).order_by("created_at").first()
    return provider


@extend_schema(tags=["talent"], responses={200: SkillRecordSerializer(many=True)})
class FreelancerSkillsView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        provider = _caller_provider(request.user)
        skills = (
            provider.provider_skills.select_related("skill").prefetch_related("evidence")
            if provider
            else ProviderSkill.objects.none()
        )
        data = SkillRecordSerializer(skills, many=True).data
        return Response({"count": len(data), "next": None, "previous": None, "results": data})


@extend_schema(tags=["talent"], responses={200: PortfolioItemSerializer(many=True)})
class FreelancerPortfolioView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        provider = _caller_provider(request.user)
        items = provider.portfolio.all() if provider else PortfolioItem.objects.none()
        data = PortfolioItemSerializer(items, many=True).data
        return Response({"count": len(data), "next": None, "previous": None, "results": data})


@extend_schema(tags=["talent"], responses={200: CaseStudyFreelancerSerializer(many=True)})
class FreelancerCaseStudiesView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        provider = _caller_provider(request.user)
        items = provider.case_studies.all() if provider else CaseStudy.objects.none()
        data = CaseStudyFreelancerSerializer(items, many=True).data
        return Response({"count": len(data), "next": None, "previous": None, "results": data})


@extend_schema(tags=["talent"], responses={200: AvailabilityPlanSerializer})
class FreelancerAvailabilityView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(responses={200: AvailabilityPlanSerializer})
    def get(self, request):
        provider = _caller_provider(request.user)
        if provider is None:
            return Response(_empty_availability())
        plan, _ = AvailabilityPlan.objects.get_or_create(provider=provider)
        return Response(AvailabilityPlanSerializer(plan).data)

    @extend_schema(request=AvailabilityPlanSerializer, responses={200: AvailabilityPlanSerializer})
    def post(self, request):
        provider = _caller_provider(request.user)
        if provider is None:
            return Response({"detail": "No provider profile."}, status=status.HTTP_404_NOT_FOUND)
        plan, _ = AvailabilityPlan.objects.get_or_create(provider=provider)
        mapping = {
            "hoursPerWeek": "hours_per_week",
            "committedHours": "committed_hours",
            "preferredEngagements": "preferred_engagements",
            "blockedDates": "blocked_dates",
        }
        for k, v in request.data.items():
            field = mapping.get(k, k)
            if hasattr(plan, field):
                setattr(plan, field, v)
        plan.save()
        audit.record(
            "talent.availability.updated", resource_type="provider", resource_id=str(provider.uuid)
        )
        return Response(AvailabilityPlanSerializer(plan).data)


@extend_schema(tags=["talent"], responses={200: OpenApiResponse(description="Capacity plan")})
class FreelancerCapacityView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        provider = _caller_provider(request.user)
        if provider is None:
            return Response(
                {
                    "utilisationPct": 0,
                    "overbooked": False,
                    "workload": [],
                    "forecast": [],
                    "advice": [],
                }
            )
        workload = [
            {
                "project": c.label,
                "hoursPerWeek": c.hours_per_week,
                "until": c.ends_on.isoformat() if c.ends_on else "",
            }
            for c in provider.commitments.all()
        ]
        util = cap.utilisation_pct(provider)
        return Response(
            {
                "utilisationPct": util,
                "overbooked": cap.committed_hours(provider) > cap.weekly_capacity(provider),
                "workload": workload,
                "forecast": [],
                "advice": (["You are near full capacity."] if util >= 80 else []),
            }
        )


def _empty_availability():
    return {
        "status": "available",
        "hoursPerWeek": 40,
        "committedHours": 0,
        "timezone": "UTC",
        "weekly": [],
        "preferredEngagements": [],
        "vacations": [],
        "blockedDates": [],
    }


# ── Skill add + evidence (writes; policy-guarded) ────────────────────────────
@extend_schema(
    tags=["talent"],
    request=inline_serializer(
        name="AddSkill", fields={"name": drf.CharField(), "level": drf.CharField(required=False)}
    ),
    responses={201: SkillRecordSerializer},
)
class AddProviderSkillView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        from apps.core.policy import is_allowed
        from apps.skills.models import normalize_skill

        if not is_allowed(request.user, "skill.manage"):
            return Response({"detail": "Not permitted."}, status=status.HTTP_403_FORBIDDEN)
        provider = _caller_provider(request.user)
        if provider is None:
            return Response({"detail": "No provider profile."}, status=status.HTTP_404_NOT_FOUND)
        skill = normalize_skill(request.data.get("name", ""))
        if skill is None:
            return Response(
                {"name": ["Unknown skill (not in ontology)."]}, status=status.HTTP_400_BAD_REQUEST
            )
        ps, _ = ProviderSkill.objects.get_or_create(
            provider=provider,
            skill=skill,
            defaults={"level": request.data.get("level", "working")},
        )
        scoring.recompute_provider_skill(ps)
        emit("talent.skill.added", "provider", str(provider.uuid), {"skill": skill.key})
        audit.record("talent.skill.added", resource_type="provider", resource_id=str(provider.uuid))
        return Response(SkillRecordSerializer(ps).data, status=status.HTTP_201_CREATED)
