"""
Production legal-config guard (spec 10B §43, prompt §33).

Fails (non-zero exit) when mandatory legal configuration placeholders are unresolved, so a
deployment/publication pipeline can block go-live until the real facts are configured. The list
is configurable via settings.LEGAL_REQUIRED_CONFIG; legally-optional fields are not required.

Usage:  python manage.py check_legal_config
Exit 0 = all mandatory fields set; exit 1 = missing fields (listed).
"""

from __future__ import annotations

from django.conf import settings
from django.core.management.base import BaseCommand

# Mandatory legal facts. Values come from environment/secret config; none may be a placeholder.
DEFAULT_REQUIRED = [
    "LEGAL_ENTITY_NAME",
    "REGISTERED_ADDRESS",
    "PRIVACY_CONTACT_EMAIL",
]


class Command(BaseCommand):
    help = "Fail if mandatory legal configuration placeholders are unresolved."

    def handle(self, *args, **options):
        required = getattr(settings, "LEGAL_REQUIRED_CONFIG", DEFAULT_REQUIRED)
        missing = []
        for key in required:
            value = getattr(settings, key, None) or ""
            if not str(value).strip():
                missing.append(key)
        if missing:
            self.stderr.write(
                self.style.ERROR(
                    "Legal config incomplete — these mandatory fields are unset: "
                    + ", ".join(missing)
                )
            )
            self.stderr.write(
                "Set them from the real company/legal facts before publishing legal content."
            )
            raise SystemExit(1)
        self.stdout.write(self.style.SUCCESS("Legal config complete."))
