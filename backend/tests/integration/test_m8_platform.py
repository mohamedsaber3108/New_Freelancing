"""M8 integration: platform shared layer + freelancer growth/CRM surface contracts."""
import pytest
from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import RefreshToken

from tests.factories import UserFactory

pytestmark = pytest.mark.integration


def _auth(user):
    c = APIClient()
    c.credentials(HTTP_AUTHORIZATION=f"Bearer {RefreshToken.for_user(user).access_token}")
    return c


def test_platform_read_surfaces_require_auth(db):
    api = APIClient()
    for path in ("/api/v1/platform/notifications", "/api/v1/platform/calendar",
                 "/api/v1/freelancer/overview", "/api/v1/platform/system-status"):
        assert api.get(path).status_code == 401


def test_notification_preferences_get_and_save(db):
    user = UserFactory()
    api = _auth(user)
    got = api.get("/api/v1/platform/notification-preferences").json()["data"]
    assert "channels" in got and "digest" in got and "quietHours" in got
    saved = api.post("/api/v1/platform/notification-preferences",
                     {"digest": "weekly"}, format="json").json()["data"]
    assert saved["digest"] == "weekly"


def test_profile_privacy_ai_memory_roundtrip(db):
    user = UserFactory()
    api = _auth(user)
    api.post("/api/v1/platform/profile-settings", {"headline": "Senior dev"}, format="json")
    assert api.get("/api/v1/platform/profile-settings").json()["data"]["headline"] == "Senior dev"

    api.post("/api/v1/platform/privacy", {"showEarnings": True}, format="json")
    assert api.get("/api/v1/platform/privacy").json()["data"]["showEarnings"] is True

    mem = api.get("/api/v1/platform/ai-memory").json()["data"]
    assert "enabled" in mem and "scopes" in mem


def test_notifications_flow(db):
    from apps.platform.models import PlatformNotification
    user = UserFactory()
    n = PlatformNotification.objects.create(user=user, category="system", title="Welcome",
                                            body="Hi")
    api = _auth(user)
    assert len(api.get("/api/v1/platform/notifications").json()["data"]["results"]) == 1
    upd = api.post("/api/v1/platform/notification-update",
                   {"id": str(n.uuid), "read": True}, format="json").json()["data"]
    assert upd["read"] is True
    api.post("/api/v1/platform/notification-read-all", {}, format="json")


def test_support_ticket_open(db):
    user = UserFactory()
    api = _auth(user)
    data = api.get("/api/v1/platform/support").json()["data"]
    assert "articles" in data and "faqs" in data and "tickets" in data
    ticket = api.post("/api/v1/platform/ticket-open",
                      {"subject": "Help", "category": "billing", "priority": "high",
                       "body": "Question"}, format="json").json()["data"]
    assert ticket["subject"] == "Help" and ticket["status"] == "open"


def test_system_status_shape(db):
    data = _auth(UserFactory()).get("/api/v1/platform/system-status").json()["data"]
    assert data["overall"] == "operational"
    assert len(data["services"]) >= 1


def test_calendar_documents_dataroom_empty_but_valid(db):
    api = _auth(UserFactory())
    cal = api.get("/api/v1/platform/calendar").json()["data"]
    assert set(cal.keys()) == {"month", "today", "events", "availability", "bookings"}
    docs = api.get("/api/v1/platform/documents").json()["data"]
    assert set(docs.keys()) == {"folders", "tags", "files"}
    dr = api.get("/api/v1/platform/data-room").json()["data"]
    assert "downloadControl" in dr


def test_freelancer_overview_and_growth(db):
    from apps.talent.models import Provider
    user = UserFactory(role="freelancer")
    Provider.objects.create(owner_user=user, provider_type="freelancer", slug="ada",
                            name="Ada Dev", rating=4.8, completed_projects=12)
    api = _auth(user)
    ov = api.get("/api/v1/freelancer/overview").json()["data"]
    for key in ("headline", "metrics", "activeProjects", "availability", "reputationScore"):
        assert key in ov
    growth = api.get("/api/v1/freelancer/growth").json()["data"]
    assert "position" in growth
    settings = api.get("/api/v1/freelancer/settings").json()["data"]
    assert settings["profile"]["displayName"] == "Ada Dev"


def test_freelancer_leads_and_clients(db):
    from apps.platform.models import ClientRecord, Lead
    user = UserFactory(role="freelancer")
    Lead.objects.create(owner_user=user, name="Prospect", stage="qualified", value=5000)
    ClientRecord.objects.create(owner_user=user, name="Acme", projects=3, lifetime_value=30000)
    api = _auth(user)
    assert len(api.get("/api/v1/freelancer/leads").json()["data"]["results"]) == 1
    assert len(api.get("/api/v1/freelancer/clients").json()["data"]["results"]) == 1


def test_freelancer_agent_and_opportunity_action(db):
    user = UserFactory(role="freelancer")
    api = _auth(user)
    msg = api.post("/api/v1/freelancer/agent", {"prompt": "How do I price?"},
                   format="json").json()["data"]
    assert msg["role"] == "assistant"
    act = api.post("/api/v1/freelancer/opportunities/action",
                   {"id": "opp1", "action": "save"}, format="json").json()["data"]
    assert act["status"] == "saved"


def test_freelancer_retainers(db):
    from apps.billing.models import Retainer
    from apps.talent.models import Provider
    from decimal import Decimal
    user = UserFactory(role="freelancer")
    provider = Provider.objects.create(owner_user=user, provider_type="freelancer", slug="ada",
                                       name="Ada Dev")
    Retainer.objects.create(provider=provider, client_name="Acme",
                            monthly_amount=Decimal("4000"), hours_included=40, hours_used=42,
                            overage_rate=Decimal("100"), status="active")
    rows = _auth(user).get("/api/v1/freelancer/retainers").json()["data"]["results"]
    assert len(rows) == 1
    assert rows[0]["monthlyValue"] == 4000.0
    assert rows[0]["overageHours"] == 2
