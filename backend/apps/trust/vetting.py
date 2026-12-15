"""
USAM Verified Pro vetting (Spec 09 task 6): skill test -> text interview -> staff portfolio review
-> badge.

The interview is text first. Answers are scored against a rubric by a deterministic baseline
(keyword coverage and length, below). When the `vetting.score` engine is switched on in the AI
gateway it adds a second opinion (`ai_score`). Either way the score is advice: staff decide the
interview result and the final badge. Nobody is approved or rejected by a score alone.

shortcut: the baseline counts rubric keywords (English and Arabic) in the answer. It rewards
covering the topic, not quality. Upgrade: grow the rubric from staff decisions, once enough of
them exist to check the baseline against.
"""

from __future__ import annotations

from django.db import IntegrityError, transaction
from django.utils import timezone
from rest_framework.exceptions import APIException, NotFound, ValidationError

from apps.core import audit
from apps.core.events import emit

from . import levels
from .models import BadgeKind, InterviewSession, VettingCase, VettingStage

MAX_ANSWER = 2000
MIN_WORDS = 25

# role -> rubric. Each item: id, question (en, ar), keyword groups. A group counts when any of
# its words appears in the answer. 4 points per item: one per group hit, up to 3 groups, plus one
# point for an answer of at least MIN_WORDS words.
RUBRICS = {
    "general": [
        {
            "id": "scope",
            "text": "Describe how you clarify scope and acceptance criteria before you start.",
            "text_ar": "صف كيف توضّح نطاق العمل ومعايير القبول قبل أن تبدأ المشروع.",
            "groups": [
                ["scope", "requirements", "نطاق", "متطلبات"],
                ["acceptance", "criteria", "قبول", "معايير"],
                ["question", "confirm", "agree", "اتفاق", "اسأل", "أؤكد"],
            ],
        },
        {
            "id": "delivery",
            "text": "Tell us about a project that ran late or over budget, and what you changed.",
            "text_ar": "حدّثنا عن مشروع تأخّر أو تجاوز الميزانية وماذا غيّرت بعده.",
            "groups": [
                ["late", "delay", "over budget", "تأخر", "تأخّر", "ميزانية"],
                ["learned", "changed", "next time", "تعلمت", "غيّرت", "غيرت"],
                ["client", "communicat", "عميل", "تواصل"],
            ],
        },
        {
            "id": "quality",
            "text": "How do you check your own work before you hand it in?",
            "text_ar": "كيف تراجع عملك بنفسك قبل التسليم؟",
            "groups": [
                ["test", "review", "checklist", "اختبار", "مراجعة"],
                ["requirement", "criteria", "متطلب", "معيار"],
                ["feedback", "peer", "ملاحظات", "زميل"],
            ],
        },
        {
            "id": "conflict",
            "text": "A client rejects a milestone you believe is complete. What do you do?",
            "text_ar": "رفض عميل مرحلة تعتقد أنها مكتملة. ماذا تفعل؟",
            "groups": [
                ["listen", "understand", "ask", "أفهم", "استمع", "اسأل"],
                ["evidence", "criteria", "contract", "دليل", "عقد", "معايير"],
                ["revise", "agree", "mediat", "تعديل", "اتفاق", "وساطة"],
            ],
        },
    ]
}


class VettingRefused(APIException):
    status_code = 409
    default_code = "VETTING_REFUSED"


def rubric(role: str) -> list[dict]:
    return RUBRICS.get(role) or RUBRICS["general"]


def start_case(provider, role="general") -> VettingCase:
    from .models import Attempt, AttemptStatus

    try:
        with transaction.atomic():
            case = VettingCase.objects.create(provider=provider, role=role)
    except IntegrityError:
        raise VettingRefused("You already have a vetting in progress.") from None
    if Attempt.objects.filter(
        user=provider.owner_user, status=AttemptStatus.PASSED
    ).exists():  # a test already passed counts
        case.stage = VettingStage.INTERVIEW
        case.save(update_fields=["stage", "updated_at"])
    audit.record("vetting.started", resource_type="vetting_case", resource_id=str(case.uuid))
    return case


def after_skill_test(provider) -> None:
    """A passed skill test moves a case waiting for one to the interview."""
    VettingCase.objects.filter(provider=provider, stage=VettingStage.SKILL_TEST).update(
        stage=VettingStage.INTERVIEW, updated_at=timezone.now()
    )


def open_case(provider) -> VettingCase | None:
    return (
        VettingCase.objects.filter(provider=provider)
        .exclude(stage__in=[VettingStage.APPROVED, VettingStage.REJECTED])
        .first()
    )


def start_interview(case: VettingCase) -> InterviewSession:
    if case.stage != VettingStage.INTERVIEW:
        raise VettingRefused("Pass a skill test first.")
    existing = getattr(case, "interview", None) if hasattr(case, "interview") else None
    if existing is not None:
        return existing
    questions = [
        {"id": r["id"], "text": r["text"], "text_ar": r["text_ar"], "groups": r["groups"]}
        for r in rubric(case.role)
    ]
    return InterviewSession.objects.create(case=case, questions=questions)


def interview_view(session: InterviewSession) -> dict:
    return {
        "id": str(session.uuid),
        "submitted": session.submitted_at is not None,
        "questions": [
            {"id": q["id"], "text": q["text"], "textAr": q["text_ar"]} for q in session.questions
        ],
        "answers": session.answers,
    }


