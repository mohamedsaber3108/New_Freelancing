"""Spec 05 task 6.5: the daily digest through the provider batch API and the poller engine.
The batch client is a double: no network, no key."""

import pytest
from django.utils import timezone

from apps.ai import adapters
from apps.ai.adapters import AdapterError, AdapterResponse
from apps.ai.dalel import digest_batch
from apps.ai.dalel.batch import run_daily_digests
from apps.ai.models import AICall, AIJob
from apps.engine import registry
from tests.ai_helpers import FakeAdapter, enable
from tests.factories import UserFactory

pytestmark = pytest.mark.django_db

GOOD = {
    "headline": "Design is ready for your review.",
    "done": [],
    "in_progress": [],
    "needs_your_action": ["Review Design"],
    "risks": [],
}


class BatchAdapter(FakeAdapter):
    supports_batch = True

    def __init__(self, answers=None, fail_submit=False):
        super().__init__([])
        self.answers, self.fail_submit = answers, fail_submit
        self.submitted: dict = {}
        self.fetches = 0

    def submit_batch(self, requests):
        if self.fail_submit:
            raise AdapterError("boom")
        self.submitted = dict(requests)
        return "batch_42"

    def fetch_batch(self, batch_id, schema_aware=True):
        self.fetches += 1
        if self.answers is None:
            return None  # still running
        return {cid: self.answers(cid) for cid in self.submitted}


def _project():
    from apps.engagement.models import Milestone, Project

    user = UserFactory()
    project = Project.objects.create(client_user=user, reference="P-1", name="Shop")
    Milestone.objects.create(project=project, name="Design", state="submitted")
    return user, project


def _on(adapter, settings, flag=True):
    enable("progress.digest", [])
    adapters.register("fake", adapter)
    settings.AI_DIGEST_USE_BATCH = flag


def _resp(data):
    return AdapterResponse(data=data, model="m-small", tokens_in=100, tokens_out=20)


def test_the_poller_engine_is_registered_on_the_bulk_queue():
    assert registry.get("progress.digest_poll").queue == "bulk"


def test_batch_is_off_by_default_and_the_per_project_path_runs(
    django_capture_on_commit_callbacks,
):
    _project()
    adapter = BatchAdapter()
    enable("progress.digest", [GOOD])
    adapters.register("fake", adapter)
    adapter.script = [GOOD]
    with django_capture_on_commit_callbacks(execute=True):
        assert run_daily_digests() == {"queued": 1}
    assert adapter.submitted == {}
    assert AIJob.objects.get().batch_id == ""


def test_batch_on_submits_one_request_per_project_and_stores_the_batch_id(settings):
    user, project = _project()
    adapter = BatchAdapter()
    _on(adapter, settings)
    assert run_daily_digests() == {"queued": 1, "batched": True}
    job = AIJob.objects.get()
    assert job.status == "batched" and job.batch_id == "batch_42" and job.actor == user
    assert list(adapter.submitted) == [str(job.uuid)]
    assert "Shop" in adapter.submitted[str(job.uuid)].user
    assert run_daily_digests() == {"queued": 0}  # already sent today: no second batch


def test_the_poller_leaves_a_running_batch_alone(settings):
    _project()
    adapter = BatchAdapter(answers=None)
    _on(adapter, settings)
    run_daily_digests()
    assert digest_batch.poll_batches() == {"batches": 1, "done": 0}
    assert AIJob.objects.get().status == "batched" and adapter.fetches == 1


def test_the_poller_stores_the_validated_answer_and_logs_the_call(settings):
    _project()
    adapter = BatchAdapter(answers=lambda cid: _resp(GOOD))
    _on(adapter, settings)
    run_daily_digests()
    assert digest_batch.poll_batches() == {"batches": 1, "done": 1}
    job = AIJob.objects.get()
    assert job.status == "done" and job.ai_status == "ok" and job.payload == {}
    assert job.result["headline"] == "Design is ready for your review."
    call = AICall.objects.get(purpose="progress.digest.batch")
    assert call.outcome == "ok" and call.tokens_in == 100 and call.cost_usd > 0
    assert digest_batch.poll_batches() == {"batches": 0, "done": 0}  # nothing left open


def test_an_invented_number_or_failed_item_ends_with_the_baseline(settings):
    _project()
    # The digest source holds the project's random uuid. A plain "99" is a number of the input
    # in about 2.6% of runs (a "99" digit run inside the uuid), so the invented number must be
    # one that a uuid or an ISO date can never contain: it has a decimal point.
    bad = {**GOOD, "headline": "Design is 99.5 percent ready."}
    adapter = BatchAdapter(answers=lambda cid: _resp(bad))
    _on(adapter, settings)
    run_daily_digests()
    digest_batch.poll_batches()
    job = AIJob.objects.get()
    assert job.status == "done" and job.ai_status == "invalid_output"
    assert job.result == job.baseline
    assert AICall.objects.get(purpose="progress.digest.batch").outcome == "invalid_output"


def test_a_failed_batch_item_ends_with_the_baseline(settings):
    _project()
    adapter = BatchAdapter(answers=lambda cid: None)
    _on(adapter, settings)
    run_daily_digests()
    digest_batch.poll_batches()
    job = AIJob.objects.get()
    assert job.status == "done" and job.ai_status == "error" and job.result == job.baseline


def test_a_batch_older_than_26_hours_ends_with_the_baseline(settings):
    from datetime import timedelta

    _project()
    adapter = BatchAdapter(answers=None)
    _on(adapter, settings)
    run_daily_digests()
    assert digest_batch.poll_batches(timezone.now() + timedelta(hours=27)) == {
        "batches": 1,
        "done": 1,
    }
    assert AIJob.objects.get().status == "done"


def test_a_failed_submit_falls_back_to_the_per_project_path(
    settings, django_capture_on_commit_callbacks
):
    _project()
    adapter = BatchAdapter(fail_submit=True)
    _on(adapter, settings)
    adapter.script = [GOOD]
    with django_capture_on_commit_callbacks(execute=True):
        assert run_daily_digests() == {"queued": 1}
    job = AIJob.objects.get()
    assert job.batch_id == "" and job.status == "done"
