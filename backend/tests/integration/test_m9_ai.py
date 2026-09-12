"""M9 integration: AI surface endpoints (messages/suggestions/reply) + freelancer agent."""
import pytest
from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import RefreshToken

from tests.factories import UserFactory

pytestmark = pytest.mark.integration


def _auth(user):
    c = APIClient()
    c.credentials(HTTP_AUTHORIZATION=f"Bearer {RefreshToken.for_user(user).access_token}")
    return c


def test_ai_endpoints_require_auth(db):
    api = APIClient()
    assert api.get("/api/v1/ai/messages").status_code == 401
    assert api.get("/api/v1/ai/suggestions").status_code == 401


def test_ai_reply_persists_and_returns_message(db):
    user = UserFactory()
    api = _auth(user)
    resp = api.post("/api/v1/ai/reply", {"prompt": "How should I price my project?"},
                    format="json")
    assert resp.status_code == 200
    msg = resp.json()["data"]
    assert msg["role"] == "assistant"
    assert "pricing" in msg["content"].lower() or "rate" in msg["content"].lower()
    assert "at" in msg

    # The exchange is now in the message history (user + assistant turns).
    history = api.get("/api/v1/ai/messages").json()["data"]["results"]
    assert len(history) == 2
    assert history[0]["role"] == "user"
    assert history[1]["role"] == "assistant"


def test_ai_suggestions_grounded_in_context(db):
    from apps.talent.models import Provider
    user = UserFactory(role="freelancer")
    # New provider with no rate and no reviews -> should get pricing + reputation suggestions.
    Provider.objects.create(owner_user=user, provider_type="freelancer", slug="ada",
                            name="Ada Dev", review_count=0)
    api = _auth(user)
    suggestions = api.get("/api/v1/ai/suggestions").json()["data"]["results"]
    kinds = {s["kind"] for s in suggestions}
    assert suggestions  # non-empty for a provider with gaps
    for s in suggestions:
        assert set(s.keys()) == {"id", "kind", "title", "detail", "confidence", "impact"}
        assert s["kind"] in ("recommendation", "action", "automation", "approval_required")


def test_ai_suggestions_empty_valid_for_plain_user(db):
    user = UserFactory()  # not a provider -> no provider-specific suggestions
    suggestions = _auth(user).get("/api/v1/ai/suggestions").json()["data"]["results"]
    assert suggestions == []


def test_freelancer_agent_uses_ai_layer(db):
    user = UserFactory(role="freelancer")
    resp = _auth(user).post("/api/v1/freelancer/agent",
                            {"prompt": "Help me write a proposal"}, format="json")
    assert resp.status_code == 200
    msg = resp.json()["data"]
    assert msg["role"] == "assistant"
    assert "proposal" in msg["content"].lower()
    assert "actions" in msg
