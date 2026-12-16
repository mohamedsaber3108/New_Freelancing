"""Spec 08 tasks 1 to 5: proposal decisions, offers, clause library, signing, versions."""

from datetime import timedelta

import pytest
from django.core.cache import cache
from django.test import override_settings
from django.utils import timezone

from apps.engagement import contracts, decisions
from apps.engagement.models import (
    ChangeRequest,
    Clause,
    ContractRecord,
    ContractTemplate,
    Proposal,
    Signature,
)
from apps.engine import runner
from apps.platform.models import Conversation, Message, PlatformNotification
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


@pytest.fixture
def owner():
    return UserFactory()


# ── task 1: proposal decisions ───────────────────────────────────────────────────
def test_accept_drafts_a_contract_closes_the_request_and_politely_releases_the_rest(owner):
    req = make_request(owner)
    f1, f2 = UserFactory(role="freelancer"), UserFactory(role="freelancer")
    p1, p2 = sent_proposal(req, f1), sent_proposal(req, f2, price="900.00")
    r = api(owner).post(f"/api/v1/org/proposals/{p1.uuid}/accept")
    assert r.status_code == 201, r.content
    body = r.json()
    assert body["status"] == "accepted" and body["contract"]["status"] == "draft"
    assert body["contract"]["value"] == "1500.00" and body["contract"]["currency"] == "EGP"
    p1.refresh_from_db(), p2.refresh_from_db(), req.refresh_from_db()
    assert p2.status == "not_selected" and req.status == "approved"
    assert PlatformNotification.objects.filter(user=f1, type="proposal.accepted").exists()
    note = PlatformNotification.objects.get(user=f2, type="proposal.not_selected")
    assert note.data["titleAr"]  # Arabic text travels with the notification


def test_only_the_request_owner_decides_and_a_second_accept_is_refused(owner):
    req = make_request(owner)
    p = sent_proposal(req, UserFactory(role="freelancer"))
    stranger = api(UserFactory())
    assert stranger.post(f"/api/v1/org/proposals/{p.uuid}/accept").status_code == 404
    assert (
        stranger.post(f"/api/v1/org/proposals/{p.uuid}/decline", {}, format="json").status_code
        == 404
    )
    assert api(owner).post(f"/api/v1/org/proposals/{p.uuid}/accept").status_code == 201
    assert api(owner).post(f"/api/v1/org/proposals/{p.uuid}/accept").status_code == 409
    assert ContractRecord.objects.count() == 1


def test_a_draft_proposal_is_invisible_to_the_client(owner):
    req = make_request(owner)
    p = sent_proposal(req, UserFactory(role="freelancer"))
    Proposal.objects.filter(pk=p.pk).update(status="draft")
    assert api(owner).post(f"/api/v1/org/proposals/{p.uuid}/accept").status_code == 404


def test_shortlist_then_decline_with_reason_notifies_the_freelancer(owner):
    req = make_request(owner)
    freelancer = UserFactory(role="freelancer")
    p = sent_proposal(req, freelancer)
    c = api(owner)
    assert c.post(f"/api/v1/org/proposals/{p.uuid}/shortlist").json()["status"] == "shortlisted"
    r = c.post(f"/api/v1/org/proposals/{p.uuid}/decline", {"reason": "Too slow"}, format="json")
    assert r.json()["status"] == "rejected" and r.json()["decisionReason"] == "Too slow"
    assert PlatformNotification.objects.filter(user=freelancer, type="proposal.declined").exists()
    assert c.post(f"/api/v1/org/proposals/{p.uuid}/shortlist").status_code == 409


def test_send_sets_the_expiry_and_the_expiry_engine_expires_old_proposals(owner):
    req = make_request(owner)
    p = sent_proposal(req, UserFactory(role="freelancer"))
    keep = sent_proposal(req, UserFactory(role="freelancer"))
    Proposal.objects.filter(pk=p.pk).update(expires_at=timezone.now() - timedelta(minutes=1))
    run = runner.execute("engagement.expire_proposals", {"run_key": "t1"})
    assert run.status == "succeeded" and run.result == {"expired": 1}
    p.refresh_from_db(), keep.refresh_from_db()
    assert p.status == "expired" and keep.status == "sent"


