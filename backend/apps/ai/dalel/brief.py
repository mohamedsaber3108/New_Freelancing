"""brief.extract and brief.clarify. Baseline: `discovery.extraction.build_brief`."""

from __future__ import annotations

import json

from apps.discovery import extraction

from ..schema import Bool, Enum, Int, List, Num, Obj, Schema, Str
from .base import define

_BRIEF_FIELDS = {
    "goal": Str(max_len=400),
    "intent": Enum(
        "build_new",
        "fix_existing",
        "improve_existing",
        "advice_only",
        "ongoing_support",
        "hire_person",
        "unknown",
    ),
    "deliverables": List(Str(max_len=200), max_items=12),
    "skills": List(Str(max_len=80), max_items=12),
    "industry": Str(nullable=True, max_len=80),
    "budget": Obj(
        {
            "min": Num(nullable=True, minimum=0),
            "max": Num(nullable=True, minimum=0),
            "currency": Str(nullable=True, max_len=8),
            "budget_is_estimate": Bool(),
        }
    ),
    "timeline_days": Int(nullable=True, minimum=0, maximum=3650),
    "priority": Enum("speed", "quality", "cost", "balanced"),
    "constraints": List(Str(max_len=200), max_items=10),
    "assumptions": List(
        Obj({"text": Str(max_len=300), "confidence": Num(minimum=0, maximum=1)}), max_items=10
    ),
    "unknowns": List(Str(max_len=200), max_items=10),
    "clarifying_questions": List(
        Obj({"id": Str(max_len=40), "question": Str(max_len=300), "why": Str(max_len=300)}),
        max_items=3,
    ),
    "language": Enum("ar", "en", "mixed"),
    "confidence": Num(minimum=0, maximum=1),
}
EXTRACT_SCHEMA = Obj(_BRIEF_FIELDS)
CLARIFY_SCHEMA = Obj({**_BRIEF_FIELDS, "changed_fields": List(Str(max_len=60), max_items=30)})

_CURRENCIES = {"EGP", "USD", "SAR", "AED", "EUR"}


def _baseline_brief(text: str) -> dict:
    brief = extraction.build_brief(text)
    brief.pop("_intent", None)
    return brief


def _known_names(model, names: list[str], alias_model=None) -> list[str]:
    """Keep only names the skill ontology knows (so a model cannot invent skills)."""
    out: list[str] = []
    for name in names:
        row = model.objects.filter(name__iexact=name.strip()).first()
        if row is None and alias_model is not None:
            alias = alias_model.objects.select_related("skill").filter(alias__iexact=name).first()
            row = alias.skill if alias else None
        if row is not None and row.name not in out:
            out.append(row.name)
    return out


def merge_brief(baseline: dict, ai: dict) -> dict:
    """Fold a validated AI brief into the deterministic one. The baseline wins wherever it
    found a value; the AI fills gaps and supplies better questions."""
    from apps.skills.models import Industry, Skill, SkillAlias

    out = dict(baseline)
    skills = list(baseline.get("skills") or [])
    for s in _known_names(Skill, ai["skills"], SkillAlias):
        if s not in skills:
            skills.append(s)
    out["skills"] = skills[:12]
    if not baseline.get("industry") and ai.get("industry"):
        out["industry"] = (_known_names(Industry, [ai["industry"]]) or [""])[0]
    b = ai["budget"]
    if not baseline.get("budgetKnown") and (b["min"] or b["max"]):
        lo, hi = b["min"] or b["max"], b["max"] or b["min"]
        cur = (b["currency"] or "").upper()
        out.update(
            budgetMin=float(min(lo, hi)),
            budgetMax=float(max(lo, hi)),
            budgetKnown=True,
            currency=cur if cur in _CURRENCIES else baseline.get("currency", ""),
        )
        out["currencyKnown"] = bool(out["currency"])
    if not baseline.get("timeline") and ai.get("timeline_days"):
        out["timeline"] = f"{ai['timeline_days']} days"
    if ai["priority"] in ("speed", "cost") and baseline.get("priority") == "quality":
        out["priority"] = ai["priority"]
    if ai["deliverables"]:
        out["deliverables"] = ai["deliverables"]
    if ai["constraints"]:
        out["constraints"] = ai["constraints"]
    questions = [q["question"] for q in ai["clarifying_questions"] if q["question"]]
    if questions:
        out["clarifications"] = questions[:3]
    out["missing"] = [
        k
        for k, absent in (
            ("skills", not out["skills"]),
            ("budget", not out.get("budgetKnown")),
            ("timeline", not out.get("timeline")),
        )
        if absent
    ]
    out["aiAssumptions"] = [a["text"] for a in ai["assumptions"]]
    out["aiUnknowns"] = ai["unknowns"]
    return out