def baseline_score(questions: list[dict], answers: dict) -> dict:
    items, concerns = [], []
    seen: dict[str, str] = {}
    for q in questions:
        text = str(answers.get(q["id"], "")).strip()
        low = text.casefold()
        hits = sum(1 for g in q["groups"] if any(w.casefold() in low for w in g))
        points = min(3, hits) + (1 if len(text.split()) >= MIN_WORDS else 0)
        if not text:
            points = 0
        items.append(
            {
                "rubric_id": q["id"],
                "score": points,
                "justification": f"{hits} of {len(q['groups'])} topics covered; "
                f"{len(text.split())} words.",
            }
        )
        if text and low in seen:
            concerns.append(f"Answers to {seen[low]} and {q['id']} are identical.")
        seen[low] = q["id"]
        if text and len(text.split()) < 8:
            concerns.append(f"Answer to {q['id']} is very short.")
    total = round(100 * sum(i["score"] for i in items) / (4 * len(items)), 1) if items else 0
    return {"items": items, "total": total, "concerns": concerns, "source": "rules"}


def submit_interview(case: VettingCase, answers) -> InterviewSession:
    if case.stage != VettingStage.INTERVIEW:
        raise VettingRefused("The interview is not open.")
    if not isinstance(answers, dict):
        raise ValidationError({"answers": "Send an object of question id to text."})
    with transaction.atomic():
        session = InterviewSession.objects.select_for_update().get(case=case)
        if session.submitted_at:
            raise VettingRefused("You already submitted your answers.")
        clean = {
            q["id"]: str(answers.get(q["id"], ""))[:MAX_ANSWER]
            for q in session.questions
            if isinstance(answers.get(q["id"], ""), str)
        }
        if not any(v.strip() for v in clean.values()):
            raise ValidationError({"answers": "Answer at least one question."})
        session.answers = clean
        session.submitted_at = timezone.now()
        session.baseline_score = baseline_score(session.questions, clean)
        session.save()
    emit("vetting.interview_submitted", "vetting_case", str(case.uuid), {})
    _ai_second_opinion(session)
    return session


def _ai_second_opinion(session: InterviewSession) -> None:
    """Queue the gateway engine `vetting.score` when it is live. Never raises, never blocks."""
    try:
        from apps.ai.dalel import runtime

        runtime.submit(
            "vetting.score",
            {"role": session.case.role, "rubric": session.questions, "answers": session.answers},
            actor=None,
            baseline=session.baseline_score,
            subject_ref=str(session.uuid),
        )
    except Exception:  # noqa: BLE001 - advice only; the baseline is already stored
        pass


def staff_interview_decision(session_uuid, staff, decision: str, note: str) -> VettingCase:
    if decision not in ("pass", "fail"):
        raise ValidationError({"decision": "Use pass or fail."})
    with transaction.atomic():
        session = (
            InterviewSession.objects.select_for_update(of=("self",))
            .select_related("case", "case__provider")
            .filter(uuid=session_uuid)
            .first()
        )
        if session is None:
            raise NotFound("Interview not found.")
        case = session.case
        if case.provider.owner_user_id == staff.pk:
            raise VettingRefused("You cannot review your own vetting.")
        if case.stage != VettingStage.INTERVIEW or not session.submitted_at:
            raise VettingRefused("This interview is not waiting for a decision.")
        session.staff_decision, session.reviewed_by, session.reviewer_note = (
            decision,
            staff,
            note[:500],
        )
        session.save(update_fields=["staff_decision", "reviewed_by", "reviewer_note", "updated_at"])
        case.stage = VettingStage.PORTFOLIO if decision == "pass" else VettingStage.REJECTED
        case.decided_by, case.decision_note = (staff if decision == "fail" else None), note[:500]
        case.save(update_fields=["stage", "decided_by", "decision_note", "updated_at"])
        audit.record(
            "vetting.interview_decided",
            resource_type="vetting_case",
            resource_id=str(case.uuid),
            after={"decision": decision},
            reason=note[:500],
            actor=staff,
        )
    return case


def staff_final_decision(case_uuid, staff, approve: bool, note: str) -> VettingCase:
    with transaction.atomic():
        case = (
            VettingCase.objects.select_for_update(of=("self",))
            .select_related("provider")
            .filter(uuid=case_uuid)
            .first()
        )
        if case is None:
            raise NotFound("Vetting case not found.")
        if case.provider.owner_user_id == staff.pk:
            raise VettingRefused("You cannot decide your own vetting.")
        if case.stage != VettingStage.PORTFOLIO:
            raise VettingRefused("This case is not waiting for a portfolio decision.")
        case.stage = VettingStage.APPROVED if approve else VettingStage.REJECTED
        case.decided_by, case.decision_note = staff, note[:500]
        case.save(update_fields=["stage", "decided_by", "decision_note", "updated_at"])
        if approve:
            levels.award(case.provider, BadgeKind.VERIFIED_PRO)
        audit.record(
            "vetting.final_decision",
            resource_type="vetting_case",
            resource_id=str(case.uuid),
            after={"approved": approve},
            reason=note[:500],
            actor=staff,
        )
    return case


def case_view(case: VettingCase) -> dict:
    session = getattr(case, "interview", None) if hasattr(case, "interview") else None
    return {
        "id": str(case.uuid),
        "stage": case.stage,
        "role": case.role,
        "decisionNote": case.decision_note if case.stage in ("approved", "rejected") else "",
        "interview": interview_view(session) if session else None,
    }
