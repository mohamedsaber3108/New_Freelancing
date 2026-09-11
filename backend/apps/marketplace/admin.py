from django.contrib import admin
from unfold.admin import ModelAdmin as UnfoldModelAdmin
from unfold.admin import TabularInline as UnfoldTabularInline

from .models import (
    ConsultationType,
    Expert,
    Outcome,
    Service,
    ServiceAddon,
    ServiceCategory,
    ServicePackage,
    ServiceVersion,
    Solution,
    SolutionComponent,
    SolutionMilestone,
    SolutionRole,
    Team,
    TeamMember,
)


class ServicePackageInline(UnfoldTabularInline):
    model = ServicePackage
    extra = 0


class ServiceAddonInline(UnfoldTabularInline):
    model = ServiceAddon
    extra = 0


@admin.register(ServiceCategory)
class ServiceCategoryAdmin(UnfoldModelAdmin):
    list_display = ["name", "key", "kind", "parent", "is_active"]
    list_filter = ["kind", "is_active"]
    search_fields = ["name", "key"]


@admin.register(Service)
class ServiceAdmin(UnfoldModelAdmin):
    list_display = ["title", "provider", "category", "status", "rating", "version"]
    list_filter = ["status", "engagement_type"]
    search_fields = ["title", "slug", "provider__name"]
    readonly_fields = ["uuid", "created_at", "updated_at", "views", "orders"]
    inlines = [ServicePackageInline, ServiceAddonInline]


@admin.register(ServiceVersion)
class ServiceVersionAdmin(UnfoldModelAdmin):
    list_display = ["service", "version", "created_at"]
    readonly_fields = ["uuid", "created_at", "updated_at", "snapshot"]


class SolutionComponentInline(UnfoldTabularInline):
    model = SolutionComponent
    extra = 0


class SolutionRoleInline(UnfoldTabularInline):
    model = SolutionRole
    extra = 0


class SolutionMilestoneInline(UnfoldTabularInline):
    model = SolutionMilestone
    extra = 0


@admin.register(Solution)
class SolutionAdmin(UnfoldModelAdmin):
    list_display = ["title", "category", "status", "duration_weeks", "confidence"]
    list_filter = ["status"]
    search_fields = ["title", "slug", "problem"]
    inlines = [SolutionComponentInline, SolutionRoleInline, SolutionMilestoneInline]


@admin.register(Outcome)
class OutcomeAdmin(UnfoldModelAdmin):
    list_display = ["label", "metric", "status", "confidence"]
    list_filter = ["status"]


class TeamMemberInline(UnfoldTabularInline):
    model = TeamMember
    extra = 0


@admin.register(Team)
class TeamAdmin(UnfoldModelAdmin):
    list_display = ["name", "focus", "rating", "availability", "is_active"]
    list_filter = ["availability", "is_active"]
    search_fields = ["name", "focus"]
    inlines = [TeamMemberInline]


class ConsultationTypeInline(UnfoldTabularInline):
    model = ConsultationType
    extra = 0


@admin.register(Expert)
class ExpertAdmin(UnfoldModelAdmin):
    list_display = ["name", "specialty", "rating", "sessions", "is_active"]
    search_fields = ["name", "specialty"]
    inlines = [ConsultationTypeInline]
