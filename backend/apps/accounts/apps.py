from django.apps import AppConfig
from django.core import checks


def check_mfa_key(app_configs=None, **kwargs):
    """Fail closed at startup: MFA on (or MFA secrets stored) without MFA_ENCRYPTION_KEY."""
    from . import mfa

    problem = mfa.key_problem()
    return [checks.Error(problem, id="accounts.E001")] if problem else []


class AccountsConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.accounts"
    verbose_name = "Accounts & Identity"

    def ready(self):
        from . import signals  # noqa: F401

        checks.register(check_mfa_key, checks.Tags.security, deploy=False)
