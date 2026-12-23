"""
Marketplace APIs: catalog lists (services/solutions/teams), rich offering detail
(service/solution/team/expert), and freelancer service CRUD. Public reads are
published/active-filtered. Writes route through the Policy Decision Engine + audit + events.
"""

from __future__ import annotations

from django.conf import settings
from django.db import transaction
from django.db.models import F
from django.utils.text import slugify
from django_filters.rest_framework import DjangoFilterBackend
from drf_spectacular.utils import extend_schema, inline_serializer
from rest_framework import filters as drf_filters
from rest_framework import serializers as drf
from rest_framework import status
from rest_framework.generics import ListAPIView
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.ai import hooks as ai_hooks
from apps.core import audit
from apps.core.catalog_cache import CachedCatalogListMixin
from apps.core.events import emit
from apps.core.policy import is_allowed

from .models import Expert, Service, ServiceStatus, Solution, Team
from .serializers import (
    ExpertProfileSerializer,
    FreelancerServiceSerializer,
    ServiceCardSerializer,
    ServiceOfferingSerializer,
    SolutionCardSerializer,
    SolutionOfferingSerializer,
    TeamCardSerializer,
    TeamProfileSerializer,
)


# ── Catalog lists (catalogService) ───────────────────────────────────────────
@extend_schema(tags=["catalog"], responses={200: ServiceCardSerializer(many=True)})
class ServiceListView(CachedCatalogListMixin, ListAPIView):
    serializer_class = ServiceCardSerializer
    permission_classes = [AllowAny]
    filter_backends = [DjangoFilterBackend, drf_filters.SearchFilter, drf_filters.OrderingFilter]
    search_fields = ["title", "summary", "skills"]
    ordering_fields = ["rating", "created_at"]
    ordering = ["-rating"]
    queryset = Service.objects.none()

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):
            return Service.objects.none()
        return (
            Service.objects.filter(status=ServiceStatus.PUBLISHED)
            .select_related("provider", "category")
            .prefetch_related("packages")
        )


@extend_schema(tags=["catalog"], responses={200: SolutionCardSerializer(many=True)})
class SolutionListView(CachedCatalogListMixin, ListAPIView):
    serializer_class = SolutionCardSerializer
    permission_classes = [AllowAny]
    filter_backends = [DjangoFilterBackend, drf_filters.SearchFilter, drf_filters.OrderingFilter]
    search_fields = ["title", "problem", "outcome"]
    ordering = ["-created_at"]
    queryset = Solution.objects.none()

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):
            return Solution.objects.none()
        return (
            Solution.objects.filter(status=ServiceStatus.PUBLISHED)
            .select_related("category")
            .prefetch_related("roles")
        )


@extend_schema(tags=["catalog"], responses={200: TeamCardSerializer(many=True)})
class TeamListView(CachedCatalogListMixin, ListAPIView):
    serializer_class = TeamCardSerializer
    permission_classes = [AllowAny]
    filter_backends = [drf_filters.SearchFilter, drf_filters.OrderingFilter]
    search_fields = ["name", "focus"]
    ordering = ["-rating"]
    queryset = Team.objects.none()

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):
            return Team.objects.none()
        return Team.objects.filter(is_active=True).prefetch_related("members")


# ── Offering detail (offeringService) ────────────────────────────────────────
@extend_schema(tags=["offerings"], responses={200: ServiceOfferingSerializer})
class ServiceOfferingView(APIView):
    permission_classes = [AllowAny]

    def get(self, request, slug):
        from rest_framework.exceptions import NotFound

        svc = (
            Service.objects.filter(slug=slug, status=ServiceStatus.PUBLISHED)
            .select_related("provider", "category")
            .prefetch_related("packages", "addons")
            .first()
        )
        if svc is None:
            raise NotFound("Service not found.")
        Service.objects.filter(pk=svc.pk).update(views=F("views") + 1)
        return Response(ServiceOfferingSerializer(svc, context={"request": request}).data)


@extend_schema(tags=["offerings"], responses={200: SolutionOfferingSerializer})
class SolutionOfferingView(APIView):
    permission_classes = [AllowAny]

    def get(self, request, slug):
        from rest_framework.exceptions import NotFound

        sol = (
            Solution.objects.filter(slug=slug, status=ServiceStatus.PUBLISHED)
            .select_related("category", "team")
            .prefetch_related("components", "roles", "milestones")
            .first()
        )
        if sol is None:
            raise NotFound("Solution not found.")
        return Response(SolutionOfferingSerializer(sol, context={"request": request}).data)


@extend_schema(tags=["offerings"], responses={200: TeamProfileSerializer})
class TeamProfileView(APIView):
    permission_classes = [AllowAny]

    def get(self, request, team_id):
        from rest_framework.exceptions import NotFound

        team = Team.objects.filter(uuid=team_id, is_active=True).prefetch_related("members").first()
        if team is None:
            raise NotFound("Team not found.")
        return Response(TeamProfileSerializer(team, context={"request": request}).data)


