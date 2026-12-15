from django.apps import AppConfig


class SearchConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.search"
    label = "search"
    verbose_name = "Search and matching"

    def ready(self) -> None:
        # Importing these registers the engines and connects the change signals.
        from . import engines, signals  # noqa: F401

        signals.connect_all()
