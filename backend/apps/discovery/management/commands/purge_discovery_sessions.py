"""Delete unclaimed anonymous discovery sessions past DISCOVERY_ANON_RETENTION_HOURS."""

from django.core.management.base import BaseCommand

from apps.discovery.anon import purge_expired


class Command(BaseCommand):
    help = __doc__

    def handle(self, *args, **options):
        total = 0
        while True:
            n = purge_expired()
            total += n
            if n == 0:
                break
        self.stdout.write(f"purged {total} rows")
