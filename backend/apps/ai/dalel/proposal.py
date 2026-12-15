"""proposal.draft. Baseline: `apps.ai.proposal.build_proposal` (analysis, price band, letter)."""

from __future__ import annotations

import json

from ..schema import List, Num, Obj, Str
from .base import define, no_new_numbers

SCHEMA = Obj(
    {
        "cover": Str(max_len=1800),
        "approach": List(Str(max_len=300), max_items=6),
        "milestones": List(
            Obj(
                {
                    "title": Str(max_len=200),
                    "deliverable": Str(max_len=300),
                    "days": Num(minimum=0, maximum=365),
                    "price": Num(minimum=0),
                }
            ),
            max_items=6,
        ),
        "total_price": Num(minimum=0),
        "currency": Str(max_len=8),
        "price_note": Str(nullable=True, max_len=400),
        "questions": List(Str(max_len=300), max_items=3),
        "relevant_work_ids": List(Str(max_len=64), max_items=10),
    }
)


def _baseline(payload: dict, actor) -> dict:
    from ..proposal import build_proposal

    return build_proposal(actor, str(payload["project"]), str(payload.get("clientName", "")))


def _message(payload, baseline) -> str:
    fit, plan = baseline["fit"], baseline["plan"]
    return (
        f"<client_request>\n{payload['project']}\n</client_request>\n<provider_profile>\n"
        + json.dumps(
            {
                "matched_skills": fit["matchedSkills"],
                "skill_gaps": fit["skillGaps"],
                "verified_skills": fit["verifiedSkills"],
                "price_band": plan["price"],
                "milestones": plan["milestones"],
            },
            ensure_ascii=False,
        )
        + "\n</provider_profile>\n<deterministic_draft>\n"
        + baseline["proposal"]
        + "\n</deterministic_draft>"
    )


def _check(payload, baseline):
    price = baseline["plan"]["price"]
    lo, hi = price.get("min"), price.get("max")
    source = f"{payload['project']} {baseline['proposal']}"

    def check(ai):
        # The draft letter has no price. A price is only accepted inside the freelancer's own band.
        if lo is None or hi is None:
            if ai["total_price"]:
                raise ValueError("answer names a price but the freelancer has no price band")
        elif ai["total_price"] and not lo <= ai["total_price"] <= hi:
            raise ValueError("answer price is outside the freelancer's band")
        no_new_numbers(source, ai["cover"], *ai["approach"], *ai["questions"])

    return check


def _merge(payload, baseline, ai):
    """Only the letter changes. Fit, price band and milestones stay the deterministic ones."""
    lines = [ai["cover"]]
    if ai["approach"]:
        lines.append("\n".join(f"- {a}" for a in ai["approach"]))
    if ai["questions"]:
        lines.append("\n".join(ai["questions"]))
    out = dict(baseline)
    out["proposal"] = "\n\n".join(lines)
    return out


PROPOSAL = define(
    name="proposal.draft",
    schema=SCHEMA,
    baseline=_baseline,
    user_message=_message,
    merge=_merge,
    check=_check,
)
