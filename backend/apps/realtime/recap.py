"""
Call recap from a transcript: the deterministic baseline of `meeting.recap` (Spec 05 prompt
`apps/ai/prompts/meeting.recap/v1.md`). The output has the keys that prompt defines.

It reads marked lines, in English or Arabic: "Decision: ...", "Action: ...", lines about a change
of scope, price or date, and lines that end in a question mark. It invents nothing and states no
number the transcript did not contain. A model refine (registering `meeting.recap` as a Dalel
engine, with its routing row and evals) belongs to Spec 05 and is not done here.
"""

from __future__ import annotations

import re

MAX_ITEMS = 10
MAX_LEN = 300

_DECISION = re.compile(r"^\s*(decision|decided|we agreed|agreed|قرار|قررنا|اتفقنا)\b[:\s-]*", re.I)
_ACTION = re.compile(
    r"^\s*(action|todo|to do|next step|مهمة|المطلوب|الخطوة التالية)\b[:\s-]*", re.I
)
_OWNER = re.compile(r"\[(client|provider|both)\]|\b(client|provider)\s*:", re.I)
_CHANGE = {
    "scope": re.compile(r"\bscope\b|نطاق", re.I),
    "price": re.compile(r"\bprice\b|\bbudget\b|\bcost\b|سعر|ميزانية|تكلفة", re.I),
    "date": re.compile(r"\bdeadline\b|\bdue date\b|\bdelay\b|موعد|تأجيل", re.I),
}
_CHANGE_WORD = re.compile(r"\bchange\b|\bchanged\b|\bincrease\b|\bextra\b|تغيير|تعديل|زيادة", re.I)


def _clean(line: str) -> str:
    return re.sub(r"\s+", " ", line).strip()[:MAX_LEN]


def _owner(line: str) -> str:
    m = _OWNER.search(line)
    return (m.group(1) or m.group(2)).lower() if m else "both"


def build(transcript: str) -> dict:
    lines = [_clean(raw) for raw in (transcript or "").splitlines() if raw.strip()]
    decisions, actions, changes, questions = [], [], [], []
    for line in lines:
        if _DECISION.match(line):
            decisions.append(_DECISION.sub("", line, count=1) or line)
        elif _ACTION.match(line):
            body = _OWNER.sub("", _ACTION.sub("", line, count=1)).strip() or line
            actions.append({"item": body[:MAX_LEN], "owner": _owner(line), "due": None})
        elif _CHANGE_WORD.search(line):
            for kind, pattern in _CHANGE.items():
                if pattern.search(line):
                    changes.append({"type": kind, "description": line})
                    break
        if line.endswith(("?", "؟")):
            questions.append(line)
    return {
        "summary": " ".join(lines[:3])[: MAX_LEN * 2],
        "decisions": decisions[:MAX_ITEMS],
        "action_items": actions[:MAX_ITEMS],
        "proposed_changes": changes[:MAX_ITEMS],
        "open_questions": questions[:MAX_ITEMS],
    }
