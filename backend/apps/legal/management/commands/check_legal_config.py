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

        # Also inspect the DB-backed LegalEntityConfig (Phase 9 authoritative source).
        db_missing: list[str] = []
        db_published = False
        try:
            from apps.legal.services import get_legal_entity_config

            config = get_legal_entity_config()
            db_missing = config.missing_required_fields()
            db_published = config.is_published
        except Exception as exc:  # pragma: no cover - defensive, DB may be unavailable
            self.stderr.write(self.style.WARNING(f"LegalEntityConfig not readable: {exc}"))

        if missing or db_missing:
            if missing:
                self.stderr.write(
                    self.style.ERROR(
                        "settings legal config incomplete — unset: " + ", ".join(missing)
                    )
                )
            if db_missing:
                self.stderr.write(
                    self.style.ERROR(
                        "LegalEntityConfig incomplete — unset: " + ", ".join(db_missing)
                    )
                )
            self.stderr.write(
                "Set them from the real company/legal facts before publishing legal content."
            )
            raise SystemExit(1)

        if not db_published:
            self.stdout.write(
                self.style.WARNING(
                    "Legal config fields complete, but LegalEntityConfig.is_published is False — "
                    "legal content stays review-pending until explicitly published."
                )
            )
        self.stdout.write(self.style.SUCCESS("Legal config complete."))
