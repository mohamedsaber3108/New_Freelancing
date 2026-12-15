from django.apps import AppConfig


class FilesConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.files"
    label = "files"
    verbose_name = "Files"

    def ready(self) -> None:
        from . import engines  # noqa: F401  (registers files.scan)
