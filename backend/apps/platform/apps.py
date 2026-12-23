from django.apps import AppConfig


class PlatformConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.platform"
    label = "platform_shared"
    verbose_name = "Platform Shared Layer"

    def ready(self) -> None:
        from anymail.signals import tracking

        from . import freelancer_alerts, freelancer_pricing, notify  # noqa: F401  (engines)

        tracking.connect(notify.on_email_event, dispatch_uid="usam.notify.email_events")

        freelancer_alerts.connect()
