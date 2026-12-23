"""
Score the Dalel engines on their eval sets.

  manage.py ai_evals                      every engine, deterministic baseline, all cases
  manage.py ai_evals --engine moderation.screen --sample 10
  manage.py ai_evals --live               run the configured model (needs a key and pricing)
  manage.py ai_evals --write              store the baseline scores in evals/scores.json

Run it against a throw-away database (the brief evals add a small skill list). Exit code 1 when
an engine scores below the floor recorded in scores.json.
"""

from __future__ import annotations

import json
from datetime import date

from django.core.management.base import BaseCommand

from apps.ai import routing
from apps.ai.dashboard import SCORES, eval_scores
from apps.ai.evals import score


class Command(BaseCommand):
    help = "Score the Dalel engines on their eval sets."

    def add_arguments(self, parser):
        parser.add_argument("--engine", action="append", help="engine name (repeatable)")
        parser.add_argument("--sample", type=int, default=None, help="cases per engine")
        parser.add_argument("--live", action="store_true", help="use the configured model")
        parser.add_argument("--write", action="store_true", help="write evals/scores.json")
        parser.add_argument(
            "--against",
            help="scores.json of the version to compare with (for example the one on main): "
            "an engine may not score more than 1 point under it (Spec 05 requirement 3.2)",
        )

    def handle(self, *args, **opts):
        floors = {e["engine"]: e["floor"] for e in eval_scores()}
        previous = score.load_scores(opts["against"]) if opts.get("against") else {}
        results, bad = [], False
        for engine in opts["engine"] or routing.ENGINE_NAMES:
            r = score.evaluate(engine, sample=opts["sample"], live=opts["live"])
            results.append(r)
            s = "-" if r["score"] is None else f"{r['score']:.0%}"
            self.stdout.write(f"{engine:20} {r['passed']:3}/{r['cases']:3}  {s}")
            for f in r["failures"][:5]:
                self.stdout.write(f"    fail {f['id']}: {f['failed']}")
            if r["score"] is not None and engine in floors and r["score"] < floors[engine]:
                bad = True
                self.stdout.write(
                    self.style.ERROR(f"    below the recorded floor {floors[engine]:.0%}")
                )
            if engine in previous and not score.passes_gate(r["score"], previous[engine]):
                bad = True
                self.stdout.write(
                    self.style.ERROR(
                        f"    more than 1 point under the compared version ({previous[engine]:.1%})"
                    )
                )
        if opts["write"] and not opts["live"] and not opts["sample"] and not opts["engine"]:
            data = {
                "generated": date.today().isoformat(),
                "note": "Baseline = deterministic answers, no model. floor = the score the "
                "baseline must not fall under in CI. A model must reach the engine's "
                "eval_threshold.",
                "engines": [
                    {
                        "engine": r["engine"],
                        "cases": r["cases"],
                        "arabic_cases": score.arabic_cases(r["engine"]),
                        "baseline_score": r["score"],
                        "floor": r["score"],
                    }
                    for r in results
                ],
            }
            SCORES.write_text(
                json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
            )
            self.stdout.write(f"wrote {SCORES}")
        if bad:
            raise SystemExit(1)
