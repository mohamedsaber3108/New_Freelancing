from django.apps import AppConfig


class EngineConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.engine"
    label = "engine"
    verbose_name = "Engine runtime"

    def ready(self) -> None:
        # Importing these modules registers the built-in engines and the FSM audit hooks.
        from apps.finance import engines  # noqa: F401

        from . import builtin, fsm  # noqa: F401

        fsm.connect_all()
