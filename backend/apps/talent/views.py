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
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView

from apps.accounts.models import AccountStatus
from apps.core import audit
from apps.core.catalog_cache import CachedCatalogListMixin
from apps.core.events import emit

from . import capacity as cap
from . import scoring
from .models import (
    Availability,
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


@extend_schema(
    tags=["talent"],
    request=inline_serializer(
        name="PortfolioImportRequest",
        fields={"url": drf.CharField(max_length=500), "save": drf.BooleanField(required=False)},
    ),
    responses={200: OpenApiResponse(description="Preview"), 201: PortfolioItemSerializer},
)
class FreelancerPortfolioImportView(APIView):
    """Preview (save=false) or create a portfolio item from a public link. Off by default."""

    permission_classes = [IsAuthenticated]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "portfolio_import"

    def post(self, request):
        from django.conf import settings
        from rest_framework.exceptions import APIException, NotFound, ValidationError

        from . import importers

        if not getattr(settings, "PORTFOLIO_IMPORT_ENABLED", False):
            raise NotFound("Portfolio import is not enabled.")
        provider = _caller_provider(request.user)
        if provider is None:
            raise ValidationError({"detail": "Create your provider profile first."})
        data = request.data if isinstance(request.data, dict) else {}
        url = data.get("url")
        try:
            if data.get("save") is True:
                item, created = importers.import_item(provider, url)
                if created:
                    audit.record(
                        "portfolio.imported",
                        resource_type="portfolio_item",
                        resource_id=str(item.uuid),
                        after={"kind": item.source_kind},
                        ip=request.META.get("REMOTE_ADDR"),
                    )
                return Response(
                    PortfolioItemSerializer(item).data,
                    status=status.HTTP_201_CREATED if created else status.HTTP_200_OK,
                )
            return Response(importers.preview(url))
        except importers.ImportRefused as exc:
            err = APIException(detail=str(exc))
            err.status_code = 422
            err.default_code = f"IMPORT_{exc.code.upper()}"  # stable code for the client
            raise err from None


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
        data = request.data if isinstance(request.data, dict) else {}
        clean = _clean_availability(data)
        for field, value in clean.items():
            setattr(plan, field, value)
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
                "forecast": cap.forecast(provider),
                "advice": (["You are near full capacity."] if util >= 80 else []),
            }
        )


def _clean_availability(data: dict) -> dict:
    """Only the plan's own fields, each checked. Vacations are {from, to, label} date ranges."""
    from datetime import date

    from rest_framework.exceptions import ValidationError

    out: dict = {}
    if "status" in data:
        if data["status"] not in {c.value for c in Availability}:
            raise ValidationError({"status": "Choose a valid status."})
        out["status"] = data["status"]
    if "hoursPerWeek" in data:
        hours = data["hoursPerWeek"]
        if isinstance(hours, bool) or not isinstance(hours, int) or not 0 <= hours <= 168:
            raise ValidationError({"hoursPerWeek": "Enter whole hours from 0 to 168."})
        out["hours_per_week"] = hours
    if "timezone" in data:
        if not isinstance(data["timezone"], str) or len(data["timezone"]) > 64:
            raise ValidationError({"timezone": "Enter a time zone name."})
        out["timezone"] = data["timezone"]
    if "vacations" in data:
        rows = data["vacations"]
        if not isinstance(rows, list) or len(rows) > 24:
            raise ValidationError({"vacations": "Send a list of at most 24 ranges."})
        clean = []
        for row in rows:
            try:
                start = date.fromisoformat(str(row["from"]))
                end = date.fromisoformat(str(row["to"]))
            except (KeyError, TypeError, ValueError):
                raise ValidationError(
                    {"vacations": "Each range needs from and to dates."}
                ) from None
            if end < start:
                raise ValidationError({"vacations": "A range cannot end before it starts."})
            clean.append(
                {
                    "from": start.isoformat(),
                    "to": end.isoformat(),
                    "label": str(row.get("label") or "")[:80],
                }
            )
        out["vacations"] = clean
    for key, field in (("weekly", "weekly"), ("preferredEngagements", "preferred_engagements")):
        if key in data:
            if not isinstance(data[key], list) or len(data[key]) > 50:
                raise ValidationError({key: "Send a list."})
            out[field] = data[key]
    return out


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
