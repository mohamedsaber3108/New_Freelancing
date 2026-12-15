from django.core.management.base import BaseCommand, CommandError

from apps.search import indexer


class Command(BaseCommand):
    help = "Rebuild the search index in batches of 500 (all kinds, or one with --kind)."

    def add_arguments(self, parser):
        parser.add_argument("--kind", choices=indexer.KINDS, default=None)
        parser.add_argument("--batch-size", type=int, default=indexer.BATCH)

    def handle(self, *args, **opts):
        if opts["batch_size"] < 1:
            raise CommandError("--batch-size must be at least 1")
        totals = indexer.reindex(opts["kind"], opts["batch_size"])
        self.stdout.write(self.style.SUCCESS(f"reindex done: {totals}"))
