import logging

from django.apps import AppConfig
from django.conf import settings
from django.core import checks

logger = logging.getLogger("usam.staffapi")


def check_staff_mfa_off(app_configs=None, **kwargs):
    """Warn at startup while staff MFA is not enforced. It stays off by default: the owner turns
    `STAFF_MFA_REQUIRED` on once every staff user has enrolled (see /admin/staff-mfa)."""
    if settings.STAFF_MFA_REQUIRED:
        return []
    return [
        checks.Warning(
            "STAFF_MFA_REQUIRED is off: staff sign in without a second factor.",
            hint="Enrol every staff user (admin page 'Staff MFA'), then set STAFF_MFA_REQUIRED=true.",
            id="staffapi.W001",
        )
    ]


class StaffApiConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.staffapi"
    label = "staffapi"
    verbose_name = "Staff API"

    def ready(self):
        checks.register(check_staff_mfa_off, checks.Tags.security, deploy=False)
        # System checks do not run under gunicorn, so say it in the log as well.
        if not settings.STAFF_MFA_REQUIRED:
            logger.warning("STAFF_MFA_REQUIRED is off: staff sign in without a second factor.")
