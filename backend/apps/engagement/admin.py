from django.contrib import admin

from .models import (
    ChangeRequest,
    ClientRequest,
    ContractRecord,
    Deliverable,
    Dispute,
    Integration,
    Milestone,
    Procurement,
    Project,
    ProjectOutcome,
    ProjectRisk,
    QACheck,
    Task,
    TaskColumn,
)


class MilestoneInline(admin.TabularInline):
    model = Milestone
    extra = 0


@admin.register(Project)
class ProjectAdmin(admin.ModelAdmin):
    list_display = ("reference", "name", "state", "health", "progress", "provider_name")
    list_filter = ("state", "health")
    search_fields = ("reference", "name", "client_name", "provider_name")
    inlines = [MilestoneInline]


@admin.register(ClientRequest)
class ClientRequestAdmin(admin.ModelAdmin):
    list_display = ("reference", "title", "status", "owner_name", "created_at")
    list_filter = ("status",)


@admin.register(ContractRecord)
class ContractRecordAdmin(admin.ModelAdmin):
    list_display = ("reference", "title", "counterparty", "status", "version", "is_signed")
    list_filter = ("status", "is_signed")


@admin.register(Dispute)
class DisputeAdmin(admin.ModelAdmin):
    list_display = ("uuid", "project_label", "status", "created_at")
    list_filter = ("status",)


@admin.register(Procurement)
class ProcurementAdmin(admin.ModelAdmin):
    list_display = ("uuid", "organization", "recommendation", "created_at")


@admin.register(Integration)
class IntegrationAdmin(admin.ModelAdmin):
    list_display = ("name", "category", "status", "organization")
    list_filter = ("category", "status")


admin.site.register([Milestone, Deliverable, ChangeRequest, ProjectRisk, QACheck,
                     ProjectOutcome, TaskColumn, Task])
