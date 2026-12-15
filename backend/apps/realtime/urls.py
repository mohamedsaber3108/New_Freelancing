from django.urls import path

from .call_views import (
    CallConsentView,
    CallEndView,
    CallRecordingStartView,
    CallRoomsView,
    CallRoomView,
    CallTokenView,
    LiveKitWebhookView,
)
from .views import MissedEventsView

urlpatterns = [
    path("realtime/missed", MissedEventsView.as_view(), name="realtime-missed"),
    path("calls/rooms", CallRoomsView.as_view(), name="calls-rooms"),
    path("calls/rooms/<uuid:room_id>", CallRoomView.as_view(), name="calls-room"),
    path("calls/rooms/<uuid:room_id>/token", CallTokenView.as_view(), name="calls-token"),
    path("calls/rooms/<uuid:room_id>/consent", CallConsentView.as_view(), name="calls-consent"),
    path(
        "calls/rooms/<uuid:room_id>/recording/start",
        CallRecordingStartView.as_view(),
        name="calls-recording-start",
    ),
    path("calls/rooms/<uuid:room_id>/end", CallEndView.as_view(), name="calls-end"),
    path("calls/webhook", LiveKitWebhookView.as_view(), name="calls-webhook"),
]
