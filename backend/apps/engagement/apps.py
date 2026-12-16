from django.apps import AppConfig


class EngagementConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.engagement"
    verbose_name = "Commercial & Delivery"

    def ready(self) -> None:
        from . import engines  # noqa: F401  (registers the engagement.* engines)
