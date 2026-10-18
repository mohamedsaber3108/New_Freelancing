"""P6: calendar/documents/data-room return real ownership-scoped data (no longer empty shells)."""

from datetime import date, timedelta

import pytest
from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import RefreshToken

from tests.factories import UserFactory

pytestmark = pytest.mark.integration


def _auth(user):
    c = APIClient()
    c.credentials(HTTP_AUTHORIZATION=f"Bearer {RefreshToken.for_user(user).access_token}")
    return c


def test_calendar_returns_user_events(db):
    from apps.platform.models import CalendarEvent

    user = UserFactory()
    CalendarEvent.objects.create(
        user=user,
        title="Kickoff",
        kind="meeting",
        date=date.today() + timedelta(days=1),
        start="10:00",
        end="11:00",
        attendees=["A", "B"],
    )
    data = _auth(user).get("/api/v1/platform/calendar").json()["data"]
    assert len(data["events"]) == 1
    ev = data["events"][0]
    assert ev["title"] == "Kickoff" and ev["kind"] == "meeting"
    assert set(ev.keys()) == {
        "id",
        "title",
        "kind",
        "date",
        "start",
        "end",
        "project",
        "attendees",
        "location",
        "note",
    }


def test_calendar_is_ownership_scoped(db):
    from apps.platform.models import CalendarEvent

    owner = UserFactory()
    other = UserFactory()
    CalendarEvent.objects.create(user=owner, title="Private", date=date.today())
    assert _auth(other).get("/api/v1/platform/calendar").json()["data"]["events"] == []


def test_documents_returns_folders_files_tags(db):
    from apps.platform.models import Document, DocumentFolder

    user = UserFactory()
    folder = DocumentFolder.objects.create(user=user, name="Contracts")
    Document.objects.create(
        user=user,
        folder=folder,
        name="SOW.pdf",
        doc_type="pdf",
        size="180 KB",
        tags=["contract", "sow"],
        owner_name="Me",
    )
    data = _auth(user).get("/api/v1/platform/documents").json()["data"]
    assert len(data["folders"]) == 1 and data["folders"][0]["count"] == 1
    assert set(data["tags"]) == {"contract", "sow"}
    assert len(data["files"]) == 1
    f = data["files"][0]
    assert f["folder"] == "Contracts" and f["type"] == "pdf"


def test_data_room_returns_real_room(db):
    from apps.platform.models import DataRoom

    user = UserFactory()
    DataRoom.objects.create(
        user=user,
        project="Checkout rebuild",
        status="active",
        expires_at=date.today() + timedelta(days=30),
        download_control="watermarked",
        files=[{"id": "f1", "name": "Arch.pdf", "classification": "conf", "size": "2 MB"}],
        roles=[{"role": "Client", "access": "view", "members": 2}],
    )
    data = _auth(user).get("/api/v1/platform/data-room").json()["data"]
    assert data["project"] == "Checkout rebuild"
    assert data["status"] == "active" and data["downloadControl"] == "watermarked"
    assert len(data["files"]) == 1 and len(data["roles"]) == 1


def test_data_room_empty_when_none(db):
    user = UserFactory()
    data = _auth(user).get("/api/v1/platform/data-room").json()["data"]
    assert data["status"] == "closed" and data["files"] == []
