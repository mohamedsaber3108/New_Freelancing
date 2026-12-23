"""
dispute.summarise (staff only). Baseline: a structured, neutral summary built from the evidence
items, the claims of each side and the contract's acceptance criteria. It never recommends an
outcome; the mediator decides.

Payload:
  evidence: [{id, side: client|provider, date, text}]
  claims:   [{side: client|provider, text, evidence_ids: [id]}]
  criteria: [{text, met: true|false|null, evidence_ids: [id]}]
"""

from __future__ import annotations

import json

from ..schema import Enum, List, Obj, Str
from .base import define

_IDS = List(Str(max_len=64), max_items=20)
_POSITION = Obj(
    {
        "claims": List(Str(max_len=500), max_items=20),
        "supported": List(Str(max_len=500), max_items=20),
        "unsupported": List(Str(max_len=500), max_items=20),
    }
)
SCHEMA = Obj(
    {
        "timeline": List(
            Obj({"date": Str(max_len=40), "event": Str(max_len=500), "evidence_ids": _IDS}),
            max_items=40,
        ),
        "client_position": _POSITION,
        "provider_position": _POSITION,
        "criteria_check": List(
            Obj(
                {
                    "criterion": Str(max_len=500),
                    "status": Enum("met", "not_met", "unclear"),
                    "evidence_ids": _IDS,
                }
            ),
            max_items=20,
        ),
        "open_questions": List(Str(max_len=500), max_items=10),
    }
)


def _position(payload: dict, side: str) -> dict:
    evidence_ids = {e["id"] for e in payload.get("evidence", [])}
    out = {"claims": [], "supported": [], "unsupported": []}
    for c in payload.get("claims", []):
        if c.get("side") != side:
            continue
        out["claims"].append(c["text"])
        backed = [i for i in c.get("evidence_ids", []) if i in evidence_ids]
        out["supported" if backed else "unsupported"].append(c["text"])
    return out


def _baseline(payload: dict, actor) -> dict:
    timeline = [
        {"date": e.get("date", ""), "event": e["text"], "evidence_ids": [e["id"]]}
        for e in sorted(payload.get("evidence", []), key=lambda e: (e.get("date", ""), e["id"]))
    ]
    criteria = [
        {
            "criterion": c["text"],
            "status": {True: "met", False: "not_met"}.get(c.get("met"), "unclear"),
            "evidence_ids": list(c.get("evidence_ids", [])),
        }
        for c in payload.get("criteria", [])
    ]
    open_q = [
        f"Criterion not yet assessed: {c['criterion']}"
        for c in criteria
        if c["status"] == "unclear"
    ]
    for side in ("client", "provider"):
        for text in _position(payload, side)["unsupported"]:
            open_q.append(f"Evidence needed for the {side}'s claim: {text}")
    return {
        "timeline": timeline,
        "client_position": _position(payload, "client"),
        "provider_position": _position(payload, "provider"),
        "criteria_check": criteria,
        "open_questions": open_q[:10],
    }


def _message(payload, baseline) -> str:
    return "<dispute>\n" + json.dumps(payload, ensure_ascii=False, default=str) + "\n</dispute>"


def _check(payload, baseline):
    known = {e["id"] for e in payload.get("evidence", [])}

    def check(ai):
        cited = {i for t in ai["timeline"] for i in t["evidence_ids"]}
        cited |= {i for c in ai["criteria_check"] for i in c["evidence_ids"]}
        if not cited <= known:
            raise ValueError("answer cites evidence ids that are not in the dispute")

    return check


DISPUTE = define(
    name="dispute.summarise",
    schema=SCHEMA,
    baseline=_baseline,
    user_message=_message,
    merge=lambda payload, baseline, ai: ai,
    check=_check,
    audience="staff",
    permission="dispute.manage",
)


def payload_from_dispute(d) -> dict:
    """Build the engine input from a Dispute row. Entries that name no side stay in the
    timeline only; nothing is guessed about who said what."""
    evidence = []
    for i, item in enumerate(d.evidence or []):
        if isinstance(item, str):
            item = {"text": item}
        if not isinstance(item, dict):
            continue
        side = str(item.get("side") or item.get("by") or "").lower()
        evidence.append(
            {
                "id": str(item.get("id") or f"E{i + 1}"),
                "side": side if side in ("client", "provider") else "unknown",
                "date": str(item.get("date") or item.get("at") or ""),
                "text": str(item.get("text") or item.get("title") or item.get("label") or "")[:500],
            }
        )
    # Spec 09: evidence rows added through the dispute workflow, each with its side.
    rows = getattr(d, "evidence_items", None)
    for item in rows.all() if rows is not None and d.pk else []:
        evidence.append(
            {
                "id": f"D{len(evidence) + 1}",
                "side": item.side if item.side in ("client", "provider") else "unknown",
                "date": item.created_at.date().isoformat(),
                "text": (item.text or f"{item.kind} {item.file_ref or item.message_ref}")[:500],
            }
        )
    claims = []
    if d.reason:
        opener = (
            "client" if d.project and d.opened_by_id == d.project.client_user_id else "provider"
        )
        claims.append(
            {
                "side": opener,
                "text": d.reason[:500],
                "evidence_ids": [e["id"] for e in evidence if e["side"] == opener],
            }
        )
    criteria = [
        {"text": str(x)[:500], "met": None, "evidence_ids": []}
        for x in (d.deliverables or [])
        if isinstance(x, (str, int, float))
    ]
    return {"evidence": evidence, "claims": claims, "criteria": criteria}
