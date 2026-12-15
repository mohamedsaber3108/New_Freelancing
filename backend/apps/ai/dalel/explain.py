"""route.explain, scope.blueprint, match.explain. Baselines: router, blueprint and matching."""

from __future__ import annotations

import json

from apps.discovery import extraction, router
from apps.discovery.blueprint import build_blueprint, matches_for

from ..schema import Enum, Int, List, Obj, Str
from .base import define, no_new_numbers


def _brief_with_intent(brief: dict) -> dict:
    brief = dict(brief or {})
    if "_intent" not in brief:
        brief["_intent"] = extraction.classify_intent(
            brief.get("goal", "") or brief.get("scope", "")
        )
    return brief


def _brief_line(brief: dict) -> str:
    keep = (
        "goal",
        "skills",
        "industry",
        "budgetMin",
        "budgetMax",
        "currency",
        "timeline",
        "priority",
    )
    return json.dumps({k: brief.get(k) for k in keep}, ensure_ascii=False)


# ── route.explain ──────────────────────────────────────────────────────────────
ROUTE_SCHEMA = Obj(
    {
        "routes": List(
            Obj({"route": Str(max_len=40), "why": Str(max_len=600), "tradeoff": Str(max_len=400)}),
            max_items=8,
        ),
        "summary": Str(max_len=600),
    }
)


def _route_baseline(payload: dict, actor) -> dict:
    options = router.route(_brief_with_intent(payload.get("brief")))
    return {
        "routes": [
            {
                "route": o["id"],
                "title": o["title"],
                "recommended": o["recommended"],
                "why": ". ".join(o["why"][:2]),
                "tradeoff": (o["tradeoffs"] or [""])[0],
            }
            for o in options
        ],
        "summary": next(
            (
                f"Recommended path: {o['title']}. {o['bestWhen']}"
                for o in options
                if o["recommended"]
            ),
            "",
        ),
    }


def _route_message(payload, baseline) -> str:
    return (
        f"<brief>\n{_brief_line(payload.get('brief') or {})}\n</brief>\n<routes>\n"
        + json.dumps(baseline["routes"], ensure_ascii=False)
        + "\n</routes>"
    )


def _route_check(payload, baseline):
    ids = {r["route"] for r in baseline["routes"]}
    source = _route_message(payload, baseline)

    def check(ai):
        if not {r["route"] for r in ai["routes"]} <= ids:
            raise ValueError("answer names a route the router did not return")
        no_new_numbers(source, ai["summary"], *[r["why"] + r["tradeoff"] for r in ai["routes"]])

    return check


def _route_merge(payload, baseline, ai):
    by_id = {r["route"]: r for r in ai["routes"]}
    routes = []
    for r in baseline["routes"]:
        mine = by_id.get(r["route"])
        routes.append({**r, "why": mine["why"], "tradeoff": mine["tradeoff"]} if mine else r)
    return {"routes": routes, "summary": ai["summary"] or baseline["summary"]}


ROUTE = define(
    name="route.explain",
    schema=ROUTE_SCHEMA,
    baseline=_route_baseline,
    user_message=_route_message,
    merge=_route_merge,
    check=_route_check,
)


# ── scope.blueprint ────────────────────────────────────────────────────────────
BLUEPRINT_SCHEMA = Obj(
    {
        "deliverables": List(
            Obj({"title": Str(max_len=200), "description": Str(max_len=500)}), max_items=15
        ),
        "milestones": List(
            Obj(
                {
                    "title": Str(max_len=200),
                    "deliverables": List(Str(max_len=200), max_items=8),
                    "acceptance_criteria": List(Str(max_len=300), max_items=6),
                    "estimated_days": Int(minimum=1, maximum=365),
                }
            ),
            min_items=2,
            max_items=6,
        ),
        "roles": List(
            Obj(
                {
                    "role": Str(max_len=80),
                    "skills": List(Str(max_len=80), max_items=8),
                    "effort": Enum("low", "medium", "high"),
                }
            ),
            max_items=8,
        ),
        "risks": List(Obj({"risk": Str(max_len=300), "mitigation": Str(max_len=300)}), max_items=8),
        "scope_vs_budget": Enum("fits", "tight", "over", "unknown"),
        "notes": Str(max_len=600),
    }
)


def _split_payout(n: int) -> list[int]:
    base = 100 // n
    shares = [base] * n
    shares[-1] += 100 - base * n
    return shares


