"""Phase 14 — export storage abstraction (inline default, S3 gated, safe fallback)."""

from __future__ import annotations

import pytest

from apps.legal import enforcement
from apps.legal.export_storage import (
    InlineStorageProvider,
    S3StorageProvider,
    export_storage_status,
    get_export_storage,
)
from apps.legal.models import DataExportRequest

pytestmark = pytest.mark.django_db


@pytest.fixture
def user(django_user_model):
    return django_user_model.objects.create_user(email="exp@example.com", password="x")


def test_default_backend_is_inline(settings):
    settings.EXPORT_STORAGE_BACKEND = "inline"
    provider = get_export_storage()
    assert provider.name == "inline"
    assert provider.available() is True


def test_inline_put_get_roundtrip():
    provider = InlineStorageProvider()
    stored = provider.put("abc", {"hello": "world"})
    assert stored.storage_reference == "inline:abc"
    assert stored.inline_payload == {"hello": "world"}


def test_s3_unavailable_without_bucket(settings):
    settings.EXPORT_STORAGE_BACKEND = "s3"
    settings.EXPORT_S3_BUCKET = ""
    # No bucket configured → S3 unavailable → resolver safely falls back to inline.
    assert get_export_storage().name == "inline"
    status = export_storage_status()
    assert status["requested"] == "s3"
    assert status["effective"] == "inline"
    assert status["external_blocked"] is True


def test_s3_provider_reports_unavailable_without_bucket():
    assert S3StorageProvider().available() is False


def test_execute_export_uses_storage_provider_inline(settings, user):
    settings.EXPORT_STORAGE_BACKEND = "inline"
    req = DataExportRequest.objects.create(user=user)
    artifact = enforcement.execute_export(req)
    assert artifact.status == "ready"
    assert artifact.storage_reference.startswith("inline:")
    assert artifact.payload  # inline payload present
    # Download reads back through the provider.
    data = enforcement.download_artifact(user, artifact)
    assert data["account"]["email"] == "exp@example.com"


def test_expire_clears_inline_payload(settings, user):
    from datetime import timedelta

    from django.utils import timezone

    settings.EXPORT_STORAGE_BACKEND = "inline"
    req = DataExportRequest.objects.create(user=user)
    artifact = enforcement.execute_export(req)
    artifact.expires_at = timezone.now() - timedelta(days=1)
    artifact.save(update_fields=["expires_at"])

    n = enforcement.expire_due_artifacts()
    assert n >= 1
    artifact.refresh_from_db()
    assert artifact.status == "expired"
    assert artifact.payload == {}
