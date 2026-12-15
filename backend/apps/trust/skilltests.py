"""
Skill tests (Spec 09 task 5): timed, randomised, scored on the server.

* Questions are authored in Django admin (SkillTest with Question inlines).
* One attempt per test per 30 days, counted from the last submit or expiry. An open attempt can
  be resumed with the same questions until its server-side deadline.
* The deadline is `expires_at`, set by the server at start. A submit after it plus a short grace is
  stored as `expired` and fails. The client timer is only a display.
* Question and option order are shuffled per attempt (seeded by the attempt uuid, so a reload
  shows the same order). The answer key never leaves the server.
* A user's results are private. A pass awards the public "Skill-tested" badge for that skill.
* Types: multiple choice (single or several correct options) and short answer (exact match after
  trimming, folding case and collapsing spaces). Code questions are not supported yet.
"""

from __future__ import annotations

import random
import re
from datetime import timedelta

from django.db import IntegrityError, transaction
from django.utils import timezone
from rest_framework.exceptions import APIException, NotFound, ValidationError

from apps.core import audit

from . import levels
from .models import Attempt, AttemptStatus, BadgeKind, Question, SkillTest

COOLDOWN = timedelta(days=30)
GRACE = timedelta(seconds=15)


class AttemptRefused(APIException):
    status_code = 409
    default_code = "ATTEMPT_REFUSED"


def _norm(text) -> str:
    return re.sub(r"\s+", " ", str(text)).strip().casefold()


def available_tests():
    return SkillTest.objects.filter(is_active=True).select_related("skill")


def start(user, test: SkillTest) -> Attempt:
    now = timezone.now()
    if not test.is_active:
        raise NotFound("Test not found.")
    with transaction.atomic():
        open_attempt = (
            Attempt.objects.select_for_update()
            .filter(user=user, test=test, status=AttemptStatus.IN_PROGRESS)
            .first()
        )
        if open_attempt is not None:
            if open_attempt.expires_at + GRACE >= now:
                return open_attempt  # resume
            _finish(open_attempt, now, expired=True)
        last = (
            Attempt.objects.filter(user=user, test=test)
            .exclude(status=AttemptStatus.IN_PROGRESS)
            .order_by("-submitted_at")
            .first()
        )
        if last and last.submitted_at and last.submitted_at + COOLDOWN > now:
            raise AttemptRefused(
                f"You can try this test again after {(last.submitted_at + COOLDOWN).date()}."
            )
        ids = list(test.questions.values_list("uuid", flat=True))
        if not ids:
            raise AttemptRefused("This test has no questions yet.")
        # Question order only, not a secret, so the standard generator is fine.
        rng = random.Random()  # nosec B311
        rng.shuffle(ids)
        ids = ids[: test.question_count]
        try:
            attempt = Attempt.objects.create(
                user=user,
                test=test,
                started_at=now,
                expires_at=now + timedelta(minutes=test.duration_min),
                question_ids=[str(i) for i in ids],
            )
        except IntegrityError:
            raise AttemptRefused("You already have an open attempt.") from None
    audit.record("skilltest.started", resource_type="attempt", resource_id=str(attempt.uuid))
    return attempt


def _questions(attempt: Attempt) -> list[Question]:
    by_id = {str(q.uuid): q for q in attempt.test.questions.all()}
    return [by_id[i] for i in attempt.question_ids if i in by_id]


def taking_view(attempt: Attempt) -> dict:
    """What the taker sees: no answer key, options in this attempt's own order."""
    rng = random.Random(str(attempt.uuid))  # nosec B311
    qs = []
    for q in _questions(attempt):
        options = list(q.options or [])
        rng.shuffle(options)
        qs.append(
            {
                "id": str(q.uuid),
                "type": q.type,
                "body": q.body,
                "bodyAr": q.body_ar,
                "options": [
                    {"id": o["id"], "text": o.get("text", ""), "textAr": o.get("text_ar", "")}
                    for o in options
                ],
                "multiple": q.type == "mcq"
                and isinstance(q.answer_key, list)
                and len(q.answer_key) > 1,
                "answer": (attempt.answers or {}).get(str(q.uuid)),
            }
        )
    return {
        "id": str(attempt.uuid),
        "test": {
            "id": str(attempt.test.uuid),
            "title": attempt.test.title,
            "titleAr": attempt.test.title_ar,
        },
        "status": attempt.status,
        "startedAt": attempt.started_at.isoformat(),
        "expiresAt": attempt.expires_at.isoformat(),
        "serverNow": timezone.now().isoformat(),
        "questions": qs if attempt.status == AttemptStatus.IN_PROGRESS else [],
    }


