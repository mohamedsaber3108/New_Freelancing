"""Spec 15 task 7 (screen): the marketing preferences answer says whether WhatsApp messages can be
sent at all, so the settings screen can hide the switch. The field is read only."""

import pytest

pytestmark = pytest.mark.django_db
URL = "/api/v1/privacy/marketing-preferences"


def _enabled(client):
    return client.get(URL).json()["data"]["whatsappEnabled"]


def test_hidden_by_default(auth_client):
    assert _enabled(auth_client) is False


def test_on_only_when_both_whatsapp_flags_are_on(auth_client, settings):
    settings.WHATSAPP_ENABLED = True
    settings.LIFECYCLE_WHATSAPP_ENABLED = False
    assert _enabled(auth_client) is False
    settings.WHATSAPP_ENABLED = False
    settings.LIFECYCLE_WHATSAPP_ENABLED = True
    assert _enabled(auth_client) is False
    settings.WHATSAPP_ENABLED = True
    assert _enabled(auth_client) is True


def test_the_field_cannot_be_written_and_the_consent_round_trips(auth_client, settings):
    settings.WHATSAPP_ENABLED = settings.LIFECYCLE_WHATSAPP_ENABLED = True
    res = auth_client.put(
        URL,
        {"email": True, "push": False, "whatsapp": True, "whatsappEnabled": False},
        format="json",
    )
    assert res.status_code == 200
    assert res.json()["data"]["whatsapp"] is True and res.json()["data"]["whatsappEnabled"] is True
    assert auth_client.get(URL).json()["data"]["whatsapp"] is True
