"""Eval sets of the Dalel engines (Spec 05 task 7, req 3.1: at least 50 cases each).

Checks the size, the language mix and the CI score floor.

CI scores the deterministic baseline of every case (no network). The floor in
apps/ai/evals/scores.json is what the baseline reached when it was recorded; a regression in
any baseline fails here. Refresh it with `manage.py ai_evals --write` on purpose, never to hide
a drop.
"""

import pytest

from apps.ai import routing
from apps.ai.dashboard import eval_scores
from apps.ai.evals import score

pytestmark = [pytest.mark.django_db, pytest.mark.integration]

MIN_CASES = 50


@pytest.mark.parametrize("engine", routing.ENGINE_NAMES)
def test_eval_set_is_big_enough_and_has_arabic(engine):
    cases = score.load_cases(engine)
    assert len(cases) >= MIN_CASES, f"{engine}: only {len(cases)} cases"
    ids = [c["id"] for c in cases]
    assert len(ids) == len(set(ids)), "duplicate case ids"
    assert score.arabic_cases(engine) >= 5, f"{engine}: fewer than 5 Arabic cases"
    assert all(c["checks"] for c in cases), "a case without checks always passes"


@pytest.mark.parametrize("engine", routing.ENGINE_NAMES)
def test_baseline_does_not_fall_below_recorded_floor(engine):
    floors = {e["engine"]: e["floor"] for e in eval_scores()}
    assert engine in floors, "run manage.py ai_evals --write"
    result = score.evaluate(engine)
    assert result["score"] is not None
    assert result["score"] >= floors[engine], result["failures"][:3]


def test_ci_sample_of_ten_is_stable():
    a = score.evaluate("moderation.screen", sample=10)
    b = score.evaluate("moderation.screen", sample=10)
    assert a["cases"] == 10 and a == b
