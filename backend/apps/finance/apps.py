from django.apps import AppConfig


class FinanceConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.finance"
    verbose_name = "Finance & Commerce"

    def ready(self):
        from . import maker_checker

        maker_checker.register()
