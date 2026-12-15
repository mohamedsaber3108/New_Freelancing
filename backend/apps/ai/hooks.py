"""
Call sites other apps use. Every function here is safe to call from a request or a signal:
it never raises and never blocks on a model.

  screen_service(service)   marketplace: a service was sent for staff review
  latest_screen(uuid)       marketplace: what staff see next to a queued service
"""

from __future__ import annotations

import logging

from django.db import transaction

from .models import AIJob

logger = logging.getLogger("usam")


def _service_text(svc) -> str:
    parts = [svc.title, svc.title_ar, svc.summary, svc.description, svc.outcome]
    for key in ("deliverables", "requirements", "exclusions"):
        parts += [str(x) for x in (getattr(svc, key) or [])]
    return "\n".join(p for p in parts if p)[:8000]


def screen_service(svc) -> None:
    """Run the moderation baseline now (rules, no network) and queue the model check if live.

    The result is advice for the staff queue. It never changes the service status: a human
    decides everything that is not "allow".
    """
    try:
        from .dalel import moderation, runtime

        payload = {"text": _service_text(svc), "kind": "service"}
        baseline = {**moderation.screen_text(payload["text"]), "source": "rules"}
        with transaction.atomic():  # a savepoint: a failure here cannot poison the caller's save
            AIJob.objects.filter(engine="moderation.screen", subject_ref=str(svc.uuid)).delete()
            AIJob.objects.create(
                engine="moderation.screen",
                subject_ref=str(svc.uuid),
                status="done",
                ai_status="off",
                baseline=baseline,
                result=baseline,
            )
        # When live, a second job refines it; latest_screen shows the newest finished one.
        runtime.submit(
            "moderation.screen",
            payload,
            actor=getattr(svc.provider, "owner_user", None),
            baseline=baseline,
            subject_ref=str(svc.uuid),
        )
    except Exception:  # noqa: BLE001
        logger.exception("ai moderation hook failed")


def _shape(job: AIJob) -> dict:
    r = job.result or job.baseline
    return {
        "decision": r.get("decision"),
        "reasons": r.get("reasons", []),
        "suggestedFix": r.get("suggested_fix"),
        "source": r.get("source", "rules"),
    }


def latest_screens(service_uuids) -> dict[str, dict]:
    """service uuid (str) -> newest finished screen, in one query."""
    refs = [str(u) for u in service_uuids]
    out: dict[str, dict] = {}
    jobs = AIJob.objects.filter(engine="moderation.screen", subject_ref__in=refs, status="done")
    for job in jobs.order_by("created_at"):  # oldest first, so the newest overwrites
        out[job.subject_ref] = _shape(job)
    return out


def latest_screen(service_uuid) -> dict | None:
    return latest_screens([service_uuid]).get(str(service_uuid))
