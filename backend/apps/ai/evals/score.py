"""
Eval runner for the Dalel engines.

Cases live in `evals/<engine>/cases.jsonl`, one JSON object per line:

  {"id": "be-01", "tags": ["ar"], "input": {...}, "checks": [["path", "op", value], ...]}

`input` is the engine payload. Two shortcuts keep case files readable:
  "brief_text": a client sentence, turned into the deterministic brief for the payload;
  "candidate":  one match candidate for match.explain.
A case passes only when every check passes. The score of an engine is passed / cases.

By default the DETERMINISTIC baseline is scored (no network, used in CI). With live=True the
configured model runs through the gateway for every case, exactly as in production, so the same
cases score a prompt or model change (requirements 3.2: a change may not drop the score by more
than one point).

The gate of requirement 3.2 is `manage.py ai_evals --against <scores.json of the other version>`.

Ops: eq, ne, contains, not_contains, in, gte, lte, len_gte, len_lte, truthy, falsy, startswith,
     no_digits_outside (every number in the value occurs in the case input).
"""

from __future__ import annotations

import json
import random
import re
from pathlib import Path

from ..dalel import runtime  # noqa: F401 - defines the engines
from ..dalel.base import ENGINES, numbers_in

DIR = Path(__file__).resolve().parent
_MISSING = object()


GATE_TOLERANCE = 0.01  # Spec 05 requirement 3.2: a change may cost at most 1 point


def passes_gate(new: float | None, previous: float | None, tolerance: float = GATE_TOLERANCE):
    """True when `new` is at least `previous` minus one point (or there is nothing to compare)."""
    if new is None or previous is None:
        return True
    return round(new, 6) >= round(previous - tolerance, 6)


def load_scores(path) -> dict:
    """engine -> baseline_score from a scores.json file."""
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    return {e["engine"]: e["baseline_score"] for e in data.get("engines", [])}


def load_cases(engine: str) -> list[dict]:
    path = DIR / engine / "cases.jsonl"
    if not path.is_file():
        return []
    return [
        json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()
    ]


def _get(obj, path: str):
    for part in path.split("."):
        if isinstance(obj, list):
            try:
                obj = obj[int(part)]
            except (ValueError, IndexError):
                return _MISSING
        elif isinstance(obj, dict) and part in obj:
            obj = obj[part]
        else:
            return _MISSING
    return obj


def _check(view, source: str, path: str, op: str, expected) -> bool:
    got = _get(view, path)
    if got is _MISSING:
        return op == "falsy"
    if op == "eq":
        return got == expected
    if op == "ne":
        return got != expected
    if op == "contains":
        return expected in got if isinstance(got, (list, str)) else False
    if op == "not_contains":
        return expected not in got if isinstance(got, (list, str)) else True
    if op == "in":
        return got in expected
    if op == "gte":
        return got >= expected
    if op == "lte":
        return got <= expected
    if op == "len_gte":
        return len(got) >= expected
    if op == "len_lte":
        return len(got) <= expected
    if op == "truthy":
        return bool(got)
    if op == "falsy":
        return not got
    if op == "startswith":
        return isinstance(got, str) and got.startswith(expected)
    if op == "no_digits_outside":
        text = json.dumps(got, ensure_ascii=False)
        return numbers_in(text) <= numbers_in(source)
    raise ValueError(f"unknown op {op}")


def build_payload(defn, case_input: dict) -> dict:
    payload = dict(case_input)
    if "brief_text" in payload:
        from ..dalel.brief import _baseline_brief

        payload["brief"] = _baseline_brief(payload.pop("brief_text"))
    if "candidate" in payload:
        payload["_candidates"] = [payload.pop("candidate")]
    return payload


def run_case(defn, case: dict, live: bool) -> tuple[bool, list]:
    payload = build_payload(defn, case["input"])
    actor = None
    if "as_freelancer" in payload:
        from .fixtures import eval_freelancer

        payload.pop("as_freelancer")
        actor = eval_freelancer()
    view = defn.baseline(payload, actor)
    if live:
        view = runtime.refine(defn, payload, view, actor)[0]
    source = json.dumps(case["input"], ensure_ascii=False)
    failed = [c for c in case["checks"] if not _check(view, source, *c)]
    return not failed, failed


def evaluate(engine: str, sample: int | None = None, live: bool = False, seed: int = 7) -> dict:
    from .fixtures import seed_ontology

    seed_ontology()
    defn = ENGINES[engine]
    cases = load_cases(engine)
    if sample and sample < len(cases):
        cases = random.Random(seed).sample(cases, sample)  # fixed seed: the same sample every run
    failures = []
    for case in cases:
        ok, failed = run_case(defn, case, live)
        if not ok:
            failures.append({"id": case["id"], "failed": failed})
    passed = len(cases) - len(failures)
    return {
        "engine": engine,
        "cases": len(cases),
        "passed": passed,
        "score": round(passed / len(cases), 4) if cases else None,
        "failures": failures,
    }


def tags(engine: str) -> dict:
    """How many cases carry each tag (used in the report to show Arabic coverage)."""
    out: dict[str, int] = {}
    for case in load_cases(engine):
        for t in case.get("tags", []):
            out[t] = out.get(t, 0) + 1
    return out


ARABIC = re.compile(r"[\u0600-\u06FF]")


def arabic_cases(engine: str) -> int:
    return sum(
        1 for c in load_cases(engine) if ARABIC.search(json.dumps(c["input"], ensure_ascii=False))
    )
