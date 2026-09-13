from django.contrib import admin
from unfold.admin import ModelAdmin as UnfoldModelAdmin
from unfold.admin import TabularInline as UnfoldTabularInline

from .models import (
    AvailabilityPlan,
    CapacityCommitment,
    CaseStudy,
    PortfolioItem,
    ProofOfWork,
    Provider,
    ProviderMember,
    ProviderSkill,
    SkillEvidence,
    WorkHistory,
)


class ProviderSkillInline(UnfoldTabularInline):
    model = ProviderSkill
    extra = 0
    autocomplete_fields = ["skill"]


class ProviderMemberInline(UnfoldTabularInline):
    model = ProviderMember
    extra = 0
    autocomplete_fields = ["user"]


@admin.register(Provider)
class ProviderAdmin(UnfoldModelAdmin):
    list_display = [
        "name",
        "provider_type",
        "verification_level",
        "availability",
        "rating",
        "visibility",
        "is_active",
    ]
    list_filter = ["provider_type", "verification_level", "availability", "visibility", "is_active"]
    search_fields = ["name", "slug", "headline", "uuid"]
    readonly_fields = ["uuid", "created_at", "updated_at"]
    inlines = [ProviderSkillInline, ProviderMemberInline]


@admin.register(ProviderSkill)
class ProviderSkillAdmin(UnfoldModelAdmin):
    list_display = ["provider", "skill", "level", "confidence", "last_used"]
    list_filter = ["level"]
    search_fields = ["provider__name", "skill__name"]


@admin.register(SkillEvidence)
class SkillEvidenceAdmin(UnfoldModelAdmin):
    list_display = ["provider_skill", "evidence_type", "strength", "verified"]
    list_filter = ["evidence_type", "verified"]


@admin.register(AvailabilityPlan)
class AvailabilityPlanAdmin(UnfoldModelAdmin):
    list_display = ["provider", "status", "hours_per_week", "committed_hours"]


@admin.register(CapacityCommitment)
class CapacityCommitmentAdmin(UnfoldModelAdmin):
    list_display = ["provider", "label", "hours_per_week", "state", "ends_on"]
    list_filter = ["state"]


@admin.register(PortfolioItem)
class PortfolioItemAdmin(UnfoldModelAdmin):
    list_display = ["title", "provider", "verified", "year"]
    search_fields = ["title", "provider__name"]


@admin.register(CaseStudy)
class CaseStudyAdmin(UnfoldModelAdmin):
    list_display = ["title", "provider", "published"]
    search_fields = ["title", "provider__name"]


@admin.register(ProofOfWork)
class ProofOfWorkAdmin(UnfoldModelAdmin):
    list_display = ["title", "provider", "visibility", "verified"]
    list_filter = ["visibility", "verified"]


@admin.register(WorkHistory)
class WorkHistoryAdmin(UnfoldModelAdmin):
    list_display = ["title", "provider", "rating"]
