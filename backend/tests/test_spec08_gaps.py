"""Spec 08 gap closing: signed contract PDFs with hashes, hourly billing from the funded balance,
replacement guarantee, recap decisions and held funds in the handover pack."""

from __future__ import annotations

import hashlib
from datetime import timedelta
from decimal import Decimal
from unittest import mock

import pytest
from django.core.cache import cache
from django.test import override_settings
from django.utils import timezone

from apps.core import pdf as pdfmod
from apps.core.models import AuditLog
from apps.engagement import contracts, decisions, timesheets
from apps.engagement.models import HandoverPack, Milestone, Signature, Timesheet
from apps.engine import runner
from apps.files import storage
from apps.files.models import StoredFile
from apps.finance import ledger
from apps.finance.models import LedgerTransaction
from apps.platform.models import PlatformNotification
from apps.realtime.models import CallRoom
from tests.factories import UserFactory
from tests.spec08_helpers import (
    active_contract,
    api,
    make_provider,
    make_request,
    project_for,
    sent_proposal,
    stepped,
)

pytestmark = pytest.mark.django_db
OK_SIGNING = override_settings(CONTRACT_ALLOW_UNREVIEWED_SIGNING=True)


@pytest.fixture(autouse=True)
def _fresh_cache():
    cache.clear()
    yield
    cache.clear()


def _font_missing() -> bool:
    try:
        pdfmod._font_path()
        return False
    except pdfmod.PdfUnavailable:
        return True


needs_font = pytest.mark.skipif(_font_missing(), reason="no Arabic-capable font on this host")


# ── task 5: PDF, stored file, hashes ────────────────────────────────────────────
def _signed_contract():
    owner = UserFactory()
    provider_user, _ = make_provider()
    p = sent_proposal(make_request(owner), provider_user)
    _, c = decisions.accept(owner, p.uuid)
    c = contracts.send_for_signature(c, owner)
    url = f"/api/v1/contracts/{c.uuid}/sign"
    assert api(owner).post(url, **stepped(owner)).status_code == 200
    assert api(provider_user).post(url, **stepped(provider_user)).status_code == 200
    c.refresh_from_db()
    return owner, provider_user, c


@needs_font
@OK_SIGNING
def test_signing_stores_an_english_and_an_arabic_pdf_with_their_hashes():
    owner, provider_user, c = _signed_contract()
    assert c.status == "active" and [d["lang"] for d in c.documents] == ["en", "ar"]
    for doc in c.documents:
        f = StoredFile.objects.get(uuid=doc["fileId"])
        data = storage.local_path(f.key).read_bytes()
        assert data.startswith(b"%PDF") and hashlib.sha256(data).hexdigest() == doc["sha256"]
        assert f.sha256 == doc["sha256"] and f.scope == "document" and f.mime == "application/pdf"
    shown = api(owner).get(f"/api/v1/contracts/{c.uuid}").json()["pdf"]
    assert [d["lang"] for d in shown] == ["en", "ar"]
    assert AuditLog.objects.filter(action="contract.pdf_stored").exists()


@needs_font
@OK_SIGNING
def test_each_signature_records_the_hash_of_the_agreement_pdf_both_saw():
    _, _, c = _signed_contract()
    sigs = list(Signature.objects.filter(contract=c))
    hashes = {s.document_sha256 for s in sigs}
    assert len(sigs) == 2 and len(hashes) == 1 and len(hashes.pop()) == 64
    assert sigs[0].document_sha256 == contracts.agreement_pdf_sha256(c)
    # the agreement PDF has no signature block, so it differs from the final stored file
    assert sigs[0].document_sha256 != c.documents[0]["sha256"]


@needs_font
@OK_SIGNING
def test_the_stored_pdf_is_never_replaced_and_downloads_for_parties_only():
    owner, provider_user, c = _signed_contract()
    before = [d["fileId"] for d in c.documents]
    assert [d["fileId"] for d in contracts.ensure_pdfs(c)] == before
    assert StoredFile.objects.filter(scope="document").count() == 2
    r = api(provider_user).get(f"/api/v1/contracts/{c.uuid}/pdf?lang=ar")
    assert r.status_code == 200 and r.json()["lang"] == "ar" and r.json()["url"]
    assert r.json()["sha256"] == c.documents[1]["sha256"]
    assert api(UserFactory()).get(f"/api/v1/contracts/{c.uuid}/pdf").status_code == 404
    other = StoredFile.objects.get(uuid=before[0])
    assert api(UserFactory()).get(f"/api/v1/files/{other.uuid}/download").status_code == 404


@OK_SIGNING
def test_an_unsigned_contract_has_no_pdf_yet():
    owner = UserFactory()
    provider_user, _ = make_provider()
    p = sent_proposal(make_request(owner), provider_user)
    _, c = decisions.accept(owner, p.uuid)
    c = contracts.send_for_signature(c, owner)
    assert api(owner).get(f"/api/v1/contracts/{c.uuid}/pdf").status_code == 404
    assert contracts.ensure_pdfs(c) == []