def test_freelancer_send_endpoint_stamps_expires_at(owner):
    freelancer = UserFactory(role="freelancer")
    req = make_request(owner)
    c = api(freelancer)
    r = c.post(
        "/api/v1/freelancer/proposals",
        {"requestId": str(req.uuid), "coverLetter": "x" * 30, "price": "100", "currency": "EGP"},
        format="json",
    )
    r = c.post(f"/api/v1/freelancer/proposals/{r.json()['id']}/send")
    assert r.status_code == 200
    p = Proposal.objects.get()
    assert timedelta(days=13) < p.expires_at - p.sent_at <= timedelta(days=14)


# ── task 2: custom offers ────────────────────────────────────────────────────────
OFFER = {
    "title": "Logo pack",
    "scope": "Three logo options",
    "milestones": [{"name": "Concepts", "amount": "300.00", "days": 5}],
    "currency": "EGP",
    "delivery_days": 10,
    "revisions": 3,
}


def _chat(*users):
    c = Conversation.objects.create(title="Chat")
    c.members.add(*users)
    return c


def test_offer_in_chat_accept_makes_a_contract_ready_to_sign(owner):
    provider_user, _ = make_provider()
    chat = _chat(owner, provider_user)
    r = api(provider_user).post(f"/api/v1/offers/conversations/{chat.uuid}", OFFER, format="json")
    assert r.status_code == 201, r.content
    msg = Message.objects.get(uuid=r.json()["id"])
    assert msg.kind == "offer" and msg.payload["offer"]["total"] == "300.00"
    # the sender cannot answer their own offer; a stranger cannot see it
    assert api(provider_user).post(f"/api/v1/offers/{msg.uuid}/accept").status_code == 403
    assert api(UserFactory()).post(f"/api/v1/offers/{msg.uuid}/accept").status_code == 404
    r = api(owner).post(f"/api/v1/offers/{msg.uuid}/accept")
    assert r.status_code == 201 and r.json()["next"] == "sign"
    assert r.json()["contract"]["status"] == "pending_signatures"
    assert r.json()["contract"]["revisionsIncluded"] == 3
    assert api(owner).post(f"/api/v1/offers/{msg.uuid}/accept").status_code == 409
    msg.refresh_from_db()
    assert msg.payload["offer"]["status"] == "accepted"


def test_offer_validation_and_decline(owner):
    provider_user, _ = make_provider()
    chat = _chat(owner, provider_user)
    bad = {**OFFER, "milestones": []}
    assert (
        api(provider_user)
        .post(f"/api/v1/offers/conversations/{chat.uuid}", bad, format="json")
        .status_code
        == 400
    )
    assert (
        api(owner)
        .post(f"/api/v1/offers/conversations/{chat.uuid}", OFFER, format="json")
        .status_code
        == 403
    )
    r = api(provider_user).post(f"/api/v1/offers/conversations/{chat.uuid}", OFFER, format="json")
    assert (
        api(owner).post(f"/api/v1/offers/{r.json()['id']}/decline").json()["status"] == "declined"
    )
    assert ContractRecord.objects.count() == 0


# ── task 3: clause library ───────────────────────────────────────────────────────
def test_clause_library_is_seeded_and_every_clause_is_marked_for_legal_review():
    t = ContractTemplate.objects.get(code="SERVICES")
    assert t.status == "draft"
    rows = list(Clause.objects.filter(template=t))
    assert len(rows) >= 8
    assert all(c.legal_status == "LEGAL_REVIEW_REQUIRED" for c in rows)
    assert all(
        "LEGAL_REVIEW_REQUIRED" in c.body_en and "LEGAL_REVIEW_REQUIRED" in c.body_ar for c in rows
    )


def test_assembled_contract_is_flagged_and_prints_the_draft_banner(owner):
    provider_user, _ = make_provider()
    c = contracts.create_contract(
        client=owner, provider_user=provider_user, title="Site", scope=["Build"],
        milestones=[{"name": "All", "amount": "100", "days": 3}], currency="EGP",
    )  # fmt: skip
    assert c.legal_review_required and all(x["legal_review_required"] for x in c.content)
    codes = [x["code"] for x in c.content]
    assert "SCOPE" in codes and "IP_TRANSFER" in codes and "HOURLY" not in codes
    en, ar = contracts.render_html(c, "en"), contracts.render_html(c, "ar")
    assert 'dir="ltr"' in en and "not final legal text" in en
    assert 'dir="rtl"' in ar and 'lang="ar"' in ar and "LEGAL_REVIEW_REQUIRED" in ar


