"""Proposals slice 1: draft, edit, send, withdraw, client view, permissions, throttle."""

import pytest
from django.core.cache import cache
from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import RefreshToken

from apps.core.models import AuditLog
from apps.engagement.models import ClientRequest, Proposal
from tests.factories import MembershipFactory, UserFactory

LIST = "/api/v1/freelancer/proposals"
LETTER = "I can deliver this redesign in three weeks with weekly demos."


@pytest.fixture(autouse=True)
def _fresh_cache():
    cache.clear()
    yield
    cache.clear()


class _Client(APIClient):
    """Unwraps the {success, data} envelope so tests read the payload directly."""

    def request(self, **kwargs):
        resp = super().request(**kwargs)
        raw = resp.json
        resp.json = lambda: (lambda b: b["data"] if isinstance(b, dict) and "data" in b else b)(
            raw()
        )
        return resp


def _client(user):
    c = _Client()
    c.credentials(HTTP_AUTHORIZATION=f"Bearer {RefreshToken.for_user(user).access_token}")
    return c


@pytest.fixture
def owner(db):
    return UserFactory()


@pytest.fixture
def freelancer(db):
    return UserFactory(role="freelancer")


@pytest.fixture
def other_freelancer(db):
    return UserFactory(role="freelancer")


@pytest.fixture
def req(owner):
    return ClientRequest.objects.create(
        owner_user=owner, reference="R-1", title="Shop redesign", status="matching"
    )


def _create(c, req, **extra):
    body = {"requestId": str(req.uuid), "coverLetter": LETTER, **extra}
    return c.post(LIST, body, format="json")


def _ready(c, req):
    r = _create(c, req, price="1500.00", currency="usd", timeline="3 weeks")
    assert r.status_code == 201, r.content
    return r.json()["id"]


def test_create_draft_has_no_guessed_price(freelancer, req):
    r = _create(_client(freelancer), req)
    assert r.status_code == 201
    body = r.json()
    assert body["status"] == "draft" and body["priceAmount"] is None and body["currency"] == ""


def test_price_without_currency_rejected(freelancer, req):
    assert _create(_client(freelancer), req, price="10").status_code == 400


def test_bad_inputs_rejected(freelancer, req):
    c = _client(freelancer)
    assert _create(c, req, coverLetter="x" * 8001).status_code == 400
    assert _create(c, req, price="-5", currency="USD").status_code == 400
    assert _create(c, req, price="5", currency="DOLLARS").status_code == 400


def test_non_freelancer_cannot_create(owner, req):
    other_client = UserFactory()
    assert _create(_client(other_client), req).status_code == 403


def test_unknown_or_private_request_is_404(freelancer, owner):
    draft = ClientRequest.objects.create(owner_user=owner, reference="R-2", title="t")
    assert _create(_client(freelancer), draft).status_code == 404


def test_cannot_propose_on_own_request(owner, req):
    owner.role = "freelancer"
    owner.save()
    assert _create(_client(owner), req).status_code == 400


def test_one_live_proposal_per_request(freelancer, req):
    c = _client(freelancer)
    assert _create(c, req).status_code == 201
    assert _create(c, req).status_code == 400


def test_edit_draft_then_send_audits(freelancer, req):
    c = _client(freelancer)
    pid = _create(c, req).json()["id"]
    assert c.post(f"{LIST}/{pid}/send").status_code == 400  # no price yet
    r = c.patch(f"{LIST}/{pid}", {"price": "900", "currency": "EGP"}, format="json")
    assert r.status_code == 200
    sent = c.post(f"{LIST}/{pid}/send")
    assert sent.status_code == 200 and sent.json()["status"] == "sent"
    assert sent.json()["sentAt"]
    assert AuditLog.objects.filter(action="proposal.sent", resource_id=pid).count() == 1
    # sent proposals are frozen; second send does not duplicate
    assert c.patch(f"{LIST}/{pid}", {"price": "1"}, format="json").status_code == 409
    assert c.post(f"{LIST}/{pid}/send").status_code == 409
    assert AuditLog.objects.filter(action="proposal.sent").count() == 1