@OK_SIGNING
def test_signing_still_works_when_no_pdf_can_be_made(monkeypatch):
    def nofont():
        raise pdfmod.PdfUnavailable("none")

    monkeypatch.setattr(pdfmod, "_font_path", nofont)
    monkeypatch.setattr(pdfmod, "_is_latin", lambda text: False)  # force the image path
    owner, provider_user, c = _signed_contract()
    assert c.status == "active" and c.documents == []
    assert {s.document_sha256 for s in Signature.objects.filter(contract=c)} == {""}
    r = api(owner).get(f"/api/v1/contracts/{c.uuid}/pdf")
    assert r.status_code == 503


def test_contract_pdf_text_has_the_same_facts_as_the_html():
    c = active_contract(UserFactory(), make_provider()[0], title="Brand <site>")
    title, lines = contracts.pdf_lines(c, "en")
    joined = "\n".join(lines)
    assert title == "Brand <site>" and c.reference in joined and "Delivery" in joined
    assert contracts.content_hash(c) in joined
    _, no_sig = contracts.pdf_lines(c, "en", with_signatures=False)
    assert "Signatures" not in "\n".join(no_sig) and "Signatures" in joined


# ── task 8: hourly billing ──────────────────────────────────────────────────────
@pytest.fixture
def hourly():
    client = UserFactory()
    puser, _ = make_provider("hr")
    c = active_contract(
        client, puser, billing_mode="hourly", hourly_rate=Decimal("120.00"),
        weekly_cap_minutes=600, milestones=[{"name": "Hours", "amount": "1", "days": 0}],
    )  # fmt: skip
    return client, puser, c


def _approved_sheet(client, puser, c, minutes=90):
    day = timezone.localdate()
    api(puser).post(
        f"/api/v1/contracts/{c.uuid}/timesheets",
        {"date": day.isoformat(), "minutes": minutes, "description": "Worked"},
        format="json",
    )
    week = timesheets.week_start(day)
    timesheets.submit(puser, c.uuid, week)
    return timesheets.approve(client, c.uuid, week)


def test_an_approved_sheet_is_billed_from_the_funded_balance_once(hourly):
    client, puser, c = hourly
    ledger.fund_escrow("F-hr", payer_user=client, amount=Decimal("500.00"), currency="EGP")
    ts = _approved_sheet(client, puser, c)
    assert ts.amount == Decimal("180.00") and ts.billing_status == "pending"
    assert timesheets.bill(ts.pk) == "billed"
    assert timesheets.bill(ts.pk) == "billed"  # again: no second posting
    txn = LedgerTransaction.objects.get(reference=f"timesheet:{ts.uuid}")
    assert sum(e.debit for e in txn.entries.all()) == sum(e.credit for e in txn.entries.all())
    assert ledger.account_balance("client_funds", user=client) == Decimal("320.00")
    assert ledger.account_balance("provider_earnings", user=puser) == Decimal(
        "171.00"
    )  # 5% fee: the client is on the individual plan
    assert LedgerTransaction.objects.filter(reference=f"timesheet:{ts.uuid}").count() == 1
    ts.refresh_from_db()
    assert ts.billing_status == "billed"


def test_a_short_balance_posts_nothing_tells_the_client_and_retries_later(hourly):
    client, puser, c = hourly
    ts = _approved_sheet(client, puser, c)
    assert timesheets.bill(ts.pk) == "needs_funding"
    assert not LedgerTransaction.objects.filter(reference=f"timesheet:{ts.uuid}").exists()
    assert (
        PlatformNotification.objects.filter(user=client, type="timesheet.needs_funding").count()
        == 1
    )
    assert timesheets.bill(ts.pk) == "needs_funding"
    assert PlatformNotification.objects.filter(type="timesheet.needs_funding").count() == 1
    ledger.fund_escrow("F-late", payer_user=client, amount=Decimal("200.00"), currency="EGP")
    run = runner.execute("engagement.auto_approve_timesheets", {"run_key": "bill-1"})
    assert run is not None
    ts.refresh_from_db()
    assert ts.billing_status == "billed"


def test_the_billing_engine_runs_on_the_critical_queue_and_handles_the_event(hourly):
    from apps.engine import registry
    from apps.engine.subscriptions import SUBSCRIPTIONS

    assert registry.get("engagement.bill_timesheet").queue == "critical"
    assert SUBSCRIPTIONS["timesheet.billing_requested"] == ["engagement.bill_timesheet"]
    client, puser, c = hourly
    ledger.fund_escrow("F-ev", payer_user=client, amount=Decimal("500.00"), currency="EGP")
    ts = _approved_sheet(client, puser, c)
    import uuid

    runner.execute(
        "engagement.bill_timesheet",
        {"event_id": str(uuid.uuid4()), "payload": {"timesheet_id": str(ts.uuid)}},
    )
    ts.refresh_from_db()
    assert ts.billing_status == "billed"


def test_a_sheet_with_no_time_bills_nothing(hourly):
    client, puser, c = hourly
    ts = Timesheet.objects.create(
        contract=c, week_start=timesheets.week_start(timezone.localdate()), status="approved",
        billing_status="pending", amount=Decimal("0.00"),
    )  # fmt: skip
    assert timesheets.bill(ts.pk) == "none"


