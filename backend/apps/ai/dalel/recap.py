"""
meeting.recap. Works on TEXT: meeting notes or a transcript that a person pastes or uploads. It
does not need video, a recording or a transcription provider.

Baseline: the deterministic reader in `apps.realtime.recap` (marked lines in English or Arabic:
"Decision:", "Action:", lines about a change of scope, price or date, lines ending in a question
mark). It invents nothing. The model, when the engine is on, may write a better summary and find
decisions and actions in unmarked text; its answer is dropped if it states a number that the text
does not contain.

Payload: {"text": str, "kind": "notes" | "transcript"}.

Where the result goes (`apply_job`): a finished run stores the refined recap on the thing it was
made for, named by the job's subject_ref: "consultation:<reference>" (Spec 11 consultation recap)
or "project:<uuid>" (a project meeting recap, read by the Spec 08 handover pack).
"""

from __future__ import annotations

from ..schema import Enum, List, Obj, Str
from .base import define, no_new_numbers

MAX_TEXT = 20000  # characters accepted from one paste or file

SCHEMA = Obj(
    {
        "summary": Str(max_len=600),
        "decisions": List(Str(max_len=300), max_items=10),
        "action_items": List(
            Obj(
                {
                    "item": Str(max_len=300),
                    "owner": Enum("client", "provider", "both"),
                    "due": Str(nullable=True, max_len=40),
                }
            ),
            max_items=10,
        ),
        "proposed_changes": List(
            Obj({"type": Enum("scope", "price", "date"), "description": Str(max_len=300)}),
            max_items=10,
        ),
        "open_questions": List(Str(max_len=300), max_items=10),
    }
)


def clean_text(payload: dict) -> str:
    return str(payload.get("text") or "")[:MAX_TEXT]


def _baseline(payload: dict, actor) -> dict:
    from apps.realtime import recap

    return recap.build(clean_text(payload))


def _message(payload, baseline) -> str:
    kind = "transcript" if payload.get("kind") == "transcript" else "notes"
    return f'<meeting_text kind="{kind}">\n{clean_text(payload)}\n</meeting_text>'


def _check(payload, baseline):
    source = clean_text(payload)

    def check(ai):
        no_new_numbers(
            source,
            ai["summary"],
            *ai["decisions"],
            *(a["item"] for a in ai["action_items"]),
            *(a["due"] or "" for a in ai["action_items"]),
            *(c["description"] for c in ai["proposed_changes"]),
            *ai["open_questions"],
        )

    return check


RECAP = define(
    name="meeting.recap",
    schema=SCHEMA,
    baseline=_baseline,
    user_message=_message,
    merge=lambda payload, baseline, ai: ai,
    check=_check,
    confident=lambda payload, baseline: not clean_text(payload).strip(),
)


def apply_job(job) -> None:
    """Called when a meeting.recap run finishes: keep the refined recap where it belongs."""
    if job.ai_status not in ("ok", "cache") or not job.result:
        return
    kind, _, ref = (job.subject_ref or "").partition(":")
    if kind == "consultation":
        from apps.buying.models import ConsultationBooking

        ConsultationBooking.objects.filter(reference=ref).update(recap=job.result)
    elif kind == "project":
        from apps.engagement.models import ProjectMeetingRecap

        ProjectMeetingRecap.objects.filter(uuid=ref).update(recap=job.result)
