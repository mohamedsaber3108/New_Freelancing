from django.conf import settings
from django.core.management.base import BaseCommand, CommandError

from apps.search import model_fetch


class Command(BaseCommand):
    help = (
        "Download the e5-small embedding model to SEARCH_EMBEDDING_MODEL_PATH (needs disk space)."
    )

    def add_arguments(self, parser):
        parser.add_argument("--path", default=getattr(settings, "SEARCH_EMBEDDING_MODEL_PATH", ""))
        parser.add_argument("--min-free-gb", type=float, default=model_fetch.MIN_FREE_GB)

    def handle(self, *args, **opts):
        try:
            path = model_fetch.fetch(opts["path"], min_free_gb=opts["min_free_gb"])
        except model_fetch.FetchRefused as err:
            raise CommandError(str(err)) from err
        self.stdout.write(self.style.SUCCESS(f"model saved to {path}"))
