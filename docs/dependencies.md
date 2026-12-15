# Dependencies added by programme specs

| Package | Version | Purpose | Licence | Alternative | Runtime cost |
|---|---|---|---|---|---|
| django-fsm-2 | 4.2.4 | Model state machines with `TransitionNotAllowed` (Spec 03). 4.3.0 was not used: pip resolves it together with Django 6, and Django is pinned elsewhere. | MIT | Hand-written status checks (what the repo had) | Pure Python, no tables |
| django-celery-beat | 2.9.0 | DB-backed Celery Beat schedules that staff can view and pause in Django admin (Spec 03). Pulls python-crontab, cron-descriptor, django-timezone-field. | BSD-3-Clause | Static `CELERY_BEAT_SCHEDULE` dict (what the repo had) | 4 small tables, one DB read per beat tick |
