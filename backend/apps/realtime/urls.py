from django.urls import path

from .views import MissedEventsView

urlpatterns = [
    path("realtime/missed", MissedEventsView.as_view(), name="realtime-missed"),
]
