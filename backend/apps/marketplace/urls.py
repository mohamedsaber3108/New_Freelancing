"""Marketplace routes (mounted under /api/v1/)."""

from django.urls import path

from .content_moderation import ContentDecisionView, ContentQueueView
from .moderation import ModerationServiceDecisionView, ModerationServiceQueueView
from .views import (
    ExpertProfileView,
    FreelancerServiceDetailView,
    FreelancerServicesView,
    SaveServiceView,
    ServiceListView,
    ServiceOfferingView,
    SolutionListView,
    SolutionOfferingView,
    TeamListView,
    TeamProfileView,
)

urlpatterns = [
    # Staff moderation queue (needs moderation.manage)
    path(
        "staff/moderation/services",
        ModerationServiceQueueView.as_view(),
        name="moderation-services",
    ),
    path(
        "staff/moderation/services/<uuid:service_id>/decision",
        ModerationServiceDecisionView.as_view(),
        name="moderation-service-decision",
    ),
    # Reviews, chat messages and profiles (Spec 12 task 2)
    path("staff/moderation/content", ContentQueueView.as_view(), name="moderation-content"),
    path(
        "staff/moderation/content/<str:kind>/<uuid:uuid>/decision",
        ContentDecisionView.as_view(),
        name="moderation-content-decision",
    ),
    # Catalog lists (catalogService)
    path("services", ServiceListView.as_view(), name="services"),
    path("solutions", SolutionListView.as_view(), name="solutions"),
    path("teams", TeamListView.as_view(), name="teams"),
    # Offering detail (offeringService)
    path("offerings/service/<slug:slug>", ServiceOfferingView.as_view(), name="offering-service"),
    path(
        "offerings/solution/<slug:slug>", SolutionOfferingView.as_view(), name="offering-solution"
    ),
    path("offerings/team/<uuid:team_id>", TeamProfileView.as_view(), name="offering-team"),
    path("offerings/expert/<uuid:expert_id>", ExpertProfileView.as_view(), name="offering-expert"),
    # Freelancer OS service CRUD (freelancerService)
    path("freelancer/services", FreelancerServicesView.as_view(), name="freelancer-services"),
    path("freelancer/services/save", SaveServiceView.as_view(), name="freelancer-service-save"),
    path(
        "freelancer/services/<uuid:service_id>",
        FreelancerServiceDetailView.as_view(),
        name="freelancer-service-detail",
    ),
]
