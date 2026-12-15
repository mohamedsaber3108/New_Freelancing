from django.apps import AppConfig


class GrowthConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.growth"
    label = "growth"
    verbose_name = "Growth, SEO and analytics"

    def ready(self) -> None:
        # Importing the module registers the growth engines; then wire their event subscriptions.
        from . import engines

        engines.connect_subscriptions()
