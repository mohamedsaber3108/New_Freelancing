from django.contrib import admin

from .models import (
    Acceptance,
    FraudSignal,
    Incident,
    OutcomeVerification,
    ProofOfWork,
    QAReview,
    ReputationSnapshot,
    Review,
    SLA,
)


@admin.register(QAReview)
class QAReviewAdmin(admin.ModelAdmin):
    list_display = ("project", "milestone", "kind", "status", "score", "created_at")
    list_filter = ("kind", "status")


@admin.register(Acceptance)
class AcceptanceAdmin(admin.ModelAdmin):
    list_display = ("milestone", "decision", "decided_by", "created_at")
    list_filter = ("decision",)


@admin.register(OutcomeVerification)
class OutcomeVerificationAdmin(admin.ModelAdmin):
    list_display = ("project", "metric", "confidence", "status", "created_at")
    list_filter = ("status",)


@admin.register(Review)
class ReviewAdmin(admin.ModelAdmin):
    list_display = ("provider", "author_name", "rating", "project_label", "created_at")


@admin.register(ReputationSnapshot)
class ReputationSnapshotAdmin(admin.ModelAdmin):
    list_display = ("provider", "score", "level", "context", "created_at")
    list_filter = ("level", "context")


@admin.register(ProofOfWork)
class ProofOfWorkAdmin(admin.ModelAdmin):
    list_display = ("provider", "title", "verification_ref", "verified", "year")


admin.site.register([SLA, Incident, FraudSignal])
