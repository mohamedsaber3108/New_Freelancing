from django.apps import AppConfig


class RealtimeConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.realtime"
    label = "realtime"
    verbose_name = "Real-time"

    def ready(self) -> None:
        from . import engines  # noqa: F401  (registers realtime.push)