@extend_schema(tags=["offerings"], responses={200: ExpertProfileSerializer})
class ExpertProfileView(APIView):
    permission_classes = [AllowAny]

    def get(self, request, expert_id):
        from rest_framework.exceptions import NotFound

        expert = (
            Expert.objects.filter(uuid=expert_id, is_active=True)
            .prefetch_related("consultation_types")
            .first()
        )
        if expert is None:
            raise NotFound("Expert not found.")
        return Response(ExpertProfileSerializer(expert, context={"request": request}).data)


# ── Freelancer OS service CRUD (freelancerService) ───────────────────────────
def _caller_provider(user):
    from apps.talent.models import Provider

    return Provider.objects.filter(owner_user=user).order_by("created_at").first()


@extend_schema(tags=["marketplace"], responses={200: FreelancerServiceSerializer(many=True)})
class FreelancerServicesView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        provider = _caller_provider(request.user)
        qs = (
            Service.objects.filter(provider=provider).prefetch_related(
                "packages", "addons", "moderation"
            )
            if provider
            else Service.objects.none()
        )
        data = FreelancerServiceSerializer(qs, many=True).data
        return Response({"count": len(data), "next": None, "previous": None, "results": data})


@extend_schema(tags=["marketplace"], responses={200: FreelancerServiceSerializer})
class FreelancerServiceDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, service_id):
        from rest_framework.exceptions import NotFound

        provider = _caller_provider(request.user)
        svc = (
            Service.objects.filter(provider=provider, uuid=service_id).first() if provider else None
        )
        if svc is None:
            raise NotFound("Service not found.")
        return Response(FreelancerServiceSerializer(svc).data)


@extend_schema(
    tags=["marketplace"],
    request=inline_serializer(
        name="SaveService",
        fields={
            "id": drf.CharField(required=False),
            "title": drf.CharField(),
            "description": drf.CharField(required=False),
            "category": drf.CharField(required=False),
            "skills": drf.ListField(child=drf.CharField(), required=False),
            "deliverables": drf.ListField(child=drf.CharField(), required=False),
            "status": drf.CharField(required=False),
        },
    ),
    responses={200: FreelancerServiceSerializer},
)
class SaveServiceView(APIView):
    permission_classes = [IsAuthenticated]

    @transaction.atomic
    def post(self, request):
        if not is_allowed(request.user, "service.create"):
            return Response({"detail": "Not permitted."}, status=status.HTTP_403_FORBIDDEN)
        provider = _caller_provider(request.user)
        if provider is None:
            return Response({"detail": "No provider profile."}, status=status.HTTP_404_NOT_FOUND)
        data = request.data
        svc_id = data.get("id")
        svc = Service.objects.filter(provider=provider, uuid=svc_id).first() if svc_id else None
        title = data.get("title", "").strip()
        if not svc and not title:
            return Response({"title": ["Title is required."]}, status=status.HTTP_400_BAD_REQUEST)

        new_status = data.get("status", svc.status if svc else ServiceStatus.DRAFT)
        # SV-01: only staff publish. "published" from the owner means "send for review",
        # unless the service is already public (edits of a live service stay live).
        if (
            new_status == ServiceStatus.PUBLISHED
            and settings.SERVICE_APPROVAL_REQUIRED
            and not (svc and svc.status == ServiceStatus.PUBLISHED)
        ):
            new_status = ServiceStatus.REVIEW
        fields = dict(
            title=title or (svc.title if svc else ""),
            description=data.get("description", svc.description if svc else ""),
            skills=data.get("skills", svc.skills if svc else []),
            deliverables=data.get("deliverables", svc.deliverables if svc else []),
            requirements=data.get("requirements", svc.requirements if svc else []),
            status=new_status,
        )
        if svc is None:
            base_slug = slugify(title) or "service"
            slug = base_slug
            i = 1
            while Service.objects.filter(slug=slug).exists():
                i += 1
                slug = f"{base_slug}-{i}"
            svc = Service.objects.create(provider=provider, slug=slug, **fields)
            emit("service.created", "service", str(svc.uuid), {"title": svc.title})
            audit.record("service.created", resource_type="service", resource_id=str(svc.uuid))
        else:
            # Bump immutable version snapshot when a published service changes materially.
            from .models import ServiceVersion

            if svc.status == ServiceStatus.PUBLISHED:
                ServiceVersion.objects.get_or_create(
                    service=svc,
                    version=svc.version,
                    defaults={"snapshot": FreelancerServiceSerializer(svc).data},
                )
                svc.version += 1
            for k, v in fields.items():
                setattr(svc, k, v)
            svc.save()
            if svc.status == ServiceStatus.PUBLISHED and data.get("status") == "published":
                emit("service.published", "service", str(svc.uuid), {"title": svc.title})
            audit.record("service.updated", resource_type="service", resource_id=str(svc.uuid))
        if svc.status == ServiceStatus.REVIEW:
            # Advice for the staff queue only (Spec 05 moderation.screen). Never blocks the save
            # and never changes the status: a human decides.
            ai_hooks.screen_service(svc)
        return Response(FreelancerServiceSerializer(svc).data)
