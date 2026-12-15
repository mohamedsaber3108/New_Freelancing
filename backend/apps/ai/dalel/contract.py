"""
contract.draft: SELECT clauses from the approved library and fill their variables from the
accepted proposal. The engine writes no legal language: the output holds clause codes and
variable values only, and anything it cannot place goes to `needs_human_review`.

The shipped library (contract_library.json) is a scaffold with `approved: false` and no clause
text; the view says so (`library_approved`). meeting.recap is not built yet (it waits for the
video spec), so `from_recap` is only filled when a recap text is passed in.

Payload: {"proposal": {scope, milestones: [{title, days, price}], total_price, currency,
          start_date, revisions}, "recap": str | None}
"""

from __future__ import annotations

import json
import re
from functools import lru_cache
from pathlib import Path

from ..schema import List, Map, Obj, Str
from .base import define, no_new_numbers

_LIB = Path(__file__).with_name("contract_library.json")

SCHEMA = Obj(
    {
        "clauses": List(Obj({"code": Str(max_len=40), "variables": Map()}), max_items=20),
        "from_recap": List(Str(max_len=300), max_items=10),
        "needs_human_review": List(Str(max_len=300), max_items=10),
    }
)


@lru_cache(maxsize=1)
def library() -> dict:
    return json.loads(_LIB.read_text(encoding="utf-8"))


def _variables(proposal: dict) -> dict:
    ms = proposal.get("milestones") or []
    cur = str(proposal.get("currency") or "")
    vals = {
        "scope_summary": str(proposal.get("scope") or ""),
        "total_price": (
            "" if proposal.get("total_price") in (None, "") else str(proposal["total_price"])
        ),
        "currency": cur,
        "milestone_count": str(len(ms)) if ms else "",
        "milestone_list": "; ".join(
            f"{i + 1}) {m.get('title', '')} - {m.get('price', '')} {cur}".strip()
            for i, m in enumerate(ms)
        ),
        "start_date": str(proposal.get("start_date") or ""),
        "revisions": str(proposal.get("revisions") or ""),
    }
    return {k: v for k, v in vals.items() if v}


_NDA = re.compile(r"\bnda\b|confidential|سري|سرية")


def _baseline(payload: dict, actor) -> dict:
    lib, proposal = library(), payload.get("proposal") or {}
    values, recap = _variables(proposal), str(payload.get("recap") or "")
    text = f"{proposal.get('scope', '')} {recap}".lower()
    clauses, review = [], []
    for c in lib["clauses"]:
        wanted = (
            c["required"]
            or (c["code"] == "REVISIONS" and values.get("revisions"))
            or (c["code"] == "CONFIDENTIALITY" and _NDA.search(text))
        )
        if not wanted:
            continue
        filled = {v: values[v] for v in c["variables"] if v in values}
        for v in c["variables"]:
            if v not in values:
                review.append(f"{c['code']}: no value for {v} in the accepted proposal")
        clauses.append(
            {
                "code": c["code"],
                "title_en": c["title_en"],
                "title_ar": c["title_ar"],
                "variables": filled,
            }
        )
    return {
        "clauses": clauses,
        "from_recap": [],
        "needs_human_review": review,
        "library_version": lib["version"],
        "library_approved": bool(lib["approved"]),
    }


def _message(payload, baseline) -> str:
    lib = [
        {
            "code": c["code"],
            "title": c["title_en"],
            "variables": c["variables"],
            "required": c["required"],
        }
        for c in library()["clauses"]
    ]
    return (
        "<library>\n"
        + json.dumps(lib, ensure_ascii=False)
        + "\n</library>\n<accepted_proposal>\n"
        + json.dumps(payload.get("proposal") or {}, ensure_ascii=False, default=str)
        + "\n</accepted_proposal>\n<meeting_recap>\n"
        + str(payload.get("recap") or "")
        + "\n</meeting_recap>"
    )


def _check(payload, baseline):
    by_code = {c["code"]: c for c in library()["clauses"]}
    # Derived values (clause count, "1) Design - 500 USD") come from the baseline, which built
    # them from the proposal, so they count as part of the source.
    source = _message(payload, baseline) + json.dumps(baseline["clauses"], ensure_ascii=False)

    def check(ai):
        for c in ai["clauses"]:
            lib = by_code.get(c["code"])
            if lib is None:
                raise ValueError(f"clause {c['code']} is not in the approved library")
            if not set(c["variables"]) <= set(lib["variables"]):
                raise ValueError(f"clause {c['code']} has variables the library does not define")
            no_new_numbers(source, *c["variables"].values())
        if not {c["code"] for c in ai["clauses"]} >= {
            k for k, v in by_code.items() if v["required"]
        }:
            raise ValueError("answer leaves out a required clause")

    return check


def _merge(payload, baseline, ai):
    by_code = {c["code"]: c for c in library()["clauses"]}
    clauses = [
        {
            "code": c["code"],
            "title_en": by_code[c["code"]]["title_en"],
            "title_ar": by_code[c["code"]]["title_ar"],
            "variables": c["variables"],
        }
        for c in ai["clauses"]
    ]
    return {
        **baseline,
        "clauses": clauses,
        "from_recap": ai["from_recap"],
        "needs_human_review": sorted(
            set(baseline["needs_human_review"]) | set(ai["needs_human_review"])
        ),
    }


CONTRACT = define(
    name="contract.draft",
    schema=SCHEMA,
    baseline=_baseline,
    user_message=_message,
    merge=_merge,
    check=_check,
    confident=lambda payload, baseline: not payload.get("recap"),
)
