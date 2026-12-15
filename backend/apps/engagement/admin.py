from django.contrib import admin

from .models import (
    ChangeRequest,
    Clause,
    ClientRequest,
    ContractRecord,
    ContractTemplate,
    Deliverable,
    Dispute,
    Integration,
    Milestone,
    Procurement,
    Project,
    ProjectOutcome,
    ProjectRisk,
    QACheck,
    Signature,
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


admin.site.register(
    [Milestone, Deliverable, ChangeRequest, ProjectRisk, QACheck, ProjectOutcome, TaskColumn, Task]
)


class ClauseInline(admin.TabularInline):
    model = Clause
    extra = 0
    fields = ("code", "version", "title_en", "title_ar", "body_en", "body_ar", "legal_status")


@admin.register(ContractTemplate)
class ContractTemplateAdmin(admin.ModelAdmin):
    """Counsel edits the wording here and sets `legal_status` to "approved" per clause, then the
    template `status` to "approved". Until then contracts built from it cannot be signed."""

    list_display = ("code", "version", "status", "note")
    list_filter = ("status",)
    inlines = [ClauseInline]


@admin.register(Signature)
class SignatureAdmin(admin.ModelAdmin):
    """Signatures are evidence: nobody adds, edits or deletes them here."""

    list_display = ("contract", "role", "user", "signed_at", "content_sha256")

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
