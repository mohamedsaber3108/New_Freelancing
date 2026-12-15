"""
vetting.score (internal, Spec 09 task 6). Baseline: the rubric keyword score from
apps.trust.vetting.baseline_score (no model). When staff switch the engine on, the model scores the
same rubric as a second opinion. Either way staff decide; this never passes or fails anyone.

Payload: {role, rubric: [{id, text, text_ar, groups}], answers: {id: text}}
"""

from __future__ import annotations

import json

from ..schema import Int, List, Num, Obj, Str
from .base import define

SCHEMA = Obj(
    {
        "items": List(
            Obj(
                {
                    "rubric_id": Str(max_len=64),
                    "score": Int(minimum=0, maximum=4),
                    "justification": Str(max_len=500),
                }
            ),
            max_items=20,
        ),
        "total": Num(minimum=0, maximum=100),
        "concerns": List(Str(max_len=500), max_items=10),
    }
)


def _baseline(payload: dict, actor) -> dict:
    from apps.trust.vetting import baseline_score

    return baseline_score(payload.get("rubric", []), payload.get("answers", {}))


def _message(payload, baseline) -> str:
    rubric = [{"id": r["id"], "question": r["text"]} for r in payload.get("rubric", [])]
    body = {
        "role": payload.get("role", "general"),
        "rubric": rubric,
        "answers": payload.get("answers", {}),
    }
    return "<interview>\n" + json.dumps(body, ensure_ascii=False) + "\n</interview>"


def _check(payload, baseline):
    known = {r["id"] for r in payload.get("rubric", [])}

    def check(ai):
        if {i["rubric_id"] for i in ai["items"]} - known:
            raise ValueError("answer scores rubric items that were not asked")

    return check


def _merge(payload, baseline, ai):
    return {**ai, "source": "ai"}


VETTING = define(
    name="vetting.score",
    schema=SCHEMA,
    baseline=_baseline,
    user_message=_message,
    merge=_merge,
    check=_check,
    audience="internal",
    interactive=False,
)
