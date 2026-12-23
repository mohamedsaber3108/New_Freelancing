"""Print impressions, clicks, shortlists and hires for exploration slots against the rest."""

import json
from datetime import date, timedelta

from django.core.management.base import BaseCommand

from apps.search import metrics


class Command(BaseCommand):
    help = "Exploration-slot metrics for talent search (default: the last 7 days)."

    def add_arguments(self, parser):
        parser.add_argument("--days", type=int, default=7)

    def handle(self, *args, **opts):
        end = date.today()
        start = end - timedelta(days=max(1, opts["days"]) - 1)
        self.stdout.write(json.dumps(metrics.exploration_report(start, end), indent=2))
