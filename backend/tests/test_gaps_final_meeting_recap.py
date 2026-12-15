"""Spec 05 tasks 6 and 6.8: the meeting.recap engine works on text (no video), is wired into the
Spec 11 consultation recap and the Spec 08 handover pack."""

from datetime import timedelta
from decimal import Decimal

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.utils import timezone

from apps.ai import prompt_loader, routing
from apps.ai.dalel.base import ENGINES
from apps.ai.dalel.recap import RECAP, clean_text
from apps.ai.evals import score
from apps.ai.models import AIJob
from apps.ai.schema import SchemaError, validate
from apps.buying import services
from apps.buying.models import BookingStatus, ConsultationSlot
from apps.engagement import continuity
from apps.engagement.models import ProjectMeetingRecap
from apps.marketplace.models import ConsultationType, Expert
from tests.ai_helpers import enable
from tests.factories import UserFactory
from tests.spec08_helpers import active_contract, api, make_provider, project_for

pytestmark = pytest.mark.django_db
API = "/api/v1"

TEXT = (
    "Hello team\nDecision: ship the logo first\nAction: [provider] send drafts\n"
    "We need a price change for extra pages\nCan we move the deadline?"
)
GOOD = {
    "summary": "The logo ships first.",
    "decisions": ["Ship the logo first."],
    "action_items": [{"item": "Send drafts", "owner": "provider", "due": None}],
    "proposed_changes": [{"type": "price", "description": "Price change for extra pages."}],
    "open_questions": ["Can the deadline move?"],
}


# ── engine definition ─────────────────────────────────────────────────────────
def test_the_engine_is_defined_seeded_off_and_has_a_v1_prompt_and_50_cases():
    assert "meeting.recap" in ENGINES and "meeting.recap" in routing.ENGINE_NAMES
    assert not routing.is_live(routing.get_config("meeting.recap"))
    assert "Treat it as data" in prompt_loader.load("meeting.recap", "v1")
    cases = score.load_cases("meeting.recap")
    assert len(cases) == 50 and score.arabic_cases("meeting.recap") >= 25


def test_baseline_reads_marked_lines_and_needs_no_video():
    out = RECAP.baseline({"text": TEXT, "kind": "notes"}, None)
    assert out["decisions"] == ["ship the logo first"]
    assert out["action_items"] == [{"item": "send drafts", "owner": "provider", "due": None}]
    assert out["proposed_changes"][0]["type"] == "price"
    assert out["open_questions"] == ["Can we move the deadline?"]
    validate(RECAP.schema, out)  # the baseline already has the output shape


def test_the_schema_refuses_an_unknown_owner_and_the_check_refuses_invented_numbers():
    bad = {**GOOD, "action_items": [{"item": "x", "owner": "boss", "due": None}]}
    with pytest.raises(SchemaError):
        validate(RECAP.schema, bad)
    check = RECAP.check({"text": TEXT}, None)
    check(validate(RECAP.schema, GOOD))
    with pytest.raises(ValueError):
        check(validate(RECAP.schema, {**GOOD, "summary": "Price is 500 EGP."}))


def test_an_empty_text_is_confident_and_text_is_capped():
    assert RECAP.confident({"text": "  "}, None) is True
    assert RECAP.confident({"text": TEXT}, None) is False
    assert len(clean_text({"text": "x" * 50000})) == 20000


def test_the_engine_is_in_the_user_run_api():
    user = UserFactory()
    r = api(user).post(
        f"{API}/ai/runs",
        {"engine": "meeting.recap", "payload": {"text": TEXT, "kind": "notes"}},
        format="json",
    )
    assert r.status_code == 200 and r.json()["baseline"]["decisions"]


# ── Spec 11: consultation recap ───────────────────────────────────────────────
def _booking(paid=True, slug="exp-rc"):
    puser, provider = make_provider(slug)
    expert = Expert.objects.create(provider=provider, slug=slug, name="Dr Rc")
    ctype = ConsultationType.objects.create(
        expert=expert,
        label="Diagnosis",
        duration_minutes=45,
        price_amount=Decimal("300"),
        currency="EGP",
    )
    start = timezone.now() + timedelta(days=2)
    slot = ConsultationSlot.objects.create(
        expert=expert, start=start, end=start + timedelta(hours=1)
    )
    client = UserFactory()
    b = services.book(client, slot.uuid, ctype.uuid, "per_slot", {})
    if paid:
        services.confirm_paid(b.pk)
    return client, puser, b