def _blueprint_merge(payload, baseline, ai):
    out = dict(baseline)  # id, title, budget, teamSize, outOfScope stay as the baseline made them
    out["deliverables"] = [d["title"] for d in ai["deliverables"]] or baseline["deliverables"]
    shares = _split_payout(len(ai["milestones"]))
    out["milestones"] = [
        {
            "id": f"ai-{i + 1}",
            "name": m["title"],
            "weeks": max(1, round(m["estimated_days"] / 7)),
            "deliverables": m["deliverables"],
            "payoutPct": shares[i],
            "acceptance": "; ".join(m["acceptance_criteria"]),
        }
        for i, m in enumerate(ai["milestones"])
    ]
    out["weeks"] = sum(m["weeks"] for m in out["milestones"])
    if ai["roles"]:
        out["roles"] = [
            {
                "role": r["role"],
                "allocation": {"high": "full-time"}.get(r["effort"], "part-time"),
                "seniority": "mid",
                "skills": r["skills"],
            }
            for r in ai["roles"]
        ]
    if ai["risks"]:
        out["risks"] = [
            {"risk": r["risk"], "severity": "medium", "mitigation": r["mitigation"]}
            for r in ai["risks"]
        ]
    out["scopeVsBudget"] = ai["scope_vs_budget"]
    out["aiNotes"] = ai["notes"]
    return out


def _blueprint_message(payload, baseline) -> str:
    keep = ("title", "scope", "deliverables", "roles", "milestones", "budget", "risks")
    return (
        f"<brief>\n{_brief_line(payload.get('brief') or {})}\n</brief>\n"
        f"<route>{payload.get('path', 'team')}</route>\n<blueprint>\n"
        + json.dumps({k: baseline[k] for k in keep}, ensure_ascii=False)
        + "\n</blueprint>"
    )


BLUEPRINT = define(
    name="scope.blueprint",
    schema=BLUEPRINT_SCHEMA,
    baseline=lambda payload, actor: build_blueprint(
        payload.get("brief") or {}, payload.get("path", "team")
    ),
    user_message=_blueprint_message,
    merge=_blueprint_merge,
)


# ── match.explain (one gateway call per shortlisted candidate) ─────────────────
MATCH_SCHEMA = Obj({"why": Str(max_len=600), "watch_out": Str(max_len=400)})
SHORTLIST = 5


def _match_one(c: dict) -> dict:
    reasons = [r for r in c.get("why", []) if r][:2]
    why = " ".join(r if r.endswith(".") else r + "." for r in reasons)
    note = (c.get("risk") or {}).get(
        "note"
    ) or "Confirm scope, price and start date in the interview."
    return {
        "id": c["id"],
        "name": c.get("name", ""),
        "why": why or "Appears in your shortlist.",
        "watch_out": note,
    }


def _match_baseline(payload: dict, actor) -> dict:
    cands = payload.get("_candidates")  # only the eval runner sets this; the API rejects "_" keys
    if cands is None:
        cands = matches_for(payload.get("brief") or {}, payload.get("path", "talent"))
    cands = cands[:SHORTLIST]
    return {"items": [{**_match_one(c), "_facts": c} for c in cands]}


def _match_units(payload, baseline):
    return [({"brief": payload.get("brief") or {}}, item) for item in baseline["items"]]


def _match_message(unit_payload, item) -> str:
    c = item["_facts"]
    facts = {
        "reasons": c.get("why"),
        "evidence": c.get("evidence"),
        "availability": c.get("availability"),
        "budgetFit": c.get("budgetFit"),
        "risk": c.get("risk"),
        "rating": c.get("rating"),
        "reviewCount": c.get("reviewCount"),
    }
    return (
        f"<brief>\n{_brief_line(unit_payload['brief'])}\n</brief>\n<match>\n"
        + json.dumps(facts, ensure_ascii=False, default=str)
        + "\n</match>"
    )


def _match_check(unit_payload, item):
    source = _match_message(unit_payload, item)
    return lambda ai: no_new_numbers(source, ai["why"], ai["watch_out"])


def _match_merge(unit_payload, item, ai):
    return {**item, "why": ai["why"], "watch_out": ai["watch_out"]}


MATCH = define(
    name="match.explain",
    schema=MATCH_SCHEMA,
    baseline=_match_baseline,
    user_message=_match_message,
    merge=_match_merge,
    check=_match_check,
    units=_match_units,
    assemble=lambda baseline, views: {"items": views},
    interactive=False,
)