def _extract_message(payload, baseline) -> str:
    return (
        f"<client_text>\n{payload['text']}\n</client_text>\n\n"
        "Deterministic reading to confirm or correct (JSON):\n"
        + json.dumps(
            {
                k: baseline.get(k)
                for k in (
                    "skills",
                    "industry",
                    "budgetMin",
                    "budgetMax",
                    "currency",
                    "timeline",
                    "priority",
                )
            },
            ensure_ascii=False,
        )
    )


def _extract_confident(payload, baseline) -> bool:
    # Skills, budget and timeline all found: nothing left for a model to add.
    return not baseline.get("missing") and baseline.get("confidence", 0) >= 85


EXTRACT = define(
    name="brief.extract",
    schema=EXTRACT_SCHEMA,
    baseline=lambda payload, actor: _baseline_brief(str(payload["text"])),
    user_message=_extract_message,
    merge=lambda payload, baseline, ai: merge_brief(baseline, ai),
    confident=_extract_confident,
)


# ── brief.clarify ──────────────────────────────────────────────────────────────
def _clarify_baseline(payload: dict, actor) -> dict:
    """Read the original text plus the answers again, and keep what the brief already knew.

    A value found in the new reading replaces the old one; a value the answers did not mention
    stays as it was (an answer about the timeline must not erase a known budget).
    """
    brief = payload["brief"]
    answers = [str(a.get("answer", "")) for a in payload.get("answers", []) if isinstance(a, dict)]
    text = (str(brief.get("scope") or brief.get("goal") or "") + "\n" + "\n".join(answers)).strip()
    new = _baseline_brief(text)
    out = dict(new)
    out["skills"] = list(dict.fromkeys([*(brief.get("skills") or []), *new["skills"]]))[:12]
    for key in ("industry", "timeline"):
        out[key] = new[key] or brief.get(key) or ""
    if not new["budgetKnown"] and brief.get("budgetKnown"):
        for key in ("budgetMin", "budgetMax", "budgetKnown"):
            out[key] = brief[key]
    if not new["currencyKnown"] and brief.get("currencyKnown"):
        out["currency"], out["currencyKnown"] = brief.get("currency", ""), True
    if new["priority"] == "quality" and brief.get("priority"):
        out["priority"] = brief["priority"]
    out["missing"] = [
        k
        for k, absent in (
            ("skills", not out["skills"]),
            ("budget", not out["budgetKnown"]),
            ("timeline", not out["timeline"]),
        )
        if absent
    ]
    questions = {
        "skills": "Which skills or technologies are involved?",
        "budget": "What is your approximate budget?",
        "timeline": "What is your desired timeline?",
    }
    out["clarifications"] = [questions[k] for k in out["missing"]]
    out["changed_fields"] = sorted(
        k for k in out if k not in ("scope", "goal", "changed_fields") and out[k] != brief.get(k)
    )
    return out


def _clarify_message(payload, baseline) -> str:
    return (
        "<brief>\n"
        + json.dumps(
            {k: v for k, v in payload["brief"].items() if k != "_intent"}, ensure_ascii=False
        )
        + "\n</brief>\n"
        "<answers>\n" + json.dumps(payload.get("answers", []), ensure_ascii=False) + "\n</answers>"
    )


def _clarify_merge(payload, baseline, ai):
    changed = baseline.get("changed_fields", [])
    out = merge_brief(baseline, ai)
    out["changed_fields"] = sorted(set(changed) | set(ai.get("changed_fields", [])))
    return out


CLARIFY = define(
    name="brief.clarify",
    schema=CLARIFY_SCHEMA,
    baseline=_clarify_baseline,
    user_message=_clarify_message,
    merge=_clarify_merge,
    confident=lambda payload, baseline: not baseline.get("missing"),
)

__all__ = ["EXTRACT", "CLARIFY", "merge_brief", "Schema"]
