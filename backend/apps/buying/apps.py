from django.apps import AppConfig


class BuyingConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.buying"
    label = "buying"
    verbose_name = "Buying paths: estimates, consultations, squads"

    def ready(self) -> None:
        from . import engines  # noqa: F401  (registers the engines)
