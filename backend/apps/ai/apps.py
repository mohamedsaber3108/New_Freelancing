from django.apps import AppConfig


class AIConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.ai"
    label = "ai"
    verbose_name = "AI Layer"

    def ready(self) -> None:
        # Importing these registers every Dalel engine and the daily digest engine on the
        # engine runtime (queue `ai` / `bulk`).
        from .dalel import batch, runtime  # noqa: F401

        runtime.register_all()
