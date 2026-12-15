"""Exit non-zero when the public TLS certificate expires in fewer than N days (default 14).

    python manage.py check_tls_expiry                 # host from PUBLIC_DOMAIN setting/env
    python manage.py check_tls_expiry example.org --min-days 14
"""

from __future__ import annotations

import ssl

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError

from apps.core.tls import DEFAULT_MIN_DAYS, days_until_expiry


class Command(BaseCommand):
    help = "Check the TLS certificate end date of the public domain; fails if it is near expiry."

    def add_arguments(self, parser):
        parser.add_argument("host", nargs="?", default=None)
        parser.add_argument("--port", type=int, default=443)
        parser.add_argument("--min-days", type=int, default=DEFAULT_MIN_DAYS)

    def handle(self, *args, **opts):
        host = opts["host"] or getattr(settings, "PUBLIC_DOMAIN", "")
        if not host:
            raise CommandError("No host given and PUBLIC_DOMAIN is not set.")
        try:
            days = days_until_expiry(host, opts["port"])
        except (OSError, ssl.SSLError) as exc:  # includes timeouts, DNS and verify failures
            raise CommandError(f"TLS check failed for {host}:{opts['port']}: {exc}") from exc
        if days < opts["min_days"]:
            raise CommandError(
                f"TLS certificate for {host} expires in {days:.1f} days "
                f"(minimum {opts['min_days']})."
            )
        self.stdout.write(f"OK: {host} certificate valid for {days:.1f} more days.")
