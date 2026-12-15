from django.urls import path

from .views import (
    AIMessagesView,
    AIProposalDraftView,
    AIReplyView,
    AIRunCreateView,
    AIRunDetailView,
    AIRunStreamView,
    AISuggestionsView,
    StaffAIOverviewView,
    StaffDisputeSummaryView,
)

urlpatterns = [
    path("ai/messages", AIMessagesView.as_view(), name="ai-messages"),
    path("ai/suggestions", AISuggestionsView.as_view(), name="ai-suggestions"),
    path("ai/reply", AIReplyView.as_view(), name="ai-reply"),
    path("ai/proposal-draft", AIProposalDraftView.as_view(), name="ai-proposal-draft"),
    path("ai/runs", AIRunCreateView.as_view(), name="ai-run-create"),
    path("ai/runs/<uuid:run_id>", AIRunDetailView.as_view(), name="ai-run-detail"),
    path("ai/runs/<uuid:run_id>/stream", AIRunStreamView.as_view(), name="ai-run-stream"),
    path("staff/ai/overview", StaffAIOverviewView.as_view(), name="staff-ai-overview"),
    path("staff/ai/dispute-summary", StaffDisputeSummaryView.as_view(), name="staff-ai-dispute"),
]
