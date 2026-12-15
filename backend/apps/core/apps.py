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

        from django.conf import settings

        if settings.METRICS_ENABLED:  # task time per queue, written to Redis (telemetry.py)
            from .telemetry import connect_celery_signals

            connect_celery_signals()