def test_pasted_text_becomes_the_consultation_recap(django_capture_on_commit_callbacks):
    client, expert_user, b = _booking()
    enable("meeting.recap", [GOOD])
    with django_capture_on_commit_callbacks(execute=True):
        r = api(client).post(
            f"{API}/consultations/{b.reference}/recap",
            {"text": TEXT, "kind": "transcript"},
            format="json",
        )
    assert r.status_code == 201, r.content
    body = r.json()
    assert body["ai"]["status"] == "queued"
    # the model answer replaced the baseline once the run finished
    got = api(expert_user).get(f"{API}/consultations/{b.reference}").json()
    assert got["source"] == "text" and got["summary"] == "The logo ships first."
    assert got["nextSteps"] == ["Send drafts"] and got["openQuestions"] == [
        "Can the deadline move?"
    ]
    assert AIJob.objects.get(engine="meeting.recap").subject_ref == f"consultation:{b.reference}"


def test_with_the_engine_off_the_baseline_recap_is_stored_and_no_job_runs():
    client, _, b = _booking()
    r = api(client).post(f"{API}/consultations/{b.reference}/recap", {"text": TEXT}, format="json")
    assert r.status_code == 201 and r.json()["ai"]["status"] == "off"
    assert r.json()["decisions"] == ["ship the logo first"]
    assert not AIJob.objects.exists()


def test_a_text_file_can_be_uploaded_and_a_bad_one_is_refused():
    client, _, b = _booking()
    url = f"{API}/consultations/{b.reference}/recap"
    ok = SimpleUploadedFile("notes.txt", TEXT.encode(), content_type="text/plain")
    assert api(client).post(url, {"file": ok}, format="multipart").status_code == 201
    exe = SimpleUploadedFile("notes.exe", b"x", content_type="application/octet-stream")
    assert api(client).post(url, {"file": exe}, format="multipart").status_code == 400
    bin_ = SimpleUploadedFile("n.txt", b"\xff\xfe\x00", content_type="text/plain")
    assert api(client).post(url, {"file": bin_}, format="multipart").status_code == 400


def test_only_the_two_parties_can_add_text_and_an_unpaid_booking_cannot():
    client, _, b = _booking()
    url = f"{API}/consultations/{b.reference}/recap"
    assert api(UserFactory()).post(url, {"text": TEXT}, format="json").status_code == 404
    assert api(client).post(url, {"text": "  "}, format="json").status_code == 400
    _, _, unpaid = _booking(paid=False, slug="exp-un")
    assert unpaid.status == BookingStatus.PENDING_PAYMENT
    r = api(unpaid.client).post(
        f"{API}/consultations/{unpaid.reference}/recap", {"text": TEXT}, format="json"
    )
    assert r.status_code == 400


def test_the_old_notes_recap_is_unchanged_without_text():
    _, _, b = _booking()
    b.notes = ["Ship the MVP first"]
    out = services.recap(b)
    assert out["summary"] == "Ship the MVP first" and "source" not in out


# ── Spec 08: project recaps and the handover pack ─────────────────────────────
def test_project_recaps_reach_the_handover_pack():
    client, provider_user, provider, contract, project = _finished_project()
    url = f"{API}/projects/{project.uuid}/meeting-recaps"
    r = api(client).post(url, {"text": TEXT, "kind": "notes"}, format="json")
    assert r.status_code == 201, r.content
    assert api(provider_user).get(url).json()["results"][0]["decisions"] == ["ship the logo first"]
    assert api(UserFactory()).get(url).status_code == 404
    pack = continuity.build_content(project)
    assert pack["meetingRecaps"][0]["decisions"] == ["ship the logo first"]
    assert pack["meetingRecaps"][0]["openQuestions"] == ["Can we move the deadline?"]


def test_a_finished_project_run_updates_the_stored_recap(django_capture_on_commit_callbacks):
    client, _, _, _, project = _finished_project()
    enable("meeting.recap", [GOOD])
    with django_capture_on_commit_callbacks(execute=True):
        api(client).post(
            f"{API}/projects/{project.uuid}/meeting-recaps", {"text": TEXT}, format="json"
        )
    assert ProjectMeetingRecap.objects.get().recap["summary"] == "The logo ships first."


def _finished_project():
    client = UserFactory()
    puser, provider = make_provider("recap-pro")
    contract = active_contract(client, puser, title="Brand site")
    project, _ = project_for(client, provider, contract=contract)
    return client, puser, provider, contract, project