# ── task 10: continuity ─────────────────────────────────────────────────────────
@pytest.fixture
def world():
    client = UserFactory()
    puser, provider = make_provider()
    contract = active_contract(client, puser)
    project, ms = project_for(client, provider, contract=contract, amounts=("500.00", "300.00"))
    return client, puser, contract, project, ms


@mock.patch("apps.search.recruiter.enqueue_shortlist")
def test_a_guaranteed_contract_gets_the_short_shortlist_deadline(_enqueue, world, settings):
    client, _, contract, project, _ = world
    settings.REPLACEMENT_GUARANTEE_SLA_HOURS = 2
    settings.MATCH_SLA_HOURS = 6
    contract.replacement_guarantee = True
    contract.save(update_fields=["replacement_guarantee"])
    r = api(client).post(
        f"/api/v1/projects/{project.uuid}/end-contract",
        {"reason": "Not working out"},
        format="json",
    )
    assert r.status_code == 201
    mr = HandoverPack.objects.get().match_request
    assert timedelta(hours=1, minutes=55) < mr.sla_deadline - timezone.now() <= timedelta(hours=2)


@mock.patch("apps.search.recruiter.enqueue_shortlist")
def test_an_ordinary_contract_keeps_the_normal_deadline(_enqueue, world, settings):
    client, _, _, project, _ = world
    settings.MATCH_SLA_HOURS = 6
    api(client).post(
        f"/api/v1/projects/{project.uuid}/end-contract",
        {"reason": "Not working out"},
        format="json",
    )
    mr = HandoverPack.objects.get().match_request
    assert timedelta(hours=5, minutes=55) < mr.sla_deadline - timezone.now() <= timedelta(hours=6)


@mock.patch("apps.search.recruiter.enqueue_shortlist")
def test_the_pack_carries_call_decisions_and_the_funds_still_held(_enqueue, world):
    client, _, _, project, ms = world
    Milestone.objects.filter(pk=ms[0].pk).update(state="released", payment="released")
    CallRoom.objects.create(
        project=project, created_by=client, livekit_room="r-1", status="ended",
        ended_at=timezone.now(), recap_status="ready",
        recap={"decisions": ["Use the blue theme"], "action_items": [{"item": "Send logo"}]},
    )  # fmt: skip
    CallRoom.objects.create(  # a call whose recap is not ready adds nothing
        project=project, created_by=client, livekit_room="r-2", recap_status="needs_transcript"
    )
    api(client).post(
        f"/api/v1/projects/{project.uuid}/end-contract",
        {"reason": "Not working out"},
        format="json",
    )
    content = HandoverPack.objects.get().content
    assert [d["decisions"] for d in content["callDecisions"]] == [["Use the blue theme"]]
    assert content["callDecisions"][0]["actionItems"] == [{"item": "Send logo"}]
    assert [m["name"] for m in content["fundsHeld"]] == ["M1"]  # funded, not settled
    assert PlatformNotification.objects.filter(user=client, type="contract.funds_held").exists()


@mock.patch("apps.search.recruiter.enqueue_shortlist")
def test_nothing_held_means_no_funds_notice(_enqueue, world):
    client, _, _, project, ms = world
    Milestone.objects.filter(project=project).update(state="released", payment="released")
    api(client).post(
        f"/api/v1/projects/{project.uuid}/end-contract",
        {"reason": "Not working out"},
        format="json",
    )
    assert HandoverPack.objects.get().content["fundsHeld"] == []
    assert not PlatformNotification.objects.filter(type="contract.funds_held").exists()


# ── task 5 (final audit): real, selectable text in both languages ───────────────
@needs_font
@OK_SIGNING
def test_both_contract_pdfs_have_selectable_text_and_a_stable_hash():
    from tests.pdf_text import extract_text, has_arabic_phrase

    _, _, c = _signed_contract()
    for doc in c.documents:
        f = StoredFile.objects.get(uuid=doc["fileId"])
        data = storage.local_path(f.key).read_bytes()
        assert b"/Subtype /Image" not in data
        texts = extract_text(data)
        joined = "\n".join(texts)
        assert c.reference in joined and (c.content_sha256 or "") in joined
        if doc["lang"] == "ar":
            assert (
                b"/ToUnicode" in data
                and has_arabic_phrase(texts, "التوقيعات")
                and has_arabic_phrase(texts, "النسخة")
            )
        else:
            assert "Signatures" in joined and "Version" in joined
    # the same contract renders to the same bytes, so the stored hash is reproducible
    title, lines = contracts.pdf_lines(c, "ar")
    again = pdfmod.render_pdf(title, lines, rtl=True)
    assert hashlib.sha256(again).hexdigest() == c.documents[1]["sha256"]
    title, lines = contracts.pdf_lines(c, "en")
    assert hashlib.sha256(pdfmod.render_pdf(title, lines)).hexdigest() == c.documents[0]["sha256"]