def result_view(attempt: Attempt) -> dict:
    return {
        "id": str(attempt.uuid),
        "status": attempt.status,
        "score": attempt.score,
        "passMark": attempt.test.pass_mark,
        "submittedAt": attempt.submitted_at.isoformat() if attempt.submitted_at else None,
    }


def _clean_answers(attempt: Attempt, raw) -> dict:
    if not isinstance(raw, dict):
        raise ValidationError({"answers": "Send an object of question id to answer."})
    valid = set(attempt.question_ids)
    out = {}
    for qid, ans in raw.items():
        if qid not in valid:
            continue
        if isinstance(ans, list):
            ans = [str(a)[:200] for a in ans[:10]]
        else:
            ans = str(ans)[:2000]
        out[qid] = ans
    return out


def save_answers(user, attempt_uuid, raw) -> Attempt:
    """Autosave while the timer runs. Late saves are refused."""
    with transaction.atomic():
        attempt = _mine(user, attempt_uuid, lock=True)
        if attempt.status != AttemptStatus.IN_PROGRESS:
            raise AttemptRefused("This attempt is finished.")
        if timezone.now() > attempt.expires_at + GRACE:
            raise AttemptRefused("Time is up.")
        attempt.answers = {**(attempt.answers or {}), **_clean_answers(attempt, raw)}
        attempt.save(update_fields=["answers", "updated_at"])
    return attempt


def submit(user, attempt_uuid, raw=None) -> Attempt:
    now = timezone.now()
    with transaction.atomic():
        attempt = _mine(user, attempt_uuid, lock=True)
        if attempt.status != AttemptStatus.IN_PROGRESS:
            return attempt  # a second submit changes nothing
        late = now > attempt.expires_at + GRACE
        if raw is not None and not late:
            attempt.answers = {**(attempt.answers or {}), **_clean_answers(attempt, raw)}
        _finish(attempt, now, expired=late)
    return attempt


def _mine(user, attempt_uuid, *, lock=False) -> Attempt:
    qs = Attempt.objects.select_related("test", "test__skill").filter(user=user)
    if lock:
        qs = qs.select_for_update(of=("self",))
    try:
        attempt = qs.filter(uuid=attempt_uuid).first()
    except (ValueError, TypeError):
        attempt = None
    if attempt is None:
        raise NotFound("Attempt not found.")
    return attempt


def score_answers(questions: list[Question], answers: dict) -> float:
    total = got = 0
    for q in questions:
        total += q.points
        given = answers.get(str(q.uuid))
        if given in (None, "", []):
            continue
        key = q.answer_key
        if q.type == "mcq":
            want = {str(k) for k in (key if isinstance(key, list) else [key])}
            have = {str(g) for g in (given if isinstance(given, list) else [given])}
            ok = bool(want) and want == have
        else:
            accepted = {_norm(k) for k in (key if isinstance(key, list) else [key])}
            ok = _norm(given) in accepted
        if ok:
            got += q.points
    return round(100 * got / total, 1) if total else 0.0


def _finish(attempt: Attempt, now, *, expired: bool) -> None:
    attempt.score = score_answers(_questions(attempt), attempt.answers or {})
    attempt.submitted_at = now
    if expired:
        attempt.status = AttemptStatus.EXPIRED
    elif attempt.score >= attempt.test.pass_mark:
        attempt.status = AttemptStatus.PASSED
    else:
        attempt.status = AttemptStatus.FAILED
    attempt.save(update_fields=["score", "submitted_at", "status", "updated_at"])
    audit.record(
        "skilltest.finished",
        resource_type="attempt",
        resource_id=str(attempt.uuid),
        after={"status": attempt.status},
    )
    if attempt.status == AttemptStatus.PASSED:
        provider = attempt.user.providers.first()
        if provider is not None:
            levels.award(provider, BadgeKind.SKILL_TESTED, skill=attempt.test.skill, now=now)
            from . import vetting

            vetting.after_skill_test(provider)
