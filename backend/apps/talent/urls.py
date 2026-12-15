"""Talent + catalog routes (mounted under /api/v1/)."""

from django.urls import path

from .catalog_views import ProofOfWorkListView, ReviewsListView, SkillsCatalogView
from .views import (
    AddProviderSkillView,
    FreelancerAvailabilityView,
    FreelancerCapacityView,
    FreelancerCaseStudiesView,
    FreelancerPortfolioImportView,
    FreelancerPortfolioView,
    FreelancerSkillsView,
    ProviderDetailView,
    ProviderListView,
    TalentProfileView,
)

urlpatterns = [
    # Public discovery (talentService)
    path("providers", ProviderListView.as_view(), name="providers"),
    path("providers/<uuid:provider_id>", ProviderDetailView.as_view(), name="provider-detail"),
    path("reviews", ReviewsListView.as_view(), name="reviews"),
    path("proof-of-work", ProofOfWorkListView.as_view(), name="proof-of-work"),
    # Catalog (catalogService) — services/solutions/teams now served by apps.marketplace (M3)
    path("skills", SkillsCatalogView.as_view(), name="catalog-skills"),
    # Offerings (offeringService)
    path("offerings/talent/<slug:slug>", TalentProfileView.as_view(), name="offering-talent"),
    # Freelancer OS (talent-owned surfaces)
    path("freelancer/skills", FreelancerSkillsView.as_view(), name="freelancer-skills"),
    path("freelancer/skills/add", AddProviderSkillView.as_view(), name="freelancer-skill-add"),
    path("freelancer/portfolio", FreelancerPortfolioView.as_view(), name="freelancer-portfolio"),
    path(
        "freelancer/portfolio/import",
        FreelancerPortfolioImportView.as_view(),
        name="freelancer-portfolio-import",
    ),
    path(
        "freelancer/case-studies",
        FreelancerCaseStudiesView.as_view(),
        name="freelancer-case-studies",
    ),
    path(
        "freelancer/availability",
        FreelancerAvailabilityView.as_view(),
        name="freelancer-availability",
    ),
    # Frontend freelancerService.saveAvailability POSTs to the explicit /save path.
    path(
        "freelancer/availability/save",
        FreelancerAvailabilityView.as_view(),
        name="freelancer-availability-save",
    ),
    path("freelancer/capacity", FreelancerCapacityView.as_view(), name="freelancer-capacity"),
]
