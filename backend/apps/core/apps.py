from django.apps import AppConfig


class CoreConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.core"
    verbose_name = "Core"

    def ready(self):
        # Register the concrete authorization rules with the Policy Decision Engine.
        from . import policy_rules  # noqa: F401
        from .catalog_cache import connect_signals

        connect_signals()  # a catalog save clears the public list cache