def test_rendered_html_escapes_user_text(owner):
    provider_user, _ = make_provider()
    c = contracts.create_contract(
        client=owner, provider_user=provider_user, title="<script>alert(1)</script>",
        scope=["<img src=x onerror=alert(1)>"],
        milestones=[{"name": "<b>x</b>", "amount": "10", "days": 1}], currency="EGP",
    )  # fmt: skip
    html = contracts.render_html(c, "en")
    assert "<script>" not in html and "<img" not in html and "<b>x</b>" not in html


def test_a_contract_without_milestones_or_with_a_bad_ip_rule_is_refused(owner):
    provider_user, _ = make_provider()
    with pytest.raises(contracts.ContractRefused):
        contracts.create_contract(
            client=owner, provider_user=provider_user, title="x", scope=["s"], milestones=[],
            currency="EGP",
        )  # fmt: skip
    with pytest.raises(contracts.ContractRefused):
        contracts.create_contract(
            client=owner, provider_user=provider_user, title="x", scope=["s"],
            milestones=[{"name": "a", "amount": "1"}], currency="EGP", ip_transfer="whatever",
        )  # fmt: skip


# ── task 5: signing ──────────────────────────────────────────────────────────────
def _pending(owner, provider_user):
    p = sent_proposal(make_request(owner), provider_user)
    _, c = decisions.accept(owner, p.uuid)
    return contracts.send_for_signature(c, owner)


def test_signing_needs_step_up_and_approved_clauses(owner):
    provider_user, _ = make_provider()
    c = _pending(owner, provider_user)
    url = f"/api/v1/contracts/{c.uuid}/sign"
    r = api(owner).post(url)
    assert r.status_code == 403 and r.json()["code"] == "STEP_UP_REQUIRED"
    r = api(owner).post(url, **stepped(owner))
    assert r.status_code == 409 and r.json()["code"] == "CLAUSES_NOT_APPROVED"
    assert Signature.objects.count() == 0


@OK_SIGNING
def test_both_sign_then_the_contract_is_active_with_a_hash_and_a_finance_summary(owner):
    provider_user, _ = make_provider()
    c = _pending(owner, provider_user)
    url = f"/api/v1/contracts/{c.uuid}/sign"
    assert api(UserFactory()).post(url, **stepped(owner)).status_code == 404  # not a party
    r = api(owner).post(
        url, HTTP_USER_AGENT="TestAgent/1", REMOTE_ADDR="203.0.113.9", **stepped(owner)
    )
    assert r.status_code == 200 and r.json()["status"] == "pending_signatures"
    assert api(owner).post(url, **stepped(owner)).status_code == 409  # one signature per side
    r = api(provider_user).post(url, **stepped(provider_user))
    assert r.json()["status"] == "active"
    c.refresh_from_db()
    sigs = list(Signature.objects.filter(contract=c).order_by("signed_at"))
    assert [s.role for s in sigs] == ["client", "provider"]
    assert sigs[0].ip == "203.0.113.9" and sigs[0].user_agent == "TestAgent/1"
    assert sigs[0].content_sha256 == c.content_sha256 == contracts.content_hash(c)
    assert len(c.content_sha256) == 64 and sigs[0].step_up_ref
    assert c.finance_contract.total == c.value_amount and c.finance_contract.status == "signed"
    assert [d["lang"] for d in r.json()["pdf"]] in (["en", "ar"], [])  # [] only without a font


@OK_SIGNING
def test_changed_text_after_sending_cannot_be_signed(owner):
    provider_user, _ = make_provider()
    c = _pending(owner, provider_user)
    ContractRecord.objects.filter(pk=c.pk).update(value_amount="9999.00")
    r = api(owner).post(f"/api/v1/contracts/{c.uuid}/sign", **stepped(owner))
    assert r.status_code == 409 and Signature.objects.count() == 0


def test_contract_reads_are_scoped_and_the_document_is_sandboxed(owner):
    provider_user, _ = make_provider()
    c = _pending(owner, provider_user)
    assert api(owner).get(f"/api/v1/contracts/{c.uuid}").status_code == 200
    assert api(provider_user).get(f"/api/v1/contracts/{c.uuid}").status_code == 200
    assert api(UserFactory()).get(f"/api/v1/contracts/{c.uuid}").status_code == 404
    assert api(UserFactory()).get(f"/api/v1/contracts/{c.uuid}/document").status_code == 404
    r = api(owner).get(f"/api/v1/contracts/{c.uuid}/document?lang=ar")
    assert r.status_code == 200 and "sandbox" in r["Content-Security-Policy"]
    assert b'dir="rtl"' in r.content


