from django.apps import AppConfig


class StaffApiConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.staffapi"
    label = "staffapi"
    verbose_name = "Staff read-only API"
