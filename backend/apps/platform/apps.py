from django.apps import AppConfig


class PlatformConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.platform"
    label = "platform_shared"
    verbose_name = "Platform Shared Layer"

    def ready(self) -> None:
        from anymail.signals import tracking

        from . import notify  # noqa: F401  (registers notify.* engines)

        tracking.connect(notify.on_email_event, dispatch_uid="usam.notify.email_events")