def test_contract_list_query_count(owner, django_assert_max_num_queries):
    provider_user, _ = make_provider()
    for _i in range(4):
        active_contract(owner, provider_user)
    with django_assert_max_num_queries(12):
        r = api(owner).get("/api/v1/contracts")
    assert r.status_code == 200 and r.json()["count"] == 4


# ── task 4: versions through change requests ─────────────────────────────────────
@OK_SIGNING
def test_new_version_from_an_approved_change_request_supersedes_the_old_one(owner):
    provider_user, provider = make_provider()
    c = _pending(owner, provider_user)
    api(owner).post(f"/api/v1/contracts/{c.uuid}/sign", **stepped(owner))
    api(provider_user).post(f"/api/v1/contracts/{c.uuid}/sign", **stepped(provider_user))
    c.refresh_from_db()
    project, _ = project_for(owner, provider, contract=c, funded=False)
    cr = ChangeRequest.objects.create(project=project, title="More pages", status="pending")
    body = {
        "changeRequestId": str(cr.uuid),
        "milestones": [{"name": "Delivery", "amount": "1800.00", "days": 21}],
    }
    url = f"/api/v1/contracts/{c.uuid}/versions"
    assert api(owner).post(url, body, format="json").status_code == 409  # not approved yet
    r = api(owner).post(
        f"/api/v1/projects/{project.uuid}/change-requests/{cr.uuid}/decide",
        {"decision": "approved"},
        format="json",
    )
    assert r.status_code == 200
    assert (
        api(provider_user)
        .post(
            f"/api/v1/projects/{project.uuid}/change-requests/{cr.uuid}/decide",
            {"decision": "approved"},
            format="json",
        )
        .status_code
        == 403
    )
    r = api(owner).post(url, body, format="json")
    assert r.status_code == 201, r.content
    v2 = ContractRecord.objects.get(uuid=r.json()["id"])
    assert v2.version == 2 and v2.parent_id == c.pk and v2.value_amount == 1800
    assert api(owner).post(url, body, format="json").status_code == 409  # one waiting version
    d = api(owner).get(f"/api/v1/contracts/{v2.uuid}/diff").json()
    assert d["value"] == {"before": "1500.00", "after": "1800.00"}
    with override_settings(CONTRACT_ALLOW_UNREVIEWED_SIGNING=True):
        contracts.send_for_signature(v2, owner)
        api(owner).post(f"/api/v1/contracts/{v2.uuid}/sign", **stepped(owner))
        api(provider_user).post(f"/api/v1/contracts/{v2.uuid}/sign", **stepped(provider_user))
    c.refresh_from_db(), project.refresh_from_db()
    assert c.status == "superseded" and project.contract_id == v2.pk
    live = project.milestones.get()  # the version is applied to the live milestone
    assert (live.name, live.amount) == ("Delivery", 1800) and project.budget_amount == 1800


# ── funding hook ─────────────────────────────────────────────────────────────────
def test_funding_uses_the_server_price_and_only_after_signing(owner):
    provider_user, _ = make_provider()
    c = _pending(owner, provider_user)
    assert api(owner).post(f"/api/v1/contracts/{c.uuid}/fund").status_code == 409
    ContractRecord.objects.filter(pk=c.pk).update(status="pending_signatures")
    c = active_contract(owner, provider_user)
    c = contracts.ContractRecord.objects.get(pk=c.pk)
    with override_settings(CONTRACT_ALLOW_UNREVIEWED_SIGNING=True):
        contracts._activate(c)
    r = api(owner).post(f"/api/v1/contracts/{c.uuid}/fund")
    assert r.status_code == 201, r.content
    checkout = r.json()["checkout"]
    assert checkout["total"] == 1000.0 and checkout["currency"] == "EGP"
    assert api(provider_user).post(f"/api/v1/contracts/{c.uuid}/fund").status_code == 403


def test_admin_lets_counsel_edit_clauses_but_signatures_are_read_only():
    from django.contrib import admin

    from apps.engagement.models import Signature

    assert ContractTemplate in admin.site._registry and Clause not in admin.site._registry
    sig_admin = admin.site._registry[Signature]
    assert not sig_admin.has_add_permission(None)
    assert not sig_admin.has_change_permission(None)
    assert not sig_admin.has_delete_permission(None)
