from django.urls import path

from .views import AIMessagesView, AIProposalDraftView, AIReplyView, AISuggestionsView

urlpatterns = [
    path("ai/messages", AIMessagesView.as_view(), name="ai-messages"),
    path("ai/suggestions", AISuggestionsView.as_view(), name="ai-suggestions"),
    path("ai/reply", AIReplyView.as_view(), name="ai-reply"),
    path("ai/proposal-draft", AIProposalDraftView.as_view(), name="ai-proposal-draft"),
]