def test_send_needs_letter(freelancer, req):
    c = _client(freelancer)
    pid = c.post(
        LIST, {"requestId": str(req.uuid), "price": "5", "currency": "USD"}, format="json"
    ).json()["id"]
    assert c.post(f"{LIST}/{pid}/send").status_code == 400


def test_send_blocked_when_request_closed(freelancer, req):
    c = _client(freelancer)
    pid = _ready(c, req)
    req.status = "closed"
    req.save()
    assert c.post(f"{LIST}/{pid}/send").status_code == 409


def test_withdraw_then_redo(freelancer, req):
    c = _client(freelancer)
    pid = _ready(c, req)
    c.post(f"{LIST}/{pid}/send")
    r = c.post(f"{LIST}/{pid}/withdraw")
    assert r.status_code == 200 and r.json()["status"] == "withdrawn"
    assert c.post(f"{LIST}/{pid}/withdraw").status_code == 409
    assert _create(c, req).status_code == 201  # withdrawn does not block a new one


def test_list_returns_only_own(freelancer, other_freelancer, req):
    _ready(_client(freelancer), req)
    mine = _client(freelancer).get(LIST).json()
    assert mine["count"] == 1 and mine["results"][0]["opportunityTitle"] == "Shop redesign"
    assert _client(other_freelancer).get(LIST).json()["count"] == 0


def test_idor_other_freelancer_gets_404(freelancer, other_freelancer, req):
    pid = _ready(_client(freelancer), req)
    c = _client(other_freelancer)
    assert c.get(f"{LIST}/{pid}").status_code == 404
    assert (
        c.patch(f"{LIST}/{pid}", {"price": "1", "currency": "USD"}, format="json").status_code
        == 404
    )
    assert c.post(f"{LIST}/{pid}/send").status_code == 404
    assert c.post(f"{LIST}/{pid}/withdraw").status_code == 404
    assert Proposal.objects.get(uuid=pid).status == "draft"


def test_requires_auth(api_client, req):
    assert api_client.get(LIST).status_code in (401, 403)
    assert api_client.get("/api/v1/org/proposals").status_code in (401, 403)


def test_client_sees_only_sent_to_own_request(freelancer, other_freelancer, owner, req):
    f = _client(freelancer)
    draft_id = _ready(f, req)
    org_view = _client(owner).get("/api/v1/org/proposals").json()
    assert org_view["count"] == 0  # drafts are private
    f.post(f"{LIST}/{draft_id}/send")
    body = _client(owner).get("/api/v1/org/proposals").json()
    assert body["count"] == 1
    item = body["results"][0]
    assert item["price"] == "1500.00" and item["currency"] == "USD"
    assert "freelancer" not in item and "email" not in str(item)
    # another client, and another freelancer, see nothing
    assert _client(UserFactory()).get("/api/v1/org/proposals").json()["count"] == 0
    # withdrawn disappears for the client
    f.post(f"{LIST}/{draft_id}/withdraw")
    assert _client(owner).get("/api/v1/org/proposals").json()["count"] == 0


def test_org_member_sees_org_request_proposals(freelancer):
    m = MembershipFactory()
    r = ClientRequest.objects.create(
        organization=m.organization, reference="R-3", title="Org job", status="quoted"
    )
    f = _client(freelancer)
    pid = _ready(f, r)
    f.post(f"{LIST}/{pid}/send")
    assert _client(m.user).get("/api/v1/org/proposals").json()["count"] == 1


def test_create_throttle(freelancer, req, monkeypatch):
    from rest_framework.throttling import ScopedRateThrottle

    monkeypatch.setattr(
        ScopedRateThrottle, "THROTTLE_RATES", {"proposal_write": "2/min"}, raising=False
    )
    c = _client(freelancer)
    codes = [c.post(LIST, {}, format="json").status_code for _ in range(3)]
    assert codes == [400, 400, 429]
    assert c.get(LIST).status_code == 200  # reads are not throttled by the write scope
