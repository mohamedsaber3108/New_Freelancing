"""Print the slowest queries by total time (weekly job, spec 13 task 7).

    python manage.py pg_slow_report --limit 20
"""

from django.core.management.base import BaseCommand

from apps.core.pgstats import slow_query_report


class Command(BaseCommand):
    help = "Top queries by total execution time from pg_stat_statements."

    def add_arguments(self, parser):
        parser.add_argument("--limit", type=int, default=20)

    def handle(self, *args, **opts):
        rows = slow_query_report(opts["limit"])
        if rows is None:
            self.stdout.write("pg_stat_statements is not available on this database.")
            return
        for r in rows:
            self.stdout.write(
                f"{r['total_ms']:>12.1f} ms total  {r['calls']:>8} calls  "
                f"{r['mean_ms']:>8.2f} ms mean  {r['query']}"
            )
