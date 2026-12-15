from django.apps import AppConfig


class TrustConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.trust"
    verbose_name = "Trust & Quality"

    def ready(self) -> None:
        from . import runtime  # noqa: F401  (registers the trust engines)
