from django.contrib import admin

from .models import (
    SLA,
    Acceptance,
    Attempt,
    DisputeDecision,
    DisputeEvidence,
    DisputeProposal,
    FraudSignal,
    Incident,
    OutcomeVerification,
    ProofOfWork,
    ProviderBadge,
    QAReview,
    Question,
    ReputationSnapshot,
    Review,
    RiskProfile,
    SkillTest,
    VerificationDecision,
    VettingCase,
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


admin.site.register([SLA, Incident])


@admin.register(FraudSignal)
class FraudSignalAdmin(admin.ModelAdmin):
    list_display = ("signal", "subject_id", "weight", "review_status", "created_at")
    list_filter = ("signal", "review_status")
    readonly_fields = ("reviewed_by", "reviewed_at", "review_reason")


# ── Spec 09: skill tests are authored here ────────────────────────────────────────
class QuestionInline(admin.StackedInline):
    model = Question
    extra = 1
    fields = ("type", "body", "body_ar", "options", "answer_key", "points")
    help_text = (
        'Multiple choice: options = [{"id": "a", "text": "...", "text_ar": "..."}], '
        'answer_key = ["a"] (several ids when more than one option is correct). '
        'Short answer: options = [], answer_key = ["accepted answer", ...].'
    )


@admin.register(SkillTest)
class SkillTestAdmin(admin.ModelAdmin):
    list_display = (
        "title",
        "skill",
        "version",
        "duration_min",
        "pass_mark",
        "is_active",
        "is_example",
    )
    list_filter = ("is_active", "is_example")
    search_fields = ("title", "skill__name")
    inlines = [QuestionInline]


@admin.register(Attempt)
class AttemptAdmin(admin.ModelAdmin):
    """Results are private: staff read them, nobody edits them."""

    list_display = ("test", "user", "status", "score", "started_at", "submitted_at")
    list_filter = ("status",)

    def has_change_permission(self, request, obj=None):
        return False

    def has_add_permission(self, request):
        return False


@admin.register(ProviderBadge)
class ProviderBadgeAdmin(admin.ModelAdmin):
    list_display = ("provider", "kind", "skill", "awarded_at", "revoked_at")
    list_filter = ("kind",)


@admin.register(VettingCase)
class VettingCaseAdmin(admin.ModelAdmin):
    list_display = ("provider", "role", "stage", "created_at")
    list_filter = ("stage",)
    readonly_fields = ("stage", "decided_by", "decision_note")


@admin.register(RiskProfile)
class RiskProfileAdmin(admin.ModelAdmin):
    list_display = ("user", "score", "band", "payout_hold", "computed_at")
    list_filter = ("band", "payout_hold")
    readonly_fields = ("score", "band", "payout_hold", "hold_cleared_by", "hold_cleared_at")


class _ReadOnly(admin.ModelAdmin):
    """Money and decision records: written by the workflow only."""

    def has_change_permission(self, request, obj=None):
        return False

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


admin.site.register(
    [DisputeDecision, DisputeProposal, DisputeEvidence, VerificationDecision], _ReadOnly
)
